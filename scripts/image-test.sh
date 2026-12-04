#!/usr/bin/env bash
# Functional test of one image on this machine's architecture: run it the way it is deployed
# (every capability dropped, no new privileges, read-only root filesystem, one tmpfs at /tmp,
# memory and process limits), check it runs as uid 101, `nginx -t` inside it, every row of the
# rules table, nothing critical in its log, and a clean stop.
#
#   image-test.sh IMAGE RULES_FILE CONTENT_ROOT
#
# IMAGE is a local image ID (sha256:...) or a ghcr.io/ulzuhan/kaicorplabs-landing reference pinned
# by digest, pulled for this platform first. CONTENT_ROOT is the tree the image was built from
# (see scripts/check-rules.sh). The container publishes port 8080 on a random loopback port only.
set -euo pipefail
die() { echo "LANDING_TEST_FAIL $*" >&2; exit 2; }

[[ $# == 3 ]] || die "usage: image-test.sh IMAGE RULES_FILE CONTENT_ROOT"
image=$1 rules=$2 root=$3
[[ $image =~ ^sha256:[0-9a-f]{64}$ || $image =~ ^ghcr\.io/ulzuhan/kaicorplabs-landing@sha256:[0-9a-f]{64}$ ]] ||
  die "IMAGE must be a local image ID or a ghcr.io/ulzuhan/kaicorplabs-landing digest"
[[ -f $rules && -d $root ]] || die "missing rules file or content root"
case "$(uname -m)" in
  x86_64) platform=linux/amd64 ;;
  aarch64 | arm64) platform=linux/arm64 ;;
  *) die "unsupported architecture" ;;
esac
here=$(cd "$(dirname "$0")" && pwd -P)

[[ $image == sha256:* ]] || docker pull --quiet --platform "$platform" "$image" >/dev/null
[[ $(docker image inspect "$image" --format '{{.Os}}/{{.Architecture}}') == "$platform" ]] ||
  die "image is not $platform"

cid=
cleanup() {
  local rc=$?
  if [[ -n $cid ]]; then
    if [[ $rc != 0 ]]; then docker logs "$cid" 2>&1 | tail -n 40 >&2 || true; fi
    docker rm -f "$cid" >/dev/null 2>&1 || rc=1
  fi
  exit "$rc"
}
trap cleanup EXIT

# The runtime contract, the same hardening the deployment applies to every container: no
# capabilities, no new privileges, a read-only root, and nothing written outside the /tmp tmpfs.
cid=$(docker run --detach --pull never --platform "$platform" --read-only \
  --cap-drop ALL --security-opt no-new-privileges \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,size=16m,mode=1777 \
  --memory 128m --pids-limit 64 \
  --publish 127.0.0.1::8080 "$image")
[[ $cid =~ ^[0-9a-f]{64}$ ]] || die "unexpected container ID"
[[ $(docker inspect "$cid" --format '{{.HostConfig.ReadonlyRootfs}}') == true ]] || die "root filesystem is not read-only"
address=$(docker port "$cid" 8080/tcp | head -n 1)
port=${address##*:}
[[ $port =~ ^[0-9]+$ ]] || die "port 8080 is not published"
base=http://127.0.0.1:$port

ready=
for _ in $(seq 1 30); do
  status=$(curl -s -o /dev/null -w '%{http_code}' --max-time 2 -H 'Host: kaicorplabs.com' "$base/" || true)
  if [[ $status == 200 ]]; then ready=y; break; fi
  sleep 1
done
[[ $ready == y ]] || die "not serving after 30 s"

printf 'LANDING_TEST_BEGIN platform=%s image=%s\n' "$platform" "$image"
[[ $(docker exec "$cid" id -u) == 101 ]] || die "nginx does not run as uid 101"
docker exec "$cid" nginx -t
if docker exec "$cid" touch /usr/share/nginx/landing/.write-probe 2>/dev/null; then
  die "the served content is writable"
fi

bash "$here/check-rules.sh" "$base" "$rules" "$root"

# 404s log at [error] (a missing file is not a fault); anything worse is.
if docker logs "$cid" 2>&1 | grep -E '\[(emerg|alert|crit)\]' >&2; then
  die "critical messages in the nginx log"
fi

docker stop --time 10 "$cid" >/dev/null
state=$(docker inspect "$cid" --format '{{.State.Running}} {{.State.OOMKilled}} {{.State.ExitCode}}')
[[ $state == "false false 0" ]] || die "did not stop cleanly ($state)"
printf 'LANDING_TEST_OK platform=%s image=%s\n' "$platform" "$image"
