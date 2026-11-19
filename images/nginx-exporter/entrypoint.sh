#!/bin/sh
# Entrypoint do nginx-prometheus-exporter (Cafe Planalto): root so para o exec: da rede; depois uid 1001.
set -eu
exec su-exec 1001:1001 /usr/bin/nginx-prometheus-exporter "$@"
