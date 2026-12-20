# Local Jenkins controller image with the tools our pipeline needs:
#   Docker CLI (build/push images), Python (tests), Azure CLI (deploy).
# Docker CLI + buildx are copied from the official docker:cli image;
# the Docker engine of your laptop is used through the mounted socket.
FROM docker:cli AS dockercli

FROM jenkins/jenkins:lts-jdk21

USER root

COPY --from=dockercli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=dockercli /usr/local/libexec/docker/cli-plugins/ /usr/local/libexec/docker/cli-plugins/

RUN apt-get update && \
    apt-get install -y --no-install-recommends python3 python3-venv python3-pip curl ca-certificates && \
    rm -rf /var/lib/apt/lists/*

# Azure CLI installed with pip into its own virtual environment (works on any Debian version)
RUN python3 -m venv /opt/azure-cli && \
    /opt/azure-cli/bin/pip install --no-cache-dir azure-cli && \
    ln -s /opt/azure-cli/bin/az /usr/local/bin/az

# Plugins installed automatically on first start
RUN jenkins-plugin-cli --plugins git github workflow-aggregator credentials-binding timestamper junit pipeline-stage-view

USER jenkins
