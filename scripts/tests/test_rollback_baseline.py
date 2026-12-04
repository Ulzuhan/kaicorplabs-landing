"""Synthetic baselines and attestation output; no credentials, network or Docker."""
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("baseline", Path(__file__).parents[1] / "rollback-baseline.py")
baseline = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(baseline)


class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.data = {"version": "1.0.0", "digest": "sha256:" + "33" * 32, "source": "1" * 40,
                     "run": 45540000000, "attempt": 1}
        d = self.data
        self.record = {"id": d["run"], "run_attempt": d["attempt"], "status": "completed", "conclusion": "success",
                       "event": "push", "path": ".github/workflows/docker.yml", "head_branch": "v" + d["version"],
                       "head_sha": d["source"], "repository": {"full_name": baseline.REPO},
                       "head_repository": {"full_name": baseline.REPO}}
        self.verified = [{"verificationResult": {"signature": {"certificate": {"runInvocationURI":
                         f"https://github.com/{baseline.REPO}/actions/runs/{d['run']}/attempts/{d['attempt']}",
                         "sourceRepositoryDigest": d["source"]}},
                         "statement": {"subject": [{"name": baseline.IMAGE,
                                                    "digest": {"sha256": d["digest"].split(":")[1]}}]}}}]

    def test_reviewed_record_requires_exact_version_digest_source_run_attempt_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rollback.json"
            for key, value in (("version", "latest"), ("version", "v1.0.0"), ("version", "1.0"),
                               ("digest", "sha256:bad"), ("source", "main"), ("run", True), ("attempt", 0),
                               ("extra", 1)):
                path.write_text(json.dumps(dict(self.data, **{key: value})))
                with self.subTest(key=key), self.assertRaises(baseline.Refused):
                    baseline.baseline(path)

    def test_exact_run_is_bound_to_the_verified_certificate_and_subject(self):
        with patch.object(baseline, "command", side_effect=[self.record, self.verified]) as command:
            baseline.verify(self.data)
        args = command.call_args.args
        for flag in ("--source-digest", "--source-ref", "--deny-self-hosted-runners", "--signer-workflow"):
            self.assertIn(flag, args)
        self.assertEqual(args[args.index("--source-ref") + 1], "refs/tags/v1.0.0")
        self.assertIn("oci://ghcr.io/ulzuhan/kaicorplabs-landing@" + self.data["digest"], args)

    def test_red_fork_wrong_tag_source_or_attempt_cannot_become_baseline(self):
        for field, value in (("status", "in_progress"), ("conclusion", "failure"), ("event", "pull_request"),
                             ("head_branch", "main"), ("head_sha", "a" * 40), ("run_attempt", 2),
                             ("path", ".github/workflows/ci.yml"),
                             ("head_repository", {"full_name": "fork/kaicorplabs-landing"})):
            with self.subTest(field=field), \
                    patch.object(baseline, "command", return_value=dict(self.record, **{field: value})):
                with self.assertRaises(baseline.Refused):
                    baseline.verify(self.data)

    def test_free_predicate_cannot_replace_the_exact_certificate_invocation(self):
        bad = copy.deepcopy(self.verified)
        result = bad[0]["verificationResult"]
        result["statement"]["predicate"] = {"invocationId": result["signature"]["certificate"]["runInvocationURI"]}
        result["signature"]["certificate"]["runInvocationURI"] += "0"
        with patch.object(baseline, "command", side_effect=[self.record, bad]), self.assertRaises(baseline.Refused):
            baseline.verify(self.data)

    def test_another_signed_digest_cannot_pass(self):
        bad = copy.deepcopy(self.verified)
        bad[0]["verificationResult"]["statement"]["subject"][0]["digest"]["sha256"] = "a" * 64
        with patch.object(baseline, "command", side_effect=[self.record, bad]), self.assertRaises(baseline.Refused):
            baseline.verify(self.data)

    def test_certificate_source_must_match_even_with_correct_invocation(self):
        bad = copy.deepcopy(self.verified)
        bad[0]["verificationResult"]["signature"]["certificate"]["sourceRepositoryDigest"] = "a" * 40
        with patch.object(baseline, "command", side_effect=[self.record, bad]), self.assertRaises(baseline.Refused):
            baseline.verify(self.data)


