#!/bin/bash
# Amostragem de docker stats: 20 amostras, uma a cada 15 s (5 min). Somente leitura.
DIR="$(cd "$(dirname "$0")" && pwd)"
T0=$(date +%s)
for i in $(seq -w 1 20); do
  ALVO=$(( T0 + (10#$i - 1) * 15 ))
  AGORA=$(date +%s)
  [ "$ALVO" -gt "$AGORA" ] && sleep $(( ALVO - AGORA ))
  TS=$(date -u +%FT%TZ)
  docker stats --no-stream --format '{{json .}}' | grep '"Name":"clab-cafeplanalto-' > "$DIR/amostra-$i.jsonl"
  echo "$i $TS" >> "$DIR/timestamps.txt"
done
echo "fim_utc=$(date -u +%FT%TZ)" >> "$DIR/coleta.txt"
