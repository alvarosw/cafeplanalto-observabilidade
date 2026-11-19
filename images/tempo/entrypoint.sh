#!/bin/sh
# Entrypoint do Tempo (Cafe Planalto). Espera o exec: da topologia configurar o IP em eth1 (CP_ESPERA_IP)
# e depois executa o Tempo como uid 10001 (su-exec). Motivo de root: o exec: usa `ip addr` (CAP_NET_ADMIN).
set -eu
if [ -n "${CP_ESPERA_IP:-}" ]; then
    i=0
    until ip -4 addr show dev eth1 2>/dev/null | grep -q "inet ${CP_ESPERA_IP}/"; do
        i=$((i + 1))
        if [ "$i" -gt 180 ]; then
            echo "[tempo] ${CP_ESPERA_IP} nao apareceu em eth1 apos 180 s; seguindo" >&2
            break
        fi
        sleep 1
    done
fi
exec su-exec 10001:10001 /usr/bin/tempo "$@"
