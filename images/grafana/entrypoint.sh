#!/bin/sh
# Entrypoint do Grafana (Cafe Planalto). A senha do admin vem de GRAFANA_ADMIN_PASSWORD (.env);
# sem ela, usa o padrao de laboratorio documentado em .env.example. O servico roda como uid 472.
set -eu
export GF_SECURITY_ADMIN_PASSWORD="${GRAFANA_ADMIN_PASSWORD:-CafePlanalto2026}"
exec su-exec 472:472 /run.sh "$@"
