# Café Planalto - Laboratório de Redes

Laboratório de redes com Containerlab: duas unidades (matriz e filial) ligadas por
enlace WAN, com roteamento estático, firewall, DNS interno e monitoramento.
O contrato de endereços, nomes e convenções está em [docs/arquitetura.md](docs/arquitetura.md).

**Status:** Etapa 2 (loja em três camadas e carga contínua), sobre a Etapa 1
(topologia de rede, roteamento e DNS). Zabbix, Prometheus e demais serviços entram nas próximas etapas.

## Pré-requisitos

- Linux com Docker Engine (testado com Docker 29) e acesso ao grupo `docker`.
- Containerlab 0.83 ou superior. Instalação oficial:

  ```sh
  bash -c "$(curl -sL https://get.containerlab.dev)"
  ```

- `make`, `python3` (opcional, só para validar o YAML) e `sudo` sem senha
  para o Containerlab e para criar as bridges do host.
- Módulo do kernel `sch_netem` (usado pelo `tc netem` nos testes de WAN).

## Uso

A partir da raiz do repositório:

| Comando | O que faz |
|---|---|
| `make up` | Constrói as imagens, cria as bridges (`sw-servicos`, `sw-gerencia`, `sw-filial`) e sobe o lab |
| `make down` | Destrói o lab e remove as bridges |
| `make status` | Mostra o estado dos contêineres (`containerlab inspect`) |
| `make test-rede` | Checagem rápida de conectividade, DNS e roteamento |
| `make build` | Só reconstrói as imagens em `images/*` |

`make up` funciona a partir de um estado limpo (sem passos manuais).

## Entrando nos nós

Os nós são contêineres chamados `clab-cafeplanalto-<nó>`:

```sh
docker exec -it clab-cafeplanalto-r-matriz sh
docker exec -it clab-cafeplanalto-cliente-carga sh
```

Os roteadores aceitam SSH (somente da LAN de gerência 172.20.99.0/24 no r-matriz)
com usuário `root` e a senha de laboratório definida em `images/roteador/Dockerfile`.
Não use essa senha fora do laboratório.

## Endereçamento (resumo)

| Segmento | Rede | Equipamentos principais |
|---|---|---|
| WAN matriz-filial | 10.0.0.0/30 | r-matriz (.1), r-filial (.2) |
| LAN Serviços | 172.20.10.0/24 (gw .1) | dns .10 (ns-dns), web .20, api .21, db .22 (ns-db) |
| LAN Gerência | 172.20.99.0/24 (gw .1) | zabbix-server .10 a loki .23 |
| LAN Filial | 172.20.20.0/24 (gw .1) | cliente-carga .20, sonda .30 |
| Gerência fora de banda | 172.30.0.0/24 | eth0 de todos os nós (só administração e internet) |

A tabela completa e as rotas estáticas estão em [docs/arquitetura.md](docs/arquitetura.md).
A topologia fica em [topology/cafeplanalto.clab.yml](topology/cafeplanalto.clab.yml).

## Serviços com IP próprio: dns e db

Os IPs 172.20.10.10 e 172.20.10.22 pertencem aos nós `ns-dns` e `ns-db`, que são os
donos do namespace de rede. Os contêineres `dns` e `db` compartilham esse namespace
(`network-mode: container:ns-*`). Assim, parar e iniciar o serviço não perde o IP
nem as rotas, que só são aplicadas no deploy.

```sh
docker stop clab-cafeplanalto-dns     # DNS deixa de responder
docker start clab-cafeplanalto-dns    # volta em poucos segundos, com o mesmo IP
docker stop clab-cafeplanalto-db      # ping 172.20.10.22 continua respondendo (o host esta vivo)
```

## Loja

Loja em três camadas, com um cliente de carga na filial:

| Nó | IP | Função |
|---|---|---|
| web | 172.20.10.20 | nginx: página da loja em `/` e proxy reverso em `/api/` |
| api | 172.20.10.21 | FastAPI (porta 8000): catálogo, pedidos, métricas, logs e modo caos |
| db | 172.20.10.22 (ns-db) | PostgreSQL 16 com o esquema e 8 cafés de exemplo |
| cliente-carga | 172.20.20.20 (filial) | k6 em loop, cerca de 10 req/s pela WAN |

A loja fica em `http://loja.cafeplanalto.lab/` (ou `http://172.20.10.20/`).

### Endpoints

Pela loja, o prefixo é `/api` (o nginx o remove). Direto na API, use `http://172.20.10.21:8000`.

| Método | Rota | Descrição |
|---|---|---|
| GET | `/produtos` | catálogo, em JSON |
| POST | `/pedidos` | corpo `{"produto_id": int, "quantidade": int}`; 201 com o pedido; 404 se o produto não existe |
| GET | `/health` | 200 `{"status":"ok","db":"ok"}` se o banco responde `SELECT 1`; senão 503 |
| GET | `/metrics` | métricas Prometheus |
| GET, POST | `/admin/caos` | estado e controle do modo caos |

### Criar pedido a partir da filial

```sh
docker exec clab-cafeplanalto-cliente-carga curl -s -X POST \
  -H 'Content-Type: application/json' \
  -d '{"produto_id": 2, "quantidade": 1}' \
  http://loja.cafeplanalto.lab/api/pedidos

docker exec clab-cafeplanalto-cliente-carga curl -s http://loja.cafeplanalto.lab/api/produtos
```

