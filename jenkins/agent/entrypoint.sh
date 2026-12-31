#!/bin/sh
# Let the jenkins user use the mounted Docker socket, then start the SSH server.
set -e
gid=$(stat -c %g /var/run/docker.sock)
getent group "$gid" >/dev/null || groupadd --gid "$gid" docker-host
usermod -aG "$(getent group "$gid" | cut -d: -f1)" jenkins
exec setup-sshd "$@"
