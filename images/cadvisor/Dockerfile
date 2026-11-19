# cAdvisor do Cafe Planalto (172.20.99.26). Imagem oficial fixada + iproute2 (comando ip do exec:).
# v0.57.0: a 0.53 nao identifica a camada RW com o store do containerd (Docker 29, driver overlayfs) e nao
# registra os contêineres (sem label name). Ver README, secao Prometheus.
# A imagem oficial e Alpine e roda como root (necessario para ler cgroups e o Docker).
FROM ghcr.io/google/cadvisor:v0.57.0

USER root
RUN apk add --no-cache iproute2
