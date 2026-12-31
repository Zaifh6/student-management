#!/usr/bin/env bash
# Wait until the public site runs the expected version, then check it works.
# Usage: scripts/verify-deployment.sh URL EXPECTED_VERSION [TIMEOUT_SECONDS]
set -euo pipefail

url=${1:?url is required}
url=${url%/}
expected=${2:?expected version is required}
timeout=${3:-600}
deadline=$((SECONDS + timeout))

live_version() {
  curl --silent --fail --max-time 15 "$url/version" 2>/dev/null | jq -r '.version' 2>/dev/null || true
}

echo "Waiting up to ${timeout}s for $url to run version $expected"
while live=$(live_version); [ "$live" != "$expected" ]; do
  if [ "$SECONDS" -ge "$deadline" ]; then
    echo "Verification FAILED: live version is '${live:-no response}', expected '$expected'." >&2
    echo "If another version is live, the other pipeline may have deployed after this one." >&2
    exit 1
  fi
  echo "  live version: ${live:-no response yet}"
  sleep 10
done

for path in /health /; do
  code=$(curl --silent --output /dev/null --max-time 15 --write-out '%{http_code}' "$url$path" || true)
  if [ "$code" != "200" ]; then
    echo "Verification FAILED: $url$path returned HTTP $code." >&2
    exit 1
  fi
  echo "  $path returned HTTP 200"
done
echo "Verification passed: $url runs version $expected."
