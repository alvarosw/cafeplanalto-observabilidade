#!/bin/bash
# Helper de coleta de evidencias (validador independente da Etapa 3, Zabbix).
# Uso: source lib.sh; t_begin ID "titulo"; t_run "comando"; t_note "..."; t_end; t_result ...
ROOT=/home/albus/development/ifba/redes
V3=$ROOT/validacao/etapa3
EVDIR=$V3/evidencias
TMP=$V3/tmp
RES=$TMP/resultados.jsonl
EVF=""
mkdir -p "$EVDIR" "$TMP"

t_begin() {
  EVF="$EVDIR/$1.txt"
  {
    echo "# Teste $1 - $2"
    echo "# Inicio (date -Is): $(date -Is)"
    echo "# Evidencia BRUTA: stdout+stderr de cada comando, seguido de [exit=N]"
    echo
  } > "$EVF"
}
t_run() {
  echo "\$ $1" >> "$EVF"
  ( cd "$ROOT" && bash -c "$1" ) >> "$EVF" 2>&1
  local rc=$?
  echo "[exit=$rc]" >> "$EVF"
  echo >> "$EVF"
  return $rc
}
t_note() { echo "# NOTA: $*" >> "$EVF"; echo >> "$EVF"; }
t_end() { echo "# Fim (date -Is): $(date -Is)" >> "$EVF"; }
# t_result ID REQUISITO DESCRICAO ENTRADA ESPERADO OBTIDO PASSOU|FALHOU|PARCIAL [EVIDENCIA]
t_result() {
  local ev="${8:-evidencias/$1.txt}"
  python3 -I -c '
import json, sys
id_, req, desc, ent, esp, obt, res, ev, path, ts = sys.argv[1:11]
rec = dict(id=id_, requisito=req, descricao=desc, entrada=ent, esperado=esp, obtido=obt,
           resultado=res, evidencia=ev, timestamp=ts)
open(path, "a", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False) + "\n")
' "$1" "$2" "$3" "$4" "$5" "$6" "$7" "$ev" "$RES" "$(date -Is)"
}