class GitHub:
    """The two API listings resolve() reads: the tags, or the successful runs of one tag (`branch=`)."""

    def __init__(self, tags, runs):
        self.tags, self.runs = tags, runs

    def __call__(self, *args):
        url = args[-1]
        if "/tags?" in url:
            return self.tags
        branch = re.search(r"[?&]branch=([^&]+)", url)[1]
        return {"workflow_runs": [r for r in self.runs if r["head_branch"] == branch]}


def tags(*pairs):
    return [{"name": name, "commit": {"sha": sha}} for name, sha in pairs]


def published(tag, sha, run_id=7, attempt=1):
    return {"id": run_id, "run_attempt": attempt, "head_sha": sha, "path": ".github/workflows/docker.yml",
            "head_branch": tag}


def resolve_with(ref, head, tag_list, runs):
    with patch.object(baseline, "current_ref", return_value=ref), \
            patch.object(baseline, "head", return_value=head), \
            patch.object(baseline, "registry_digest", return_value="sha256:" + "d" * 64), \
            patch.object(baseline, "command", side_effect=GitHub(tag_list, runs)) as command:
        return baseline.resolve(), command


def queried(command):
    return [re.search(r"[?&]branch=([^&]+)", c.args[-1])[1] for c in command.call_args_list if "branch=" in c.args[-1]]


class ResolveTests(unittest.TestCase):
    """Once any other v* tag exists, the previous release comes from GitHub and is mandatory."""

    def test_tag_build_returns_to_the_tag_just_below(self):
        listing = tags(("v1.2.0", "e" * 40), ("v1.1.1", "c" * 40), ("v1.1.0", "b" * 40), ("v1.0.0", "a" * 40))
        data, command = resolve_with("refs/tags/v1.2.0", "e" * 40, listing, [published("v1.1.1", "c" * 40)])
        self.assertEqual((data["version"], data["source"], data["run"]), ("1.1.1", "c" * 40, 7))
        self.assertIn("branch=v1.1.1", command.call_args.args[-1])
        self.assertIn("workflows/docker.yml", command.call_args.args[-1])

    def test_main_and_pull_requests_return_to_the_latest_release(self):
        listing = tags(("v1.1.0", "c" * 40), ("v1.0.0", "b" * 40))
        runs = [published("v1.1.0", "c" * 40, 9), published("v1.0.0", "b" * 40, 4)]
        for ref in ("refs/heads/main", "refs/pull/12/merge", ""):
            with self.subTest(ref=ref):
                data, _ = resolve_with(ref, "f" * 40, listing, runs)
                self.assertEqual((data["version"], data["run"]), ("1.1.0", 9))

    def test_a_major_returns_to_the_last_release_of_the_previous_major(self):
        listing = tags(("v2.0.0", "e" * 40), ("v1.4.2", "c" * 40))
        data, _ = resolve_with("refs/tags/v2.0.0", "e" * 40, listing, [published("v1.4.2", "c" * 40)])
        self.assertEqual(data["version"], "1.4.2")

    def test_newer_tags_and_noise_are_ignored(self):
        listing = tags(("v1.2.0", "e" * 40), ("v2.0.0", "9" * 40), ("latest", "8" * 40),
                       ("v1.1.0-rc1", "7" * 40), ("v1.0.0", "b" * 40))
        data, _ = resolve_with("refs/tags/v1.1.0", "f" * 40, listing, [published("v1.0.0", "b" * 40)])
        self.assertEqual(data["version"], "1.0.0")

    def test_latest_successful_run_of_that_exact_commit(self):
        runs = [published("v1.0.0", "c" * 40, 5), published("v1.0.0", "c" * 40, 9, 2), published("v1.0.0", "0" * 40, 12)]
        data, _ = resolve_with("refs/tags/v1.0.1", "e" * 40, tags(("v1.0.0", "c" * 40)), runs)
        self.assertEqual((data["run"], data["attempt"]), (9, 2))

    def test_a_tag_that_never_published_is_skipped(self):
        listing = tags(("v1.2.0", "c" * 40), ("v1.1.0", "b" * 40), ("v1.0.0", "a" * 40))
        runs = [published("v1.2.0", "c" * 40, 8), published("v1.0.0", "a" * 40, 4)]
        data, command = resolve_with("refs/heads/main", "f" * 40, listing, runs)
        self.assertEqual((data["version"], data["run"]), ("1.2.0", 8))
        self.assertEqual(queried(command), ["v1.2.0"])
        # Rebuilding 1.2.0 itself (its own commit) walks past the dead tag to 1.0.0.
        data, command = resolve_with("refs/tags/v1.2.0", "c" * 40, listing, runs)
        self.assertEqual((data["version"], data["source"], data["run"]), ("1.0.0", "a" * 40, 4))
        self.assertEqual(queried(command), ["v1.1.0", "v1.0.0"])
        self.assertTrue(all("status=success" in c.args[-1] for c in command.call_args_list if "branch=" in c.args[-1]))

    def test_a_run_of_another_commit_does_not_publish_the_tag(self):
        listing = tags(("v1.1.0", "c" * 40), ("v1.0.0", "b" * 40))
        runs = [published("v1.1.0", "0" * 40, 8), published("v1.0.0", "b" * 40, 4)]
        data, _ = resolve_with("refs/heads/main", "f" * 40, listing, runs)
        self.assertEqual(data["version"], "1.0.0")

    def test_reviewed_pin_overrides_the_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rollback.json"
            pinned = {"version": "1.0.0", "digest": "sha256:" + "b" * 64, "source": "3" * 40, "run": 1, "attempt": 1}
            path.write_text(json.dumps(pinned))
            with patch.object(baseline, "resolve") as resolve:
                self.assertEqual(baseline.baseline(path), pinned)
            resolve.assert_not_called()

    def test_the_repository_pins_nothing(self):
        self.assertFalse(baseline.CONFIG.exists())
        resolved = {"version": "1.0.0"}
        with patch.object(baseline, "resolve", return_value=resolved) as resolve:
            self.assertIs(baseline.baseline(), resolved)
        resolve.assert_called_once_with()