### Modo caos

O caos afeta só `/produtos` e `/pedidos` (não `/health`, `/metrics` nem `/admin`).
Aceita JSON no corpo ou query string. Campos omitidos mantêm o valor atual; zero desliga.

```sh
# ligar: 800 ms de atraso e 20% de respostas 500
docker exec clab-cafeplanalto-cliente-carga curl -s -X POST \
  'http://172.20.10.21:8000/admin/caos?latencia_ms=800&taxa_erro=0.2'

# desligar
docker exec clab-cafeplanalto-cliente-carga curl -s -X POST \
  -H 'Content-Type: application/json' -d '{"latencia_ms":0,"taxa_erro":0}' \
  http://172.20.10.21:8000/admin/caos

# estado atual
docker exec clab-cafeplanalto-cliente-carga curl -s http://172.20.10.21:8000/admin/caos
```

### Credenciais de laboratório

Definidas no `env:` dos nós `db` e `api` em `topology/cafeplanalto.clab.yml`. Não use fora do laboratório.

| Serviço | Usuário | Senha | Uso |
|---|---|---|---|
| PostgreSQL (base `loja`) | `loja` | `loja` | aplicação (é superusuário, só para o lab) |
| PostgreSQL | `zbx_monitor` | `ZbxMonitor2026` | monitoramento (papel `pg_monitor`): Zabbix (etapa 3) e postgres_exporter (etapa 4) |

O banco aceita conexões de rede somente de 172.20.0.0/16 (`images/db/init/01-pg_hba.sh`).

### Banco fora do ar

```sh
docker stop clab-cafeplanalto-db    # /health vira 503; /produtos e /pedidos respondem 503 em ~2 s
docker start clab-cafeplanalto-db   # a API se reconecta sozinha em ~8 s, sem reiniciar
```

### Métricas, logs e traces

- `http://172.20.10.21:8000/metrics`: `http_requests_total{rota,metodo,status}`,
  `http_request_duration_seconds{rota}`, `pedidos_criados_total`, `pedidos_valor_reais_total`
  e `db_pool_conexoes_em_uso`. Rota desconhecida vira `outra`; IDs nunca viram label.
- Logs: uma linha JSON por requisição em stdout (`docker logs clab-cafeplanalto-api` e
  `docker logs clab-cafeplanalto-web`).
- Traces: a API exporta OTLP gRPC para `tempo.cafeplanalto.lab:4317` e o nginx para
  `172.20.99.24:4317`. Até a etapa 5 não há Tempo: as exportações falham em silêncio e a loja não é afetada.

### Carga contínua

O `cliente-carga` faz cerca de 10 req/s (cerca de 80% produtos, 20% pedidos e uma pequena
fração da página `/`) contra `http://loja.cafeplanalto.lab`. A taxa vem de `CARGA_RPS`
(faixa 5 a 20) no `env:` da topologia; mudar exige `make down && make up`. Falhas (loja
fora, DNS fora) viram erros do k6 e não encerram o processo, que o wrapper relança se sair.

### Decisões da loja

- **nginx para a API por IP fixo** (172.20.10.21). Assim o nginx sobe e atende `/api/` mesmo
  com o DNS fora (falha 7 do catálogo). Com nome, o upstream dependeria do resolver a cada requisição.
- **API para o banco pelo nome** (`db.cafeplanalto.lab`), como definido. Conexões já abertas
  no pool continuam sem DNS; novas conexões dependem dele.
- **k6 com `noConnectionReuse`**: cada requisição abre conexão e resolve o nome de novo. Sem
  isso o keep-alive mascara a queda do DNS.

## Roteadores

Os roteadores não têm rota padrão (`ip route del default` no `exec:`): o tráfego sem
rota falha localmente com `Network unreachable`. Uma rota estática apagada à mão
(`ip route del 172.20.20.0/24` no r-matriz) não é reinstalada. Já as rotas perdidas
por queda de enlace (`ip link set eth1 down` no r-filial) voltam quando o enlace sobe.
O comportamento e o motivo estão no cabeçalho de `images/roteador/rotas-keeper.sh`.

## Estrutura

```
topology/cafeplanalto.clab.yml   topologia (nós, links, exec de IPs e rotas)
images/roteador/                 Alpine + snmpd + nftables + sshd (r-matriz e r-filial)
images/dns/                      CoreDNS com a zona cafeplanalto.lab
images/host/                     imagem placeholder dos hosts (ns-*, sonda e demais até as próximas etapas)
images/api/                      API FastAPI da loja (Python 3.12, métricas, logs, caos, OTel)
images/db/                       PostgreSQL 16 com esquema, seed e usuário de monitoramento
images/web/                       nginx com OpenTelemetry: página da loja e proxy /api/
images/cliente-carga/            k6 em loop (carga contínua da filial)
scripts/test-rede.sh             checagem rápida (make test-rede)
docs/arquitetura.md              contrato do projeto
```

## Em construção

- Zabbix (servidor, web, banco e proxy): próximas etapas.
- Prometheus, Alertmanager, Grafana, Loki, Tempo, Alloy e exporters: próximas etapas.
- Zabbix Agent 2 e node_exporter em `ns-dns` e `ns-db`: próximas etapas.
