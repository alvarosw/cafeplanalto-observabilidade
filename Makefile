# Cafe Planalto - automacao do laboratorio.
# Execute a partir da raiz do repositorio. Requer: docker, containerlab, make, sudo.
# Sem containerlab no host (macOS, Windows ou Linux): use ./lab.sh, que roda este Makefile num contêiner.

LAB      := cafeplanalto
TOPO     := topology/$(LAB).clab.yml
BRIDGES  := sw-servicos sw-gerencia sw-filial
IMAGENS  := $(notdir $(wildcard images/*))

# sudo so quando nao for root (o lab.sh roda este Makefile como root, dentro de um contêiner).
SUDO     ?= $(if $(filter 0,$(shell id -u)),,sudo)

.PHONY: help build pull bridges up down status test-rede zabbix-provision zabbix-export

# Arquivo de segredos/variaveis (SMTP, senha do Grafana). Sem ele, o lab sobe e o e-mail fica desligado.
ENV_FILE ?= .env
# Caminho absoluto do env passado ao containerlab (env-files do alertmanager e do grafana).
# Sem o arquivo, usa .env.example (valores vazios: e-mail desligado).
CP_ENV_FILE := $(if $(wildcard $(ENV_FILE)),$(abspath $(ENV_FILE)),$(abspath .env.example))

# Imagens publicas usadas direto pela topologia (sem Dockerfile proprio). Tags exatas.
IMAGENS_BASE := prom/blackbox-exporter:v0.29.1 prom/node-exporter:v1.12.1

# Zabbix: API do zabbix-web pela gerencia (IP fixo na topologia). O provisionador roda
# num contêiner descartavel na rede clab-mgmt (administracao, nao coleta).
ZBX_URL     ?= http://172.30.0.200:8080
ZBX_IMG     ?= python:3.12-alpine
ZBX_TIMEOUT ?= 300

help:
	@echo "Alvos: build | pull | bridges | up | down | status | test-rede | zabbix-provision | zabbix-export  (ENV_FILE=.env)"

# Constroi todas as imagens em images/*  (cafeplanalto/<nome>:latest)
build:
	@for img in $(IMAGENS); do \
	  echo ">> docker build cafeplanalto/$$img:latest"; \
	  docker build -t cafeplanalto/$$img:latest images/$$img || exit 1; \
	done

# Baixa as imagens publicas fixadas, se ainda nao existirem localmente (sem consultar o registro a cada make)
pull:
	@for img in $(IMAGENS_BASE); do \
	  docker image inspect $$img >/dev/null 2>&1 || docker pull $$img || exit 1; \
	done

# Cria as bridges do host usadas como switches (idempotente)
bridges:
	@for br in $(BRIDGES); do \
	  ip link show $$br >/dev/null 2>&1 || $(SUDO) ip link add $$br type bridge; \
	  $(SUDO) ip link set $$br up; \
	done

# Build + pull + bridges + deploy (reconfigura se ja houver um lab de mesmo nome) + Zabbix provisionado.
# CP_ENV_FILE vai na linha de comando do sudo (sudo nao repassa o ambiente; a regra do sudoers permite).
up: build pull bridges
	$(SUDO) CP_ENV_FILE=$(CP_ENV_FILE) containerlab deploy -t $(TOPO) --reconfigure
	$(MAKE) zabbix-provision

# Destroi o lab e remove as bridges
down:
	-$(SUDO) containerlab destroy -t $(TOPO) --cleanup
	@for br in $(BRIDGES); do $(SUDO) ip link del $$br 2>/dev/null || true; done

status:
	$(SUDO) containerlab inspect -t $(TOPO)

test-rede:
	./scripts/test-rede.sh

# Aplica zabbix/config/<etapa>/ na API do Zabbix (idempotente). Espera a API ficar pronta.
# Variaveis de e-mail (ZBX_SMTP_*, ALERTA_EMAIL_PARA) vem do arquivo ENV_FILE (padrao .env).
# Sem o arquivo, o provisionador pula so a notificacao por e-mail (sem falhar).
ENV_OPT  := $(if $(wildcard $(ENV_FILE)),--env-file $(abspath $(ENV_FILE)),)

zabbix-provision:
	docker run --rm --network clab-mgmt $(ENV_OPT) -v $(CURDIR)/zabbix:/zabbix:ro $(ZBX_IMG) \
	  python3 -u -I /zabbix/provisionar.py --url $(ZBX_URL) --modo provisionar --timeout $(ZBX_TIMEOUT)

# Exporta templates, hosts e grupos do laboratorio para zabbix/export/ (versionar o resultado)
zabbix-export:
	docker run --rm --network clab-mgmt --user $$(id -u):$$(id -g) -v $(CURDIR)/zabbix:/zabbix $(ZBX_IMG) \
	  python3 -I /zabbix/provisionar.py --url $(ZBX_URL) --modo exportar --export /zabbix/export --timeout $(ZBX_TIMEOUT)
