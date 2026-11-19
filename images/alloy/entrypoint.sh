#!/bin/sh
# Entrypoint do Alloy (Cafe Planalto). Espera o exec: da topologia configurar o IP em eth1 (CP_ESPERA_IP),
# depois roda o Alloy como uid/gid 473 (alloy) com o grupo dono do socket do Docker (somente leitura).
set -eu
if [ -n "${CP_ESPERA_IP:-}" ]; then
    i=0
    until ip -4 addr show dev eth1 2>/dev/null | grep -q "inet ${CP_ESPERA_IP}/"; do
        i=$((i + 1))
        if [ "$i" -gt 180 ]; then
            echo "[alloy] ${CP_ESPERA_IP} nao apareceu em eth1 apos 180 s; seguindo" >&2
            break
        fi
        sleep 1
    done
fi
SOCKET=/var/run/docker.sock
if [ -S "$SOCKET" ]; then
    GID_DOCKER=$(stat -c '%g' "$SOCKET")
    exec setpriv --reuid=473 --regid=473 --groups="$GID_DOCKER" /bin/alloy "$@"
fi
echo "[alloy] AVISO: $SOCKET ausente; discovery.docker nao encontra os contêineres" >&2
exec setpriv --reuid=473 --regid=473 --clear-groups /bin/alloy "$@"
