# Jenkins agent: runs the pipeline stages. The controller connects to it over SSH.
FROM docker:29-cli AS docker

FROM jenkins/ssh-agent:9.11.0-jdk21

# Azure CLI from Microsoft's repository. It has no "trixie" folder yet, and the
# bookworm package works because it brings its own Python.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl jq python3 python3-venv \
    && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc -o /etc/apt/keyrings/microsoft.asc \
    && echo "deb [signed-by=/etc/apt/keyrings/microsoft.asc] https://packages.microsoft.com/repos/azure-cli/ bookworm main" \
       > /etc/apt/sources.list.d/azure-cli.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends azure-cli \
    && rm -rf /var/lib/apt/lists/*

COPY --from=docker /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker /usr/local/libexec/docker/cli-plugins/docker-buildx /usr/local/libexec/docker/cli-plugins/docker-buildx

COPY entrypoint.sh /usr/local/bin/agent-entrypoint.sh
ENTRYPOINT ["agent-entrypoint.sh"]
