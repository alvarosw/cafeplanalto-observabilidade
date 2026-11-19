#!/bin/sh
# Wrapper da carga continua. Relanca o k6 se ele sair (ex.: erro interno), para o trafego nunca parar.
# Variaveis: CARGA_RPS (5 a 20, padrao 10), CARGA_PRODUTOS_N (padrao 8), LOJA_URL.
set -u

RPS="${CARGA_RPS:-10}"
case "$RPS" in
    ''|*[!0-9]*) echo "aviso: CARGA_RPS invalido ($RPS), usando 10"; RPS=10 ;;
esac
if [ "$RPS" -lt 5 ] || [ "$RPS" -gt 20 ]; then
    echo "aviso: CARGA_RPS=$RPS fora da faixa 5-20, usando 10"
    RPS=10
fi
export CARGA_RPS="$RPS"

while true; do
    echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) iniciando k6 (rps=$RPS, alvo=${LOJA_URL:-http://loja.cafeplanalto.lab})"
    k6 run --quiet /opt/carga/carga.js
    rc=$?
    echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) k6 terminou (codigo $rc); reiniciando em 5 s"
    sleep 5
done
