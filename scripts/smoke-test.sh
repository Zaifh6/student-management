#!/usr/bin/env bash
# Start an image, wait until Docker reports it healthy, then remove it.
# Usage: scripts/smoke-test.sh IMAGE EXPECTED_VERSION
set -euo pipefail

image=${1:?image is required}
expected=${2:?expected version is required}
name="smoke-$$-$RANDOM"

cleanup() { docker rm --force "$name" >/dev/null 2>&1 || true; }
trap cleanup EXIT

# Azure App Service runs x86-64 images, so that is what gets tested, even on an ARM Mac.
docker run --detach --name "$name" --platform linux/amd64 \
  --env SECRET_KEY=smoke-test --env ADMIN_PASSWORD=smoke-test \
  "$image" >/dev/null

for _ in $(seq 1 60); do
  state=$(docker inspect --format '{{.State.Status}} {{.State.Health.Status}}' "$name")
  case "$state" in
    "running healthy") break ;;
    running*) sleep 2 ;;
    *) break ;;
  esac
done

if [ "$state" != "running healthy" ]; then
  echo "Smoke test FAILED: container is '$state'. Its log:" >&2
  docker logs "$name" >&2
  exit 1
fi

actual=$(docker exec "$name" python -c \
  "import json, urllib.request as u; print(json.load(u.urlopen('http://127.0.0.1:8000/version'))['version'])")
if [ "$actual" != "$expected" ]; then
  echo "Smoke test FAILED: image reports version '$actual', expected '$expected'." >&2
  exit 1
fi
echo "Smoke test passed: $image is healthy and reports version $actual."