class BootstrapTests(unittest.TestCase):
    """No v* tag besides this commit's: no previous release, said explicitly. Any other: mandatory."""

    def test_before_any_tag_main_and_pull_requests_bootstrap(self):
        for ref in ("refs/heads/main", "refs/pull/3/merge"):
            with self.subTest(ref=ref):
                data, command = resolve_with(ref, "c" * 40, tags(("draft-notes", "b" * 40)), [])
                self.assertIsNone(data)
                self.assertEqual(queried(command), [])

    def test_the_first_release_tag_on_this_commit_bootstraps(self):
        data, _ = resolve_with("refs/tags/v1.0.0", "c" * 40, tags(("v1.0.0", "c" * 40)), [])
        self.assertIsNone(data)
        # A rerun of the same tag, or two tags on the same first commit, are still the first release.
        data, _ = resolve_with("refs/tags/v1.0.1", "c" * 40, tags(("v1.0.1", "c" * 40), ("v1.0.0", "c" * 40)), [])
        self.assertIsNone(data)

    def test_once_another_v_tag_exists_the_previous_release_is_mandatory(self):
        cases = (
            # Published: the normal case, never bootstrap again.
            ("refs/heads/main", tags(("v1.0.0", "b" * 40)), [published("v1.0.0", "b" * 40)], None),
            # Tagged but never published: refused, not bootstrapped.
            ("refs/tags/v1.0.1", tags(("v1.0.1", "c" * 40), ("v1.0.0", "b" * 40)), [], "published"),
            # Not a release tag, but still a v* tag: refused.
            ("refs/heads/main", tags(("v1.0.0-rc.1", "b" * 40)), [], "vX.Y.Z"),
            # Only newer than the tag being built: refused.
            ("refs/tags/v1.0.0", tags(("v1.0.0", "c" * 40), ("v1.1.0", "b" * 40)), [], "vX.Y.Z"),
        )
        for ref, listing, runs, refusal in cases:
            with self.subTest(ref=ref, tags=[t["name"] for t in listing]):
                if refusal is None:
                    data, _ = resolve_with(ref, "c" * 40, listing, runs)
                    self.assertEqual(data["version"], "1.0.0")
                    continue
                with self.assertRaises(baseline.Refused) as refused:
                    resolve_with(ref, "c" * 40, listing, runs)
                self.assertIn(refusal, str(refused.exception))

    def test_a_tag_that_is_not_a_release_is_refused_before_anything_else(self):
        for ref in ("refs/tags/v1.0", "refs/tags/v1.0.0-rc.1", "refs/tags/release"):
            with self.subTest(ref=ref), self.assertRaises(baseline.Refused):
                resolve_with(ref, "c" * 40, [], [])

    def run_main(self, data, *argv):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(baseline, "baseline", return_value=data), \
                patch.object(baseline, "verify") as verify, \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            baseline.main(list(argv))
        return out.getvalue(), err.getvalue(), verify

    def test_bootstrap_output_is_explicit_and_empty(self):
        out, err, verify = self.run_main(None, "verify", "--json")
        self.assertEqual(json.loads(out), {"image": "", "version": "", "source": "", "bootstrap": True})
        self.assertIn("bootstrap", err)
        self.assertIn("return test is skipped", err)
        verify.assert_not_called()
        out, _, _ = self.run_main(None, "image")
        self.assertEqual(out, "\n")

    def test_normal_output_names_the_verified_previous_release(self):
        data = {"version": "1.0.0", "digest": "sha256:" + "e" * 64, "source": "2" * 40, "run": 5, "attempt": 1}
        out, err, verify = self.run_main(data, "verify", "--json")
        self.assertEqual(json.loads(out), {"image": baseline.IMAGE + "@sha256:" + "e" * 64, "version": "1.0.0",
                                           "source": "2" * 40, "bootstrap": False})
        self.assertEqual(err, "")
        verify.assert_called_once_with(data)


