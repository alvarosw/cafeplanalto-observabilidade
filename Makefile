# Cafe Planalto - automacao do laboratorio.
# Execute a partir da raiz do repositorio. Requer: docker, containerlab, make, sudo.

LAB      := cafeplanalto
TOPO     := topology/$(LAB).clab.yml
BRIDGES  := sw-servicos sw-gerencia sw-filial
IMAGENS  := $(notdir $(wildcard images/*))

.PHONY: help build bridges up down status test-rede

help:
	@echo "Alvos: build | bridges | up | down | status | test-rede"

# Constroi todas as imagens em images/*  (cafeplanalto/<nome>:latest)
build:
	@for img in $(IMAGENS); do \
	  echo ">> docker build cafeplanalto/$$img:latest"; \
	  docker build -t cafeplanalto/$$img:latest images/$$img || exit 1; \
	done

# Cria as bridges do host usadas como switches (idempotente)
bridges:
	@for br in $(BRIDGES); do \
	  ip link show $$br >/dev/null 2>&1 || sudo ip link add $$br type bridge; \
	  sudo ip link set $$br up; \
	done

# Build + bridges + deploy (reconfigura se ja houver um lab de mesmo nome)
up: build bridges
	sudo containerlab deploy -t $(TOPO) --reconfigure

# Destroi o lab e remove as bridges
down:
	-sudo containerlab destroy -t $(TOPO) --cleanup
	@for br in $(BRIDGES); do sudo ip link del $$br 2>/dev/null || true; done

status:
	sudo containerlab inspect -t $(TOPO)

test-rede:
	./scripts/test-rede.sh
