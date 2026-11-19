#!/bin/sh
# rotas-keeper.sh - reinstala rotas estaticas com gateway (via) de um roteador
# apos a volta de um enlace de dados. Roda em background (entrypoint.sh).
#
# COMPORTAMENTO
#  1. A cada 1 s le o operstate das interfaces de dados (eth1, eth2, ...).
#  2. SNAPSHOT: enquanto TODAS as interfaces de dados estao "up", o snapshot
#     (rotas "via", exceto default) e SOBRESCRITO com a tabela atual. Nunca e
#     acumulado. Assim, uma rota apagada a mao com o enlace no ar sai do
#     snapshot em ate 1 s e NAO volta sozinha.
#  3. Enquanto qualquer interface de dados estiver "down", o snapshot fica
#     congelado com o conteudo de antes da queda.
#  4. REINSTALACAO: somente quando uma interface passa de "down" para "up"
#     (transicao detectada na leitura do operstate). Nesse caso as rotas do
#     snapshot que estiverem faltando sao reinstaladas com "ip route replace",
#     a cada 1 s, por no maximo JANELA segundos. A janela termina assim que
#     TODAS as rotas do snapshot estao instaladas (normalmente em ~1 s, pois a
#     rota conectada do enlace volta logo apos o up). Nunca se reinstala apenas
#     por notar que uma rota sumiu.
#
# POR QUE (catalogo de falhas do professor)
#  - Falha 1: "ip link set eth1 down" no r-filial. O Linux remove as rotas
#    estaticas cujo proximo salto esta nesse enlace e NAO as reinstala quando
#    o enlace volta. Este script faz a reinstalacao na volta do enlace.
#  - Falha 2: "ip route del 172.20.20.0/24" no r-matriz, com enlace no ar.
#    Esta falha DEVE permanecer ate alguem recoloca-la. Por isso nao ha
#    reinstalacao por ausencia de rota, e a rota apagada sai do snapshot.
#
# LIMITACOES CONHECIDAS
#  - Queda e volta mais rapidas que 1 s podem nao ser percebidas.
#  - Se uma rota nao puder ser reinstalada dentro da janela, ela fica ausente
#    ate a proxima queda/volta. Rotas apagadas a mao apos a janela nunca voltam.

SNAP=/run/rotas-snapshot.txt
PREV=/run/rotas-estado-anterior.txt
JANELA=10
restante=0

mkdir -p /run
: > "$SNAP"
: > "$PREV"

ifaces() { ls /sys/class/net | grep -E '^eth[1-9][0-9]*$'; }
estado() { cat "/sys/class/net/$1/operstate" 2>/dev/null; }

# Reinstala as rotas do snapshot que estao faltando.
# Retorna 0 se, ao final, todas as rotas do snapshot estao presentes.
reinstala() {
    faltou=0
    while read -r rota; do
        [ -n "$rota" ] || continue
        if ! ip route show | grep -qF "$rota"; then
            ip route replace $rota 2>/dev/null
            ip route show | grep -qF "$rota" || faltou=1
        fi
    done < "$SNAP"
    return $faltou
}

while sleep 1; do
    todas_up=1
    volta=0
    : > "$PREV.new"
    for i in $(ifaces); do
        s=$(estado "$i")
        p=$(awk -v i="$i" '$1 == i { print $2 }' "$PREV")
        echo "$i $s" >> "$PREV.new"
        [ "$s" = up ] || todas_up=0
        if [ -s "$PREV" ] && [ "$s" = up ] && [ "$p" != up ]; then
            volta=1
        fi
    done
    mv "$PREV.new" "$PREV"

    if [ "$volta" = 1 ]; then
        restante=$JANELA
    fi

    if [ "$restante" -gt 0 ]; then
        if reinstala; then
            restante=0          # janela encerrada: snapshot integralmente restaurado
        else
            restante=$((restante - 1))
        fi
    elif [ "$todas_up" = 1 ]; then
        ip route show | grep ' via ' | grep -v '^default' > "$SNAP.new" 2>/dev/null
        mv "$SNAP.new" "$SNAP"
    fi
done
