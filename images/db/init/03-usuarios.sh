#!/bin/sh
# Usuario de monitoramento: usado pelo template PostgreSQL do Zabbix Agent 2 (etapa 3)
# e pelo postgres_exporter (etapa 4). Recebe apenas leitura de estatisticas (pg_monitor).
set -eu
: "${ZBX_MONITOR_PASSWORD:?defina ZBX_MONITOR_PASSWORD no env do no db}"
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
     -v zbx_pwd="$ZBX_MONITOR_PASSWORD" <<'EOSQL'
CREATE ROLE zbx_monitor LOGIN PASSWORD :'zbx_pwd';
GRANT pg_monitor TO zbx_monitor;
EOSQL
echo "role zbx_monitor criada (pg_monitor)"
