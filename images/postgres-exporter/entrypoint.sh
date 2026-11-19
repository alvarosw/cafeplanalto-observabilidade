#!/bin/sh
# Entrypoint do postgres_exporter (Cafe Planalto): root so para o exec: da rede; depois nobody.
set -eu
exec setuidgid nobody /bin/postgres_exporter "$@"
