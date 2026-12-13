#!/usr/bin/env python3
"""Rollback pair: the previous published release, verified against its exact successful signed run.

The previous release is resolved from GitHub: the highest `vX.Y.Z` tag that is not this commit
(and, when a release tag is being built, not newer than it) whose own publication run succeeded.
That is the release the KaiCorp CD host is running when it reaches this candidate, because it
promotes releases one at a time and in order, and only after verifying that run. A tag that never
published cannot be running anywhere, so it is skipped, never trusted. A reviewed
`release/rollback.json` overrides the resolution when an exact pair must be pinned by hand. Either
way the run, ref, source and signed digest are verified before anything is built.

Bootstrap. The first release has nothing to return to. When the repository has no `v*` tag other
than the ones on the commit under test, there is no previous release by definition: the result
says `"bootstrap": true` with an empty image, the `io.kaicorp.landing.rollback-image` label stays
empty and the return test is skipped with a message. As soon as any other `v*` tag exists, the
previous release is mandatory and verified: if none of those tags is a published `vX.Y.Z`, nothing
is built. A first tag that never published has to be deleted before the next one can bootstrap.

`policy` validates the CD lane in `release/deploy.json`. The site keeps no state, so nothing in a
change can make the return unsafe by itself; the lane is what the file says.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import Request, urlopen

REPO = "Ulzuhan/kaicorplabs-landing"
IMAGE = "ghcr.io/ulzuhan/kaicorplabs-landing"
ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "release/rollback.json"
POLICY = ROOT / "release/deploy.json"
WORKFLOW = ".github/workflows/docker.yml"
MAIN = "refs/heads/main"
RELEASE = r"v\d+\.\d+\.\d+"
BOOTSTRAP = {"image": "", "version": "", "source": "", "bootstrap": True}


class Refused(RuntimeError):
    pass


def baseline(path=CONFIG):
    """The reviewed pin if there is one, else the resolved previous release; None means bootstrap."""
    if path == CONFIG and not path.exists():
        return resolve()
    data = json.loads(path.read_text())
    required = {"version", "digest", "source", "run", "attempt"}
    if (not isinstance(data, dict) or not required <= set(data) or set(data) - required - {"ref"}
            or not re.fullmatch(r"\d+\.\d+\.\d+", str(data.get("version", "")))
            or not re.fullmatch(r"sha256:[a-f0-9]{64}", str(data.get("digest", "")))
            or not re.fullmatch(r"[a-f0-9]{40}", str(data.get("source", "")))
            or type(data.get("run")) is not int or data["run"] < 1
            or type(data.get("attempt")) is not int or data["attempt"] < 1
            or data.get("ref", MAIN) != MAIN):
        raise Refused("exact reviewed rollback release required")
    return data


def ref_of(data):
    """The git ref the previous image was published from: its tag, or main for a pinned main build."""
    return data.get("ref") or "refs/tags/v" + data["version"]


def version(text):
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", text or "")
    if not match:
        raise Refused("not a release version: " + str(text))
    return tuple(int(part) for part in match.groups())


def current_ref():
    """The ref under test. A release tag caps the search; main or a pull request does not."""
    return os.environ.get("GITHUB_REF", "")


def ceiling(ref):
    if not ref.startswith("refs/tags/"):
        return None
    name = ref.removeprefix("refs/tags/")
    if not re.fullmatch(RELEASE, name):
        raise Refused("release tags are vX.Y.Z, not " + name)
    return version(name)


def head():
    result = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=30)
    if result.returncode or not re.fullmatch(r"[a-f0-9]{40}", result.stdout.strip()):
        raise Refused("cannot read the commit under test")
    return result.stdout.strip()


def registry_digest(tag):
    """Index digest that GHCR serves for X.Y.Z. The signed-subject check in verify() re-proves it."""
    name = IMAGE.split("/", 1)[1]
    with urlopen(f"https://ghcr.io/token?service=ghcr.io&scope=repository:{name}:pull", timeout=30) as response:
        token = json.loads(response.read(65536))["token"]
    request = Request(f"https://ghcr.io/v2/{name}/manifests/{tag[1:]}", method="HEAD", headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json"})
    with urlopen(request, timeout=30) as response:
        digest = response.headers.get("Docker-Content-Digest", "")
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
        raise Refused("registry did not return an index digest for " + tag)
    return digest


# The registry and build attestations retain the original source revisions.
# Pin both the current Git object and the original successful run. Only the
# Git comparison uses the new revision. Verification always uses the original.
_HISTORICAL = {
    ("v1.2.2", "492142ab7707f0c67cf740ace86e25eb3afebba9"): (
        47658895035, "691f9a909d547fae333c3c42fa96823242e6bf41e47929f3cae811540596392b",
    ),
    ("v1.2.3", "3814452173658be233a397ef99a1de0bd9baec83"): (
        48036976651, "0037ecd32b0b5e87e5c520d909bb768ef109dbac145ab825adcdf20f46cc9570",
    ),
    ("v1.3.0", "c46c00e1a72a0ac303b094495bdc1faba6bcaf60"): (
        49085945015, "756e83079d132e7e666afce0d462c5686c92ee17fdb82d765d9559163cb65fd4",
    ),
    ("v1.4.0", "da605ed7a5d02f26314fc8d34101d9f4febfcae4"): (
        49136308894, "86f28592854170b4ba92859e4782195c4209319e0e7b53127e25f9eaec644145",
    ),
}


def _published_source(tag, current, runs):
    import hashlib

    pinned = _HISTORICAL.get((tag, current))
    if pinned is None:
        return current
    run_id, expected = pinned
    for run in runs:
        original = run.get("head_sha", "")
        if (run.get("id") == run_id and run.get("path") == WORKFLOW
                and run.get("event") == "push" and run.get("head_branch") == tag
                and run.get("status") == "completed" and run.get("conclusion") == "success"
                and (run.get("head_repository") or {}).get("full_name") == REPO
                and isinstance(original, str) and re.fullmatch(r"[0-9a-f]{40}", original)
                and hashlib.sha256(original.encode()).hexdigest() == expected):
            return original
    raise Refused("the original release record does not match the pinned source for " + tag)


def resolve():
    """Highest vX.Y.Z tag that is not this commit and has a successful publication run, or None.

    None (bootstrap) only when no `v*` tag exists besides the ones on this commit. Otherwise tags
    are tried from the highest down; one without a successful docker.yml run for its exact commit
    published nothing, so the CD never ran it: it is skipped. If none published, nothing is built.
    A release still publishing is skipped too; the CD then sees a rollback label different from
    what it runs and leaves the cut manual, which fails safe."""
    cap, here = ceiling(current_ref()), head()
    tags = command("gh", "api", f"repos/{REPO}/tags?per_page=100")
    if not isinstance(tags, list) or len(tags) >= 100:
        raise Refused("unexpected tag listing")
    others = [t for t in tags if str(t.get("name", "")).startswith("v")
              and t.get("commit", {}).get("sha") != here]
    if not others:
        return None
    eligible = [(version(t["name"]), t["name"], t["commit"]["sha"]) for t in others
                if re.fullmatch(RELEASE, t["name"]) and (cap is None or version(t["name"]) <= cap)]
    if not eligible:
        raise Refused("v* tags exist, but none is a vX.Y.Z release to return to")
    for _, tag, source in sorted(eligible, reverse=True):
        runs = command("gh", "api", f"repos/{REPO}/actions/workflows/docker.yml/runs"
                       f"?event=push&branch={tag}&status=success&per_page=20").get("workflow_runs", [])
        source = _published_source(tag, source, runs)
        runs = [r for r in runs if r.get("head_sha") == source and r.get("path") == WORKFLOW]
        if runs:
            run = max(runs, key=lambda r: r["id"])
            return {"version": tag[1:], "digest": registry_digest(tag), "source": source, "run": run["id"],
                    "attempt": run["run_attempt"]}
    raise Refused("v* tags exist, but no previous release was published")


def policy(path=POLICY):
    """release/deploy.json decides the CD lane: auto, or manual with a reason."""
    data = json.loads(path.read_text())
    if not isinstance(data, dict) or data.get("deploy") not in ("auto", "manual") or set(data) - {"deploy", "reason"}:
        raise Refused("release/deploy.json must be {\"deploy\": \"auto\"} or manual with a reason")
    if data["deploy"] == "manual" and not (isinstance(data.get("reason"), str) and 0 < len(data["reason"]) <= 300):
        raise Refused("a manual release must explain why in release/deploy.json")
    return data["deploy"]


def command(*args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=180)
    if result.returncode:
        raise Refused(f"{args[0]} {args[1]} failed")
    return json.loads(result.stdout)


def verify(data):
    ref = ref_of(data)
    branch = ref.removeprefix("refs/heads/").removeprefix("refs/tags/")
    record = command("gh", "api", f"repos/{REPO}/actions/runs/{data['run']}")
    if (record.get("id") != data["run"] or record.get("run_attempt") != data["attempt"]
            or record.get("status") != "completed" or record.get("conclusion") != "success"
            or record.get("event") != "push" or record.get("path") != WORKFLOW
            or record.get("head_branch") != branch or record.get("head_sha") != data["source"]
            or record.get("repository", {}).get("full_name") != REPO
            or record.get("head_repository", {}).get("full_name") != REPO):
        raise Refused("rollback run/source/ref/attempt is not the reviewed successful publication")
    verified = command("gh", "attestation", "verify", "oci://" + IMAGE + "@" + data["digest"],
                       "--repo", REPO, "--signer-workflow", REPO + "/" + WORKFLOW,
                       "--source-digest", data["source"], "--source-ref", ref,
                       "--deny-self-hosted-runners", "--format", "json")
    uri = f"https://github.com/{REPO}/actions/runs/{data['run']}/attempts/{data['attempt']}"
    for entry in verified:
        result = entry.get("verificationResult", {})
        certificate = result.get("signature", {}).get("certificate", {})
        if certificate.get("runInvocationURI") == uri and certificate.get("sourceRepositoryDigest") == data["source"] and any(
                s.get("name") == IMAGE and s.get("digest", {}).get("sha256") == data["digest"].split(":")[1]
                for s in result.get("statement", {}).get("subject", [])):
            return
    raise Refused("rollback signed by another run/attempt")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("image", "verify", "policy"))
    parser.add_argument("--json", action="store_true",
                        help="print image, version, source and bootstrap of the same resolution")
    args = parser.parse_args(argv)
    if args.action == "policy":
        print(policy())
        return
    data = baseline()
    if data is None:
        print(f"bootstrap: {REPO} has no v* tag besides this commit's, so there is no previous release; "
              "the rollback label stays empty and the return test is skipped", file=sys.stderr)
        print(json.dumps(BOOTSTRAP) if args.json else "")
        return
    if args.action == "verify":
        verify(data)
    ref = IMAGE + "@" + data["digest"]
    print(json.dumps({"image": ref, "version": data["version"], "source": data["source"], "bootstrap": False})
          if args.json else ref)


if __name__ == "__main__":
    try:
        main()
    except (Refused, OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired) as error:
        print(str(error) if isinstance(error, Refused) else type(error).__name__, file=sys.stderr)
        sys.exit(1)