class PolicyTests(unittest.TestCase):
    def policy(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "deploy.json"
            path.write_text(text)
            return baseline.policy(path)

    def test_auto_and_manual_with_reason(self):
        self.assertEqual(self.policy('{"deploy": "auto"}'), "auto")
        self.assertEqual(self.policy('{"deploy": "manual", "reason": "a new host name the edge must route first"}'),
                         "manual")

    def test_malformed_policy_is_refused(self):
        for text in ('{"deploy": "yes"}', '{"deploy": "manual"}', '{"deploy": "manual", "reason": ""}',
                     '{"deploy": "auto", "extra": 1}', '[]'):
            with self.subTest(text=text), self.assertRaises(baseline.Refused):
                self.policy(text)

    def test_repository_policy_is_automatic(self):
        self.assertEqual(baseline.policy(), "auto")


class MainPinTests(unittest.TestCase):
    """A pinned main build is that main build and nothing else."""

    def setUp(self):
        self.data = {"version": "1.0.0", "ref": "refs/heads/main", "digest": "sha256:" + "e" * 64,
                     "source": "2" * 40, "run": 45503009230, "attempt": 1}
        d = self.data
        self.record = {"id": d["run"], "run_attempt": 1, "status": "completed", "conclusion": "success",
                       "event": "push", "path": ".github/workflows/docker.yml", "head_branch": "main",
                       "head_sha": d["source"], "repository": {"full_name": baseline.REPO},
                       "head_repository": {"full_name": baseline.REPO}}
        self.verified = [{"verificationResult": {"signature": {"certificate": {"runInvocationURI":
                         f"https://github.com/{baseline.REPO}/actions/runs/{d['run']}/attempts/1",
                         "sourceRepositoryDigest": d["source"]}},
                         "statement": {"subject": [{"name": baseline.IMAGE, "digest": {"sha256": "e" * 64}}]}}}]

    def test_a_main_pin_is_verified_as_a_main_publication(self):
        with patch.object(baseline, "command", side_effect=[self.record, self.verified]) as command:
            baseline.verify(self.data)
        args = command.call_args.args
        self.assertEqual(args[args.index("--source-ref") + 1], "refs/heads/main")

    def test_a_main_pin_cannot_pass_as_a_tag_or_another_branch(self):
        for branch in ("v1.0.0", "feature"):
            with self.subTest(branch=branch), \
                    patch.object(baseline, "command", return_value=dict(self.record, head_branch=branch)), \
                    self.assertRaises(baseline.Refused):
                baseline.verify(self.data)

    def test_only_main_can_be_pinned_as_a_ref(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rollback.json"
            for ref in ("refs/heads/feature", "main", "refs/tags/v1.0.0", ""):
                path.write_text(json.dumps(dict(self.data, ref=ref)))
                with self.subTest(ref=ref), self.assertRaises(baseline.Refused):
                    baseline.baseline(path)

    def test_a_tag_pin_without_ref_still_means_its_tag(self):
        data = {k: v for k, v in self.data.items() if k != "ref"}
        self.assertEqual(baseline.ref_of(data), "refs/tags/v1.0.0")


if __name__ == "__main__":
    unittest.main()
