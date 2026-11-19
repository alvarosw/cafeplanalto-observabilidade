#!/bin/sh
# Entrypoint do Zabbix Web: espera o exec: configurar o IP (CP_ESPERA_IP) e chama o
# entrypoint oficial (nginx + php-fpm, que ja trata os usuarios). Motivo de root: `ip addr`.
set -eu
if [ -n "${CP_ESPERA_IP:-}" ]; then
    i=0
    until ip -4 addr show dev eth1 2>/dev/null | grep -q "inet ${CP_ESPERA_IP}/"; do
        i=$((i + 1))
        if [ "$i" -gt 180 ]; then
            echo "[entrypoint] ${CP_ESPERA_IP} nao apareceu em eth1 apos 180 s; seguindo" >&2
            break
        fi
        sleep 1
    done
fi
exec /usr/bin/docker-entrypoint "$@"
