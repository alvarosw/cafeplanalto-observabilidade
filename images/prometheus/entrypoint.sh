#!/bin/sh
# Entrypoint do Prometheus (Cafe Planalto). Roda como root so ate o exec: da topologia
# configurar a rede; o processo do Prometheus segue como nobody (usuario da imagem oficial).
set -eu
exec setuidgid nobody /bin/prometheus "$@"
