#!/bin/sh
# Inicializa o roteador: gera o snmpd.conf com o hostname do nó,
# gera as chaves do sshd, inicia o sshd e o rotas-keeper em background e mantém o snmpd
# em foreground como processo principal.
set -e

HOST="$(hostname)"
LOC="${SNMP_LOCATION:-Laboratorio Cafe Planalto}"
sed -e "s|__HOSTNAME__|${HOST}|g" -e "s|__LOCATION__|${LOC}|g" \
    /etc/snmp/snmpd.conf.tpl > /etc/snmp/snmpd.conf

ssh-keygen -A >/dev/null 2>&1
/usr/sbin/sshd

# Reinstala rotas estaticas apos queda de enlace (ver rotas-keeper.sh)
/usr/local/bin/rotas-keeper.sh >/dev/null 2>&1 &
echo "[entrypoint] ${HOST}: sshd iniciado, snmpd em foreground"

exec snmpd -f -Lo
