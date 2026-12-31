#!/usr/bin/env bash
# Start Jenkins, creating its secrets on the first run. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")"

umask 077
mkdir -p secrets
if [ ! -s secrets/AGENT_SSH_PRIVATE_KEY ]; then
  ssh-keygen -q -t ed25519 -N '' -C jenkins-agent -f secrets/AGENT_SSH_PRIVATE_KEY
fi
if [ ! -s secrets/JENKINS_ADMIN_PASSWORD ]; then
  openssl rand -hex 12 | tr -d '\n' > secrets/JENKINS_ADMIN_PASSWORD
fi
if [ ! -s secrets/DOCKERHUB_TOKEN ] && [ -t 0 ]; then
  read -r -s -p "Docker Hub access token (Enter to skip for now): " token
  echo
  [ -z "$token" ] || printf '%s' "$token" > secrets/DOCKERHUB_TOKEN
fi

AGENT_SSH_PUBLIC_KEY=$(cat secrets/AGENT_SSH_PRIVATE_KEY.pub)
export AGENT_SSH_PUBLIC_KEY
docker compose up --detach --build "$@"

echo "Jenkins is starting at http://localhost:${JENKINS_PORT:-8080}"
echo "User: admin. Password: in jenkins/secrets/JENKINS_ADMIN_PASSWORD"
