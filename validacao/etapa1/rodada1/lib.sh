#!/bin/bash
# Helper de coleta de evidencias (validador independente da Etapa 1).
# Uso: source lib.sh; t_begin ID "titulo"; t_run "comando"; t_end
ROOT=/home/albus/development/ifba/redes
EVDIR=$ROOT/validacao/etapa1/evidencias
EVF=""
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
