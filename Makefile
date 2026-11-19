# Cafe Planalto - automacao do laboratorio.
# Execute a partir da raiz do repositorio. Requer: docker, containerlab, make, sudo.

LAB      := cafeplanalto
TOPO     := topology/$(LAB).clab.yml
BRIDGES  := sw-servicos sw-gerencia sw-filial
IMAGENS  := $(notdir $(wildcard images/*))

.PHONY: help build bridges up down status test-rede zabbix-provision zabbix-export

# Zabbix: API do zabbix-web pela gerencia (IP fixo na topologia). O provisionador roda
# num contêiner descartavel na rede clab-mgmt (administracao, nao coleta).
ZBX_URL     ?= http://172.30.0.200:8080
ZBX_IMG     ?= python:3.12-alpine
ZBX_TIMEOUT ?= 300

help:
	@echo "Alvos: build | bridges | up | down | status | test-rede | zabbix-provision | zabbix-export  (ENV_FILE=.env)"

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

# Build + bridges + deploy (reconfigura se ja houver um lab de mesmo nome) + Zabbix provisionado
up: build bridges
	sudo containerlab deploy -t $(TOPO) --reconfigure
	$(MAKE) zabbix-provision

# Destroi o lab e remove as bridges
down:
	-sudo containerlab destroy -t $(TOPO) --cleanup
	@for br in $(BRIDGES); do sudo ip link del $$br 2>/dev/null || true; done

status:
	sudo containerlab inspect -t $(TOPO)

test-rede:
	./scripts/test-rede.sh

# Aplica zabbix/config/<etapa>/ na API do Zabbix (idempotente). Espera a API ficar pronta.
# Variaveis de e-mail (ZBX_SMTP_*, ALERTA_EMAIL_PARA) vem do arquivo ENV_FILE (padrao .env).
# Sem o arquivo, o provisionador pula so a notificacao por e-mail (sem falhar).
ENV_FILE ?= .env
ENV_OPT  := $(if $(wildcard $(ENV_FILE)),--env-file $(abspath $(ENV_FILE)),)

zabbix-provision:
	docker run --rm --network clab-mgmt $(ENV_OPT) -v $(CURDIR)/zabbix:/zabbix:ro $(ZBX_IMG) \
	  python3 -I /zabbix/provisionar.py --url $(ZBX_URL) --modo provisionar --timeout $(ZBX_TIMEOUT)

# Exporta templates, hosts e grupos do laboratorio para zabbix/export/ (versionar o resultado)
zabbix-export:
	docker run --rm --network clab-mgmt --user $$(id -u):$$(id -g) -v $(CURDIR)/zabbix:/zabbix $(ZBX_IMG) \
	  python3 -I /zabbix/provisionar.py --url $(ZBX_URL) --modo exportar --export /zabbix/export --timeout $(ZBX_TIMEOUT)
