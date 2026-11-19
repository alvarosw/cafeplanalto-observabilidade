#!/bin/sh
# Acesso de rede ao banco do Zabbix somente da LAN de Gerencia (server e web, 172.20.99.0/24).
set -eu
HBA="$PGDATA/pg_hba.conf"
sed -i '/^host[[:space:]]\+all[[:space:]]\+all[[:space:]]\+all[[:space:]]/d' "$HBA"
cat >> "$HBA" <<'HBA_EOF'
# Cafe Planalto: zabbix-server (172.20.99.10) e zabbix-web (172.20.99.11)
host    all    all    172.20.99.0/24    scram-sha-256
host    all    all    127.0.0.1/32     scram-sha-256
HBA_EOF
echo "pg_hba.conf do zabbix-db ajustado: acesso somente de 172.20.99.0/24"
