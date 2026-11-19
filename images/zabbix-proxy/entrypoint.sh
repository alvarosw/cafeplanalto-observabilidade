#!/bin/sh
# Entrypoint das imagens Zabbix do Cafe Planalto.
# 1) Espera o exec: da topologia configurar o IP em eth1 (CP_ESPERA_IP), porque o
#    servico (ex.: zabbix_server, que conecta no banco ao iniciar) precisa da rede.
# 2) Chama o entrypoint oficial da imagem como usuario zabbix (su-exec). Ele gera a
#    configuracao a partir das variaveis de ambiente e executa o binario (argv[1]).
#    O entrypoint oficial 8.0 so reconhece o papel do contêiner se o binario for argv[1].
#    Por isso o su-exec envolve o entrypoint oficial (e nao o binario).
# Motivo de root no contêiner: o exec: da topologia usa `ip addr` (CAP_NET_ADMIN).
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
exec su-exec zabbix /usr/bin/docker-entrypoint "$@"
