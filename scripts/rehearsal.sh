#!/usr/bin/env bash
# Return test for the KaiCorp CD: previous release -> exact candidate -> previous release, one
# container at a time on the runner's native architecture. The site keeps no state, so every step
# is the full functional test of that image (scripts/image-test.sh) against the rules and content
# of its own commit.
#
#   rehearsal.sh PRIOR_REF PRIOR_SOURCE CANDIDATE_REF|LOCAL_IMAGE_ID CANDIDATE_SOURCE
#
# PRIOR_REF must already be resolved and signature-verified by scripts/rollback-baseline.py. The
# candidate must declare it in io.kaicorp.landing.rollback-image: that label is what the host
# compares with the running image before it deploys anything by itself.
#
# Bootstrap: PRIOR_REF and PRIOR_SOURCE both empty means there is nothing to return to. That is
# accepted only while the repository has no v* tag besides the ones on the candidate's commit, and
# only if the candidate's rollback label is empty too; the test is then skipped, and says so.
set -euo pipefail
umask 077
die() { echo "LANDING_PAIR_FAIL $*" >&2; exit 2; }
# Hard stop outside GitHub's disposable runners and before any Docker write.
repo=$(printf '%s' "${GITHUB_REPOSITORY:-}" | tr '[:upper:]' '[:lower:]')
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted &&
   $repo == ulzuhan/kaicorplabs-landing && $(uname -s) == Linux &&
   -n ${RUNNER_TEMP:-} && -z ${DOCKER_HOST:-} && -z ${DOCKER_CONTEXT:-} &&
   $(docker context show) == default ]] || die "requires a GitHub-hosted runner of Ulzuhan/kaicorplabs-landing"
case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) die "unsupported runner architecture" ;;
esac
platform=linux/$arch
usage="usage: rehearsal.sh PRIOR_REF PRIOR_SOURCE CANDIDATE_REF|LOCAL_IMAGE_ID CANDIDATE_SOURCE"
[[ $# == 4 ]] || die "$usage"
prior_ref=$1 prior_source=$2 cand_ref=$3 cand_source=$4
[[ ( $cand_ref =~ ^ghcr\.io/ulzuhan/kaicorplabs-landing@sha256:[0-9a-f]{64}$ || $cand_ref =~ ^sha256:[0-9a-f]{64}$ ) &&
   $cand_source =~ ^[0-9a-f]{40}$ ]] || die "$usage"
unset GH_TOKEN GITHUB_TOKEN
here=$(cd "$(dirname "$0")" && pwd -P)
top=$(cd "$here/.." && pwd -P)
[[ $(git -C "$top" rev-parse HEAD) == "$cand_source" ]] || die "the checkout is not the candidate's commit"

label() { docker image inspect "$1" --format "{{index .Config.Labels \"$2\"}}"; }
[[ $cand_ref == sha256:* ]] || docker pull --quiet --platform "$platform" "$cand_ref" >/dev/null
[[ $(docker image inspect "$cand_ref" --format '{{.Os}}/{{.Architecture}}') == "$platform" &&
   $(label "$cand_ref" org.opencontainers.image.revision) == "$cand_source" ]] || die "candidate $platform source mismatch"

if [[ -z $prior_ref && -z $prior_source ]]; then
  [[ -z $(label "$cand_ref" io.kaicorp.landing.rollback-image) ]] ||
    die "no previous release given, but the candidate declares a rollback image"
  # Every v* tag and the commit it points to (the peeled commit for an annotated tag).
  others=$(git -C "$top" ls-remote --tags origin | awk -v here="$cand_source" '
    { name = $2; peeled = sub(/\^[{][}]$/, "", name)
      if (name !~ /^refs\/tags\/v/) next
      if (peeled || !(name in commit)) commit[name] = $1 }
    END { for (name in commit) if (commit[name] != here) printf "%s ", substr(name, 11) }')
  [[ -z $others ]] || die "no previous release given, but these v* tags exist: $others"
  printf 'LANDING_PAIR_SKIP arch=%s candidate=%s: bootstrap, the first release has no previous release to return to\n' \
    "$arch" "$cand_source"
  exit 0
fi

[[ $prior_ref =~ ^ghcr\.io/ulzuhan/kaicorplabs-landing@sha256:[0-9a-f]{64}$ && $prior_source =~ ^[0-9a-f]{40}$ ]] ||
  die "PRIOR_REF and PRIOR_SOURCE must name a pinned release and its commit (or both be empty)"
docker pull --quiet --platform "$platform" "$prior_ref" >/dev/null
[[ $(docker image inspect "$prior_ref" --format '{{.Os}}/{{.Architecture}}') == "$platform" &&
   $(label "$prior_ref" org.opencontainers.image.revision) == "$prior_source" ]] || die "previous $platform source mismatch"
[[ $(label "$cand_ref" io.kaicorp.landing.rollback-image) == "$prior_ref" ]] ||
  die "candidate does not declare this previous release as its rollback image"
prior_id=$(docker image inspect "$prior_ref" --format '{{.Id}}')
cand_id=$(docker image inspect "$cand_ref" --format '{{.Id}}')
[[ $cand_id =~ ^sha256:[0-9a-f]{64}$ && $cand_id != "$prior_id" ]] || die "expected a distinct candidate"

# The previous release is checked against the rules and content of its own commit.
work=$(mktemp -d "$RUNNER_TEMP/landing-pair.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
if ! git -C "$top" cat-file -e "$prior_source^{commit}" 2>/dev/null; then
  git -C "$top" fetch --quiet --no-tags --depth=1 origin "$prior_source" || die "cannot fetch the previous release source"
fi
mkdir "$work/prior"
# Each release also runs under the runtime contract of its own commit (scripts/image-test.sh:
# user, port, hardening). Within one contract that is the same script; when a release changes
# the contract, as 1.1.0 did, the previous release is still run the way it was built to run, and
# the deployment treats that pair as a supervised cut, because its container settings change.
git -C "$top" archive "$prior_source" tests/rules.tsv landing arveil scripts/image-test.sh scripts/check-rules.sh |
  tar -x -C "$work/prior"

step() {
  printf 'LANDING_PAIR_STEP %s\n' "$1"
  bash "$4/image-test.sh" "$2" "$3/tests/rules.tsv" "$3" || die "step $1"
}
printf 'LANDING_PAIR_BEGIN arch=%s prior=%s candidate=%s\n' "$arch" "$prior_source" "$cand_source"
step prior "$prior_ref" "$work/prior" "$work/prior/scripts"
step candidate "$cand_ref" "$top" "$here"
step return "$prior_ref" "$work/prior" "$work/prior/scripts"
printf 'LANDING_PAIR_OK arch=%s prior=%s candidate=%s\n' "$arch" "$prior_source" "$cand_source"
