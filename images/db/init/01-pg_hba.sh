#!/bin/sh
# Restringe o acesso de rede: somente a LAN de servicos (172.20.0.0/16) e loopback, com scram-sha-256.
# A regra generica "host all all all" gerada pela imagem e removida.
set -eu
HBA="$PGDATA/pg_hba.conf"
sed -i '/^host[[:space:]]\+all[[:space:]]\+all[[:space:]]\+all[[:space:]]/d' "$HBA"
cat >> "$HBA" <<'HBA_EOF'
# Cafe Planalto: LAN de servicos (api, web, exporters) e loopback
host    all    all    172.20.0.0/16    scram-sha-256
host    all    all    127.0.0.1/32     scram-sha-256
HBA_EOF
echo "pg_hba.conf ajustado: acesso de rede somente a 172.20.0.0/16"
