#!/usr/bin/env bash
# Café Planalto - roda o laboratorio so com Docker, em qualquer SO (Linux, macOS ou Windows).
#
# O Containerlab e o make rodam num contêiner (imagem oficial do Containerlab), entao o host so
# precisa de Docker e bash (no Windows: Git Bash). Os alvos sao os mesmos do Makefile:
#
#   ./lab.sh up          # build + deploy + provisionamento do Zabbix
#   ./lab.sh status      # estado dos nos
#   ./lab.sh test-rede   # conectividade, DNS e traceroute
#   ./lab.sh down        # destroi o lab e remove as bridges
#
# Como funciona: o repositorio e copiado para um volume Docker (cafeplanalto-lab). O caminho do
# volume existe no host do Docker em qualquer SO (no macOS e no Windows, dentro da VM do Docker),
# entao os binds da topologia resolvem no mesmo lugar para o Containerlab e para o Docker.
# As bridges do lab sao criadas nesse mesmo host (--network host).
set -euo pipefail
cd "$(dirname "$0")"

export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*'   # Git Bash (Windows): nao converter caminhos /var/...
export COPYFILE_DISABLE=1                           # macOS: tar sem arquivos ._*

CLAB_IMG="ghcr.io/srl-labs/clab:0.83.0"
AUX_IMG="alpine:3.20"
VOL="cafeplanalto-lab"
ALVO="${1:-up}"

docker info >/dev/null 2>&1 || { echo "[erro] Docker nao esta rodando (abra o Docker Desktop ou inicie o servico)." >&2; exit 1; }

docker volume create "$VOL" >/dev/null
MP="$(docker volume inspect -f '{{.Mountpoint}}' "$VOL")"

# Copia o repositorio para o volume so ao subir: com o lab no ar, trocar os arquivos montados
# por bind nos contêineres quebraria os binds de arquivo unico.
if [ "$ALVO" = "up" ]; then
  echo ">> copiando o repositorio para o volume $VOL"
  tar -cf - --exclude=.git . | docker run --rm -i -v "$VOL:/dst" "$AUX_IMG" \
    sh -c 'find /dst -mindepth 1 -delete && tar -xf - -C /dst'
fi

TTY=""
[ -t 0 ] && [ -t 1 ] && TTY="-t"

docker run --rm -i $TTY \
  --privileged --network host --pid host \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -v /run/netns:/run/netns \
  -v /var/lib/docker:/var/lib/docker:ro \
  -v /dev/disk:/dev/disk:ro \
  -v "$VOL:$MP" -w "$MP" \
  "$CLAB_IMG" make "${@:-up}"

# O export do Zabbix e gravado no volume; traz de volta para o repositorio.
if [ "$ALVO" = "zabbix-export" ]; then
  docker run --rm -v "$VOL:/src:ro" "$AUX_IMG" tar -cf - -C /src zabbix/export | tar -xf -
  echo ">> zabbix/export atualizado no repositorio"
fi
