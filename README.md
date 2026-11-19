# Café Planalto - Laboratório de Redes

Laboratório de redes com Containerlab: duas unidades (matriz e filial) ligadas por
enlace WAN, com roteamento estático, firewall, DNS interno e monitoramento.
O contrato de endereços, nomes e convenções está em [docs/arquitetura.md](docs/arquitetura.md).

**Status:** Etapa 5 (logs centralizados com Loki e Alloy; correlação métrica→log→trace; dois SLOs com error budget
e alertas de burn rate; traces com Tempo; plugin Zabbix no Grafana), sobre a 4 (Prometheus, Alertmanager e Grafana),
a 3b (Zabbix), a 3a (Zabbix 8.0 LTS), a 2 (loja e carga) e a 1 (rede e DNS).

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
| `make zabbix-provision` | Aplica a configuração do Zabbix (`zabbix/config/`) e lê o e-mail do `.env` (`ENV_FILE=outro.env` troca o arquivo); `make up` já chama. É idempotente |
| `make zabbix-export` | Exporta templates, hosts, grupos e o mapa do Zabbix para `zabbix/export/` |
| `make status` | Mostra o estado dos contêineres (`containerlab inspect`) |
| `make test-rede` | Checagem rápida de conectividade, DNS e roteamento |
| `make build` | Só reconstrói as imagens em `images/*` |
| `make pull` | Baixa as imagens públicas fixadas (blackbox, node_exporter), se faltarem. `make up` já chama |
| `make up ENV_FILE=outro.env` | Sobe o lab lendo as variáveis de e-mail e do Grafana de outro arquivo (padrão `.env`) |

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
  `172.20.99.24:4317`. Desde a etapa 5 o Tempo recebe os dois (ver a seção Etapa 5).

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
images/host/                     imagem placeholder da etapa 1; sem nó usando desde a etapa 5 (mantida, não é construída por padrão em uso)
images/loki/, images/tempo/, images/alloy/   imagens finas da etapa 5 (logs e traces; ver a seção Etapa 5)
loki/loki.yml, tempo/tempo.yaml, alloy/config.alloy   configuração do Loki, do Tempo e do coletor Alloy (etapa 5)
images/api/                      API FastAPI da loja (Python 3.12, métricas, logs, caos, OTel)
images/db/                       PostgreSQL 16 com esquema, seed e usuário de monitoramento
images/web/                       nginx com OpenTelemetry: página da loja e proxy /api/
images/cliente-carga/            k6 em loop (carga contínua da filial)
images/prometheus/, images/alertmanager/, images/grafana/, images/cadvisor/, images/postgres-exporter/, images/nginx-exporter/
                                 imagens finas (etapa 4): trocam o usuário depois do exec: da rede (ver docs/arquitetura.md)
sonda/blackbox.yml               módulos do blackbox da filial (http, dns, icmp)
prometheus/                      prometheus.yml (scrape) e rules/ (alertas e regras de gravação)
alertmanager/                    modelo de configuração, receptor sem e-mail, template de e-mail em português
grafana/provisioning/            datasource Prometheus e provedor de dashboards
grafana/dashboards/              dashboards USE, RED e Negócio (JSON, uids cp-use, cp-red, cp-negocio)
images/zabbix-*/                 Zabbix 8.0: server, web, db, proxy e agent (imagens finas sobre as oficiais)
zabbix/provisionar.py            provisionador (stdlib, API JSON-RPC, idempotente)
zabbix/config/3a/                configuração versionada da etapa 3a (grupos, templates, hosts, proxy)
zabbix/config/3b/                etapa 3b: host zabbix-server, mapa, cenário web, triggers, dependências, notificação, dashboard
zabbix/export/                   export dos templates, hosts e mapa do laboratório (make zabbix-export)
scripts/test-rede.sh             checagem rápida (make test-rede)
docs/arquitetura.md              contrato do projeto
```

## Prometheus, Alertmanager e Grafana (etapa 4)

Tudo sobe com `make up` e está no repositório: topologia, configuração do Prometheus, regras, modelo do
Alertmanager, provisionamento e JSON dos dashboards. Não há passo manual.

### Acessos

| Serviço | Endereço | Login | IP na rede de dados |
|---|---|---|---|
| Grafana | http://localhost:3000 | `admin` / `GRAFANA_ADMIN_PASSWORD` (padrão de laboratório `CafePlanalto2026`, em `.env.example`) | 172.20.99.22 |
| Prometheus | http://localhost:9091 | sem login | 172.20.99.20 |
| Alertmanager | http://localhost:9093 | sem login | 172.20.99.21 |
| cAdvisor | 172.20.99.26:8080 (sem porta publicada) | | 172.20.99.26 |
| Loki | 172.20.99.23:3100 (sem porta publicada) | | 172.20.99.23 |
| Tempo | 172.20.99.24:3200 (API) e 4317/4318 (OTLP) | | 172.20.99.24 |
| Alloy | 172.20.99.25:12345 (sem porta publicada) | | 172.20.99.25 |

A porta 9090 do host está ocupada pelo `mcp-hub-proxy` (outro serviço, fora do lab). Por isso o Prometheus
publica **9091** no host (dentro do contêiner continua 9090). Não derrubei o `mcp-hub-proxy`.

### Alvos

Todos os alvos são raspados pela rede de dados (172.20.x e 10.0.0.x). Só a sonda da filial é raspada pela WAN.

| Job | Alvo (instance) | Fonte |
|---|---|---|
| node | dns, web, api, db (netns dos serviços), r-matriz, r-filial | node_exporter em sidecar, porta 9100 |
| api | api (172.20.10.21:8000) | `/metrics` da FastAPI |
| cadvisor | cadvisor (172.20.99.26:8080) | métricas por contêiner |
| postgres | postgres-exporter (172.20.10.30:9187) | postgres_exporter, usuário `zbx_monitor` (papel `pg_monitor`) |
| nginx | nginx-exporter (172.20.10.31:9113) | `stub_status` da loja (`/nginx_status`) |
| dns-coredns | dns (172.20.10.10:9153) | CoreDNS |
| alertmanager, prometheus | próprios | métricas internas |
| blackbox-http, blackbox-dns, blackbox-icmp | alvo (`alvo`) | blackbox na sonda, 172.20.20.30:9115 |

Labels: `job`, `instance` (nome do host ou do alvo) e `site` (`matriz` ou `filial`). Nas sondas, `alvo` nomeia o destino
(`loja-pagina`, `loja-catalogo`, `dns-loja`, `r-matriz-wan`, `r-filial-wan`, `r-filial-lan`, `r-matriz-gerencia`, `r-matriz-servicos`).

**node_exporter em contêiner.** Os sidecars leem o kernel compartilhado do host: CPU, memória e disco são do host (o mesmo
valor em todos os sidecars). A rede é a do netns de cada serviço. O detalhe por contêiner vem do cAdvisor.

### Sondas da filial (blackbox)

O contêiner `sonda` (172.20.20.30) roda o blackbox exporter oficial com `sonda/blackbox.yml`:

- `http_2xx`: GET em `http://loja.cafeplanalto.lab/` e `/api/produtos`, aceita só 200, prefere IPv4.
- `dns`: consulta A de `loja.cafeplanalto.lab` no DNS 172.20.10.10 e valida que a resposta contém 172.20.10.20.
- `icmp`: 10.0.0.1, 10.0.0.2, 172.20.20.1, 172.20.99.1 e 172.20.10.1. O ICMP usa socket raw: o contêiner tem
  `NET_RAW` e o processo roda como root (exigência do socket raw na imagem oficial).

O Prometheus da matriz usa o relabel padrão de multi-target: o alvo real vai para `target` e o scrape vai para a sonda.

| Falha | Como aparece |
|---|---|
| WAN fora (`ip link set eth1 down` no r-filial) | `up{job=~"blackbox-.*"} == 0` (o scrape pela WAN falha) |
| Rota removida (`ip route del 172.20.20.0/24` no r-matriz) | igual: a sonda some do Prometheus |
| Enlace lento (netem) | `probe_duration_seconds` sobe (ICMP até 10.0.0.1 e 172.20.10.1) |
| DNS parado | `probe_success{job="blackbox-dns"} == 0`; a loja da filial também falha, porque a sonda resolve o nome pelo DNS interno |

### Alertas

Arquivo `prometheus/rules/alertas.yml`. `critical` é sintoma que o usuário percebe; `warning` é causa ou condição de
infraestrutura. Todos têm `for:` curto (30 s a 2 min), `severity` e as anotações `summary` e `description` em português.

| Alerta | Severidade | for | Condição |
|---|---|---|---|
| LojaIndisponivelFilial | critical | 1 m | sonda HTTP da filial sem 200 |
| SondaFilialInacessivel | critical | 30 s | `up{job=~"blackbox-.*"} == 0` |
| LojaLenta | critical | 30 s | p95 total da API acima de 0,3 s (`loja:latencia_p95:1m`) |
| TaxaErrosAlta | critical | 30 s | 5xx acima de 5% (`loja:http_erros:ratio_rate1m`) |
| ApiForaDoAr | critical | 30 s | `up{job="api"} == 0` |
| PostgresForaDoAr | critical | 30 s | `pg_up == 0` |
| DnsFalhando | warning | 30 s | sonda DNS falha |
| RoteadorInacessivel | warning | 1 m | sonda ICMP falha |
| LatenciaWanAlta | warning | 1 m | ICMP até 10.0.0.1, 172.20.10.1 ou 172.20.99.1 acima de 200 ms |
| CpuAltaHost | warning | 2 m | CPU do host acima de 85% |
| MemoriaAltaHost | warning | 2 m | memória do host acima de 90% |
| ContainerReiniciando | warning | 30 s | início de contêiner mudou nos últimos 5 min (cAdvisor) |
| ExportadorIndisponivel | warning | 1 m | `up` = 0 em node, cadvisor, postgres ou nginx |

### Regras de gravação

Arquivo `prometheus/rules/regras-gravacao.yml`. Convenção `nivel:metrica:operacoes`; `rota="total"` é o agregado:

- `loja:http_requests:rate1m` (por rota, método e status)
- `loja:http_erros:ratio_rate1m` (por rota e total)
- `loja:latencia_p50:1m`, `loja:latencia_p95:1m` e `loja:latencia_p99:1m` (por rota e total)
- `loja:pedidos:rate1m`, `loja:faturamento_reais:rate1m` e `loja:ticket_medio:ratio_rate5m`

Usadas em painéis (RED e Negócio) e em alertas (`LojaLenta` usa `loja:latencia_p95:1m`; `TaxaErrosAlta` usa
`loja:http_erros:ratio_rate1m`).

### Dashboards

Pasta **Café Planalto**. Os JSON estão em `grafana/dashboards/` e são provisionados (`allowUiUpdates: false`).

| Dashboard | UID | Conteúdo |
|---|---|---|
| Infraestrutura — método USE | `cp-use` | CPU, memória, disco e rede por utilização, saturação e erros (node_exporter); contêineres (CPU, memória, escrita em disco, reinícios, OOM) pelo cAdvisor; sondas da filial; PostgreSQL e nginx |
| Aplicação — método RED | `cp-red` | taxa por rota e status, taxa de 5xx, p50/p95/p99 com linha de 300 ms, nginx, pool do banco; painel de logs de erro do Loki e data links para o Explore (etapa 5) |
| SLO da loja — disponibilidade e latência | `cp-slo` | SLI atual e objetivo (30 dias), orçamento de erro restante, consumo ao longo do tempo, burn rate e alertas SLO (etapa 5) |
| Visão combinada — Zabbix, Prometheus e WAN | `cp-combinado` | problemas do Zabbix, métricas da loja e latência ICMP da WAN, lado a lado (etapa 5, bônus) |
| Negócio — pedidos e faturamento | `cp-negocio` | pedidos por minuto, faturamento R$/min, faturamento acumulado e no período, ticket médio |

Endereços: http://localhost:3000/d/cp-use, `/d/cp-red` e `/d/cp-negocio`.

### Alertmanager e e-mail

- O Alertmanager não expande variáveis de ambiente no arquivo. `images/alertmanager/entrypoint.sh` gera
  `alertmanager.yml` na inicialização, a partir de `alertmanager/alertmanager.yml.tmpl`, com as **mesmas variáveis do Zabbix**:
  `ZBX_SMTP_SERVER`, `ZBX_SMTP_PORT`, `ZBX_SMTP_SECURITY`, `ZBX_SMTP_USER`, `ZBX_SMTP_PASSWORD`, `ZBX_SMTP_FROM` e
  `ALERTA_EMAIL_PARA`. A senha vai para um arquivo (`smtp_auth_password_file`), não para o YAML.
- `STARTTLS` → `require_tls: true`. `NONE` → `require_tls: false`. `SSL` (SMTPS, porta 465) não existe no Alertmanager,
  que só faz STARTTLS: o e-mail fica desligado com aviso no log. Use a porta 587.
- Sem `ZBX_SMTP_SERVER` ou `ALERTA_EMAIL_PARA`, o receptor é nulo (`alertmanager/alertmanager.sem-email.yml`) e há aviso no log.
  Assim `make up` funciona sem `.env`.
- Agrupamento: `group_by: [alertname, severity]`, `group_wait: 30s`, `group_interval: 2m`, `repeat_interval: 2h`,
  `send_resolved: true`. Assunto `[FIRING]` ou `[RESOLVED]`, severidade e alerta. Corpo com resumo, descrição, instância e
  horário (UTC).
- Um alerta que resolve antes do `group_wait` (30 s) não gera e-mail: o Alertmanager só notifica grupos que já passaram
  por essa janela. Falhas curtas aparecem no painel e no Prometheus, mas não no e-mail.
- O e-mail sai pela rota padrão da gerência (eth0). Notificação não é coleta, e nenhum dado de monitoramento passa pela gerência.
- Teste sem SMTP real: `.env` temporário com `ZBX_SMTP_SECURITY=NONE` apontando para um Mailpit (`axllent/mailpit:v1.27.10`)
  na rede `clab-mgmt`, `make up ENV_FILE=...`. O arquivo e o contêiner do Mailpit são descartados no fim.

### Verificação e consumo de memória

Último `make down && make up` (com o `.env` real), sem passo manual:

- Alvos do Prometheus: 21 de 21 `up`, todos com endereço 172.20.x ou 10.0.0.x.
- Sondas da filial: `probe_success` = 1 nas 8 séries (HTTP, DNS e ICMP).
- Falhas injetadas (tempo até disparar e até resolver, medidos pela API `/api/v1/alerts`):

| Falha | Alerta disparado | Disparo | Resolução |
|---|---|---|---|
| F1: `ip link set eth1 down` no r-filial | SondaFilialInacessivel | 45 s | 15 a 20 s |
| F2: `ip route del 172.20.20.0/24` no r-matriz | SondaFilialInacessivel (sonda some: `probe_success` sem séries) | 45 s | 15 s |
| F3: netem 300 ms e 5% de perda na WAN | LatenciaWanAlta | 75 s | 15 s |
| F4: `docker stop db` | PostgresForaDoAr, LojaIndisponivelFilial, LojaLenta, TaxaErrosAlta | 75 s | 60 s |
| F5: `latencia_ms=800` | LojaLenta | 55 s | 60 s |
| F6: `taxa_erro=0.2` | TaxaErrosAlta | 70 s | 60 s |
| F7: `docker stop dns` | DnsFalhando, LojaIndisponivelFilial | 50 s | 20 s |

Os números vêm de `validacao/etapa4/desenvolvimento/falhas*.txt`. F2 rodou com silêncio temporário no Alertmanager, para não
enviar e-mail. A primeira rodada de F1, F3 e F7 não gerou e-mail: as falhas foram restauradas antes do `group_wait`
(ver a nota sobre alertas curtos acima). A reexecução manteve as falhas por 100 s.

- E-mail (SMTP falso, Mailpit): `[FIRING]` e `[RESOLVED]` chegaram, e o alerta de sonda chegou agrupado com 8 eventos
  (`validacao/etapa4/desenvolvimento/mailpit-alertmanager.txt`).
- E-mail (SMTP real, teste de um alerta): `docker pause` do sidecar `node-web` disparou `ExportadorIndisponivel` em 90 s;
  `docker unpause` resolveu. O Alertmanager registrou 2 e-mails enviados e 0 falhas (`teste-real-email.txt`).
- `promtool check config` e `check rules` (13 alertas e 12 regras de gravação), `blackbox_exporter --config.check` e
  `amtool check-config` passaram. `make test-rede` passou 7 de 7.
- Grafana (API): 3 dashboards na pasta "Café Planalto", datasource `prometheus`, e todas as consultas dos painéis
  retornam dados.

Memória do host (`free -m`, 11,8 GB): antes da etapa 4 (lab da etapa 3 no ar), `used` 3559 MB e `available` 8294 MB.
Depois da etapa 4 (lab completo no ar), `used` 4686 MB e `available` 7167 MB: cerca de 1,1 GB a mais em uso.

## Etapa 5: logs, SLOs, traces e plugin Zabbix

Tudo sobe com `make up`: topologia (`loki`, `alloy`, `tempo`), configuração (`loki/`, `alloy/`, `tempo/`), regras
(`prometheus/rules/slo.yml`), provisionamento do Grafana (`grafana/provisioning/`) e os JSON dos dashboards.

### Endereços e imagens

| Serviço | IP (gerência) | Porta | Imagem | Função |
|---|---|---|---|---|
| Loki | 172.20.99.23 | 3100 | `images/loki` (binário da `grafana/loki:3.7.9`, base Alpine 3.23.7) | logs, retenção 7 dias |
| Alloy | 172.20.99.25 | 12345 | `images/alloy` (binário da `grafana/alloy:v1.21.3`, base Debian trixie 20261020) | coleta dos logs de api, web e db pelo socket do Docker |
| Tempo | 172.20.99.24 | 4317/4318 (OTLP), 3200 (API) | `images/tempo` (binário da `grafana/tempo:2.10.10`, base Alpine 3.23.7) | traces, retenção 7 dias |

Versões escolhidas com pelo menos 2 semanas de publicação em 19/11/2026: Loki 3.7.9 (20/10), Tempo 2.10.10 (21/10),
Alloy v1.21.3 (28/10), plugin Zabbix 6.10.2 (02/11; a 6.11.0 saiu em 17/11 e ficou de fora).
As imagens oficiais de Loki e Tempo não têm shell, então o binário estático é copiado para uma base Alpine. A Alloy
usa base Debian: o `apt` do Ubuntu não respondeu neste host, e o binário da Alloy só precisa de glibc.

### Logs (Loki e Alloy)

- O Alloy monta `/var/run/docker.sock` somente leitura e filtra os contêineres `clab-cafeplanalto-(api|web|db)`
  (`discovery.docker` + `loki.source.docker`). Roda como uid 473, com o grupo do socket (`setpriv`).
- Labels: `servico`, `container`, `stream` e `nivel` (`info`, `warning`, `error`, `fatal`). Loki também cria
  `service_name` e `detected_level` sozinho. Sem `status`, `rota`, `duracao_ms` nem `trace_id` como label.
- `trace_id` vai como **structured metadata** (verificado: não aparece em `/loki/api/v1/labels`). Linhas
  do PostgreSQL (texto, sem JSON) ganham só `nivel`, extraído da linha.
- Contagem nos últimos 5 min (medida com `make up` recém-feito): api 2981, web 3082, db 2
  (`validacao/etapa5/desenvolvimento/loki-contagem-e-5xx.txt`).
- Consulta de erro durante o caos: `{servico=~"api|web"} | json | status >= 500` (mesma requisição aparece na API
  e no nginx com o mesmo `trace_id`).

### Correlação: métrica → log → trace (um clique)

1. **Métrica → log:** no dashboard RED (`cp-red`), os painéis "Erros 5xx", "Taxa de 5xx por rota", "Respostas
   5xx por segundo" têm o data link **"Ver logs 5xx no Loki (mesmo intervalo)"**. Os painéis de latência
   ("Latência total", "Latência p95", "Latência p50/p95/p99 do total") têm **"Ver logs lentos (> 300 ms)"**. Os links
   abrem o Explore do Loki no mesmo intervalo de tempo. Exemplo resolvido e consulta decodificada em
   `validacao/etapa5/desenvolvimento/data-link-resolvida.txt`; captura do Explore aberto a partir do link em
   `validacao/etapa5/desenvolvimento/explore-data-link.png`.
2. **Painel de logs:** no fim do `cp-red`, "Logs da loja: erros e falhas (api, web e db)" usa
   `{servico=~"api|web|db"} |~ "(?i)error|fatal"`.
3. **Log → trace:** cada linha JSON com `trace_id` tem o link "Abrir trace no Tempo" (derived field do datasource Loki).
4. **Trace → logs:** no Tempo, "Logs for this span" abre o Loki filtrando pelo `trace_id` (`tracesToLogsV2`).

Ponto ainda não verificado: o link 3 e o botão 4 estão configurados e o datasource do Tempo responde, mas não
capturei a tela do link dentro da linha de log nem do botão "Logs for this span" (ver Limitações).

### Traces (Tempo)

- Trace de ponta a ponta medido na API do Tempo (`/api/search`, `/api/traces/<id>`): 1 span `SERVER` de
  `web` (`/api/`), 1 span `SERVER` de `api` (`GET /produtos`), spans `CLIENT` de `api` com `db.system=postgresql`
  (`loja`, `SELECT ... FROM produtos`). Ou seja, web → api → banco, com o contexto W3C propagado pelo nginx.
- O banco aparece como spans de cliente do psycopg dentro do serviço `api`, não como serviço próprio (o PostgreSQL
  não exporta OTel). Ver a captura `docs/img/grafana-trace.png`.

### SLOs e error budget

Dois SLOs sobre a API (recording rules `slo:*` em `prometheus/rules/slo.yml`, janelas 5m, 30m, 1h, 2h, 6h, 1d, 3d, 30d):

| SLO | Objetivo | Orçamento | Medição |
|---|---|---|---|
| Disponibilidade | 99,5% das requisições sem 5xx em 30 dias | 0,5% (3 h 36 min de falha total por mês) | `1 - ruins_ratio` com 5xx |
| Latência | 95% das requisições abaixo de 300 ms em 30 dias | 5% | `1 - ruins_ratio` com `le="0.3"` |

**Por que 99,5%:** 99,9% deixaria 43 min por mês, pouco para uma loja cuja base é um único banco e um enlace WAN sem
redundância. 99% (7 h 12 min) é frouxo para uma loja em que cada erro é um pedido perdido. 99,5% fica no meio e cabe
no tamanho do lab. **Por que 300 ms e 95%:** é o mesmo limiar de referência dos painéis RED e do alerta `LojaLenta`, então
o SLO e o alerta medem a mesma coisa. O SLO conta requisições (fração abaixo de 300 ms), não o p95 em si: o p95 não
dá um orçamento que se consome.

Janela de 30 dias: a retenção do Prometheus passou de 7 para 30 dias (`images/prometheus/Dockerfile`). O lab tem
poucas horas de dados, então os valores de 30 dias são parciais (ver Limitações). Dashboard `cp-slo`
(`http://localhost:3000/d/cp-slo`): SLI atual, objetivo, orçamento restante, consumo ao longo do tempo, burn rate por
janela e tabela dos alertas SLO ativos. Captura: `docs/img/grafana-slo.png`.

Valores no momento da medição (`validacao/etapa5/desenvolvimento/slo-recording-rules.txt`): SLI de disponibilidade em
30 dias 93,6%, de latência 99,4%, orçamento restante de disponibilidade negativo (−1176%) por causa dos 5xx do teste
e dos reinícios do `make up` dentro da janela curta de dados.

### Alertas de burn rate (multiwindow multi-burn-rate)

Tabela do Google SRE Workbook (capítulo 5), aplicada aos dois SLOs (grupo `loja-slo-alertas`):

| Alerta | Janelas (longa/curta) | Limiar | `for:` | severity |
|---|---|---|---|---|
| `SLO*QueimaRapida` | 1h / 5m | 14,4x | 2m | critical (página) |
| `SLO*QueimaModerada` | 6h / 30m | 6x | 5m | critical (página) |
| `SLO*Ticket3x` | 1d / 2h | 3x | 15m | warning (ticket) |
| `SLO*Ticket1x` | 3d / 6h | 1x | 1h | warning (ticket) |

Roteados pelo Alertmanager existente (mesmo receptor e agrupamento `alertname`+`severity`). Os de ticket
(`tipo="ticket"`) têm `repeat_interval` de 24 h: como as janelas vão de 2 h a 3 dias, eles continuam ativos por
horas depois que a causa some, e um lembrete por dia basta.

**Teste com erro de 20%** (`POST /admin/caos?taxa_erro=0.2` mantido por 15 min, depois desligado). Duas medições:

| Evento | Desenvolvimento (`validacao/etapa5/desenvolvimento/burn-rate-medicao.txt`) | Validação independente (`validacao/etapa5/evidencias/`) |
|---|---|---|
| `TaxaErrosAlta` (alerta comum, 5% por 1 min) em firing | — | 60 s |
| `SLODisponibilidadeQueimaModerada` (6x) em firing | 420 s | 541 s |
| `SLODisponibilidadeQueimaRapida` (14,4x) em firing | 480 s (janela de 1 h já tinha 5xx de reinícios) | não disparou em 15 min |
| Resolução depois de desligar o caos | QueimaRapida em 240 s | `TaxaErrosAlta` em 60 s; QueimaModerada continua por cerca de 25 min (janela de 30 min) |

Por que a página de 14,4x demora: com SLO de 99,5% o orçamento é 0,5%, e 20% de erro queima a 40x. A regra
exige média acima de 14,4 × 0,5% = 7,2% de erro na janela de 1 h, o que com 20% de erro leva
(0,072 / 0,2) × 60 = 21,6 min, mais o `for:` de 2 min. É o comportamento esperado do método: o burn rate avisa
quando o orçamento está em risco, e o alerta comum `TaxaErrosAlta` cobre a detecção rápida (1 min). Os alertas
de ticket (1d/2h e 3d/6h) ficam ativos por horas depois de um ensaio de falha, porque o laboratório tem pouco
histórico e um erro curto ainda pesa nas janelas longas.

Durante o teste, o e-mail ficou suspenso: silêncio do Alertmanager para todos os alertas (criado com a API e
removido ao fim) e a ação de notificação "Notificar problemas Café Planalto" do Zabbix desativada e depois
reativada. O receptor carregado é o de e-mail real (`.env`), e o contador `alertmanager_notifications_total{integration="email"}`
ficou em 0 durante o teste. Nenhum e-mail foi enviado por nenhuma das duas fontes.

### Plugin Zabbix no Grafana (bônus)

- `alexanderzobnin-zabbix-app` 6.10.2, instalado na imagem `images/grafana` com `grafana cli` (versão fixa, sem
  download no início do contêiner). App habilitado por `grafana/provisioning/plugins/zabbix.yml`.
- Datasource `zabbix` (uid fixo) em `http://172.20.99.11:8080/api_jsonrpc.php`, usuário `Admin`. Usuário de laboratório
  da UI do Zabbix, com a senha `zabbix` em `secureJsonData`. Não criei usuário só de leitura (ficou fora do escopo).
  Health check: "Zabbix API version 8.0.0".
- Dashboard `cp-combinado` (`http://localhost:3000/d/cp-combinado`): painel "Zabbix Problems", latência p95 da loja,
  latência ICMP da WAN (item `ICMP: tempo de resposta` do host `r-filial`, interface 10.0.0.2) e taxa de 5xx.
  Ver Limitações sobre os dois painéis Zabbix.

### Como verificar (roteiro)

```sh
docker exec clab-cafeplanalto-cliente-carga curl -s -G http://172.20.99.23:3100/loki/api/v1/labels
docker exec clab-cafeplanalto-cliente-carga curl -s -G http://172.20.99.24:3200/api/search --data-urlencode 'q={}'
curl -s http://localhost:9091/api/v1/query --data-urlencode 'query=slo:disponibilidade:sli_30d'
docker exec clab-cafeplanalto-cliente-carga curl -s -X POST 'http://172.20.10.21:8000/admin/caos?taxa_erro=0.2'   # teste; desligue com taxa_erro=0
```

### Limitações e pendências (etapa 5)

- **Janela de 30 dias parcial:** o lab tem horas de dados. Os orçamentos mostram valores fora da escala (negativos)
  até a janela encher. A retenção de 30 dias do Prometheus precisa desse tempo.
- **Trace↔log:** a ida e volta foi provada pelas APIs na validação (trace_id de linhas do Loki encontrados no
  Tempo, e o trace devolvendo as linhas do Loki com o mesmo id). O link "Abrir trace no Tempo" usa a regex
  `"trace_id":\s*"(...)"`, que casa com os dois formatos de JSON (API com espaço após `:`, nginx sem).
- **`images/host` sem uso:** o contêiner `loki` antes usava essa imagem placeholder. Ela continua sendo construída
  por `make build` porque o Makefile constrói tudo em `images/*`.
- **Retenção e dados:** Loki, Tempo e Prometheus não têm volume. Um `make down` apaga os logs, os traces e o histórico
  dos SLOs (como nas etapas anteriores).
- **Memória:** `free -m` antes do `make up` da etapa 5: used 4980 MB; depois: 5236 MB (+256 MB, com Loki, Tempo, Alloy
  e o plugin Zabbix). Arquivos em `validacao/etapa5/desenvolvimento/memoria-*.txt`.

## Zabbix

Zabbix 8.0.0 LTS (imagens `alpine-8.0.0`). A configuração inteira está no repositório:
`make up` sobe o lab e, ao final, roda `make zabbix-provision`, que aplica `zabbix/config/` pela API.
Não há passo manual na interface.

| Item | Valor |
|---|---|
| Interface web | **http://localhost:8081** (ou `http://172.30.0.200:8080` pela gerência) |
| Login | `Admin` / `zabbix` (padrão do Zabbix, só para o laboratório) |
| zabbix-server | 172.20.99.10 (gerência) |
| zabbix-web | 172.20.99.11 (gerência); API pela gerência em 172.30.0.200 |
| zabbix-db | 172.20.99.12 (gerência), PostgreSQL 16; aceita só 172.20.99.0/24 |
| zabbix-proxy | 172.20.20.40 (filial), modo ativo, nome `proxy-filial` |

### Provisionamento (importação e reexecução)

- `configuration.import` é enviado **uma vez**, com timeout de 900 s, e nunca é reenviado. Antes, o
  provisionador reenviava após o timeout do cliente enquanto o servidor ainda processava a primeira
  chamada; como `hosts.host` não tem índice único, isso criava hosts duplicados. Se a resposta se perder,
  o provisionador verifica por consulta que os objetos do arquivo existem uma única vez e que as
  contagens estabilizaram.
- Antes de cada importação, aborta se houver hosts com o mesmo nome técnico. Não escolhe qual cópia
  manter; a correção é `make down && make up`.
- Frontend: `ZBX_MAXEXECUTIONTIME=900` (topologia, zabbix-web) define `max_execution_time` do PHP-FPM
  e o `fastcgi_read_timeout` do nginx (901 s, verificado no contêiner). `ZBX_MEMORYLIMIT=512M` dá
  memória ao import.
- Triggers de host (`extras.json`): severidade e expressão são sincronizadas com o JSON. Mudar a expressão
  atualiza a trigger existente (mesmo id, dependências preservadas). Expressões com macro `{$...}` não são
  comparadas (o `expandExpression` resolve a macro), então essas só são gravadas na criação.
- Itens criados por descoberta LLD (`cp.if.*`) são aguardados por até 10 min antes das triggers que os
  usam. Falha em qualquer passo faz o `make` sair com código diferente de zero, com a etapa e o passo
  no texto (`[3b] ...`).

### Coleta

A coleta usa só a rede de dados (172.20.x e 10.0.0.x). Nenhum item passa pela gerência 172.30.x.

| Host | Interface | Método | Templates |
|---|---|---|---|
| dns (172.20.10.10) | agente | agente no contêiner `ns-dns` (dono do netns) | Linux by Zabbix agent |
| web (172.20.10.20) | agente | sidecar `zbx-agent-web` (mesmo netns do web) | Linux by Zabbix agent, Nginx by Zabbix agent |
| api (172.20.10.21) | agente | sidecar `zbx-agent-api` | Linux by Zabbix agent, CP Loja (`net.dns`), item `net.tcp.service[http,,8000]` |
| db (172.20.10.22) | agente | agente no contêiner `ns-db` (dono do netns) | Linux by Zabbix agent, CP PostgreSQL by Zabbix agent 2 |
| r-matriz (172.20.99.1) | SNMPv3 authPriv | SNMP direto | CP Interfaces SNMP, CP ICMP Ping |
| r-filial (10.0.0.2) | SNMPv3 authPriv | SNMP pela WAN | CP Interfaces SNMP, CP ICMP Ping |
| cliente-carga (172.20.20.20), sonda (172.20.20.30) | ICMP | simple check | CP ICMP Ping |
| filial-local | proxy `proxy-filial` | ICMP e HTTP da loja, coletados pelo proxy | (itens próprios) |
| zabbix-server | interno | `zabbix[proxy,proxy-filial,lastaccess]` | (host próprio, sem template) |

Intervalos: ICMP 10 s, ifOperStatus 10 s, tráfego e erros 15 s, cenário web 30 s, `net.dns` e a porta
da API 15 s, `pgsql.ping` 10 s.

### Cenário web (Z5)

Host `web`, cenário **Loja**, executado pelo server (matriz), a cada 30 s, timeout 5 s, 1 tentativa:

| Passo | Requisição | Verificação |
|---|---|---|
| 1 Catalogo | `GET http://loja.cafeplanalto.lab/api/produtos` | HTTP 200 e texto `Arabica` |
| 2 Pedido | `POST http://loja.cafeplanalto.lab/api/pedidos`, corpo `{"produto_id": 1, "quantidade": 1}`, `Content-Type: application/json` | HTTP 201 e texto `valor_reais` |

Os itens `web.test.*` (falha, código e tempo por passo) são criados pelo próprio Zabbix.

### Triggers, severidades e dependências (Z6)

| Trigger | Host | Severidade |
|---|---|---|
| Enlace WAN fora (`cp.if.oper[eth1]` do r-matriz, SNMP vista da matriz) | r-matriz | Alta |
| Filial inacessível com enlace WAN ativo (provável problema de roteamento) | r-matriz | Alta |
| CP ICMP: host inacessível por ICMP (template; vale para r-*, cliente-carga e sonda) | host de rede | Alta |
| Host indisponível: agente Zabbix sem resposta (`zabbix[host,agent,available]=0`) | dns, web, api, db | Alta |
| SNMP do roteador da filial sem resposta (`nodata` 120 s) | r-filial | Média |
| Latência alta no enlace WAN (`avg` 1 min > 0,2 s, icmppingsec do r-filial) | r-filial | Média |
| Perda de pacotes no enlace WAN (máx. 2 min > 0 ou média > 2 %, com r-filial alcançável) | r-filial | Atenção |
| Proxy da filial sem comunicação (`fuzzytime` 60 s) | zabbix-server | Alta |
| CP filial: loja inacessível a partir da filial (template de item) | filial-local | Alta |
| Loja fora: cenário web falhou (`web.test.fail` ou código do passo 1 ≠ 200) | web | Desastre |
| Loja lenta: tempo de resposta acima de 0,5 s (2 coletas seguidas, passo Catalogo ou Pedido) | web | Média |
| Nginx: serviço parado (`net.tcp.service` do template Nginx) | web | Média |
| API fora do ar: porta 8000 sem resposta | api | Alta |
| CP DNS: loja.cafeplanalto.lab não resolve (template CP Loja) | api | Alta |
| PostgreSQL: Service is down (template oficial clonado) | db | Alta |
| Linux: High CPU utilization (template oficial) | todos os agentes | Atenção |

**Dependências** (suprimem o problema filho quando a raiz está ativa): a raiz da filial é "Enlace WAN fora".
Ficam sob ela o ICMP do r-filial, o SNMP do r-filial, a latência e a perda do r-filial, a loja vista da filial,
o proxy e, em cascata, o ICMP, a perda e a latência de cliente-carga e sonda (que também dependem da trigger de roteamento). O agente
indisponível do dns/web/api/db suprime o item "Linux: Zabbix agent is not available" do template oficial.
O link down da eth1 WAN não gera trigger LLD: o template `CP Interfaces SNMP` tem a macro
`{$CP.IF.ALERTA_LINK}` (padrão 1) no protótipo "Interface {#IFNAME}: link down", e os dois roteadores
definem `{$CP.IF.ALERTA_LINK:"eth1"}` = 0. A WAN fica coberta só por "Enlace WAN fora" (r-matriz), sem
trigger duplicada. Nada é desabilitado por API.

Verificado na prática (falhas injetadas e medidas com `problem.get`):

| Falha | Problemas ativos |
|---|---|
| `ip link set eth1 down` no r-filial | só **Enlace WAN fora** (Alta) |
| `ip route del 172.20.20.0/24` no r-matriz | só **Filial inacessível com enlace WAN ativo** (Alta); cliente-carga, sonda e proxy suprimidos |
| `docker stop db` | **PostgreSQL: Service is down** (Alta) e **Loja fora** (Desastre); Loja lenta (Média) pelo passo com erro |
| `POST /admin/caos?latencia_ms=800` | **Loja lenta** (Média) em cerca de 40 s |
| `docker stop dns` | **CP DNS** (Alta) na api e **Loja fora** (Desastre) |
| `ip link set eth1 down` no r-filial (repetida após os ajustes) | só **Enlace WAN fora** (ativa em 10,9 s); nenhum evento de dependente em 90 s nem nos 150 s após `ip link set eth1 up` (resolvida em 9,5 s) |
| `tc qdisc add dev eth1 root netem delay 300ms loss 5%` no r-filial | **Latência alta no enlace WAN** (Média) e **Perda de pacotes no enlace WAN** (Atenção), ambas em 44 s; ao remover o netem, a latência resolve em 28 s e a perda em 128 s (janela de 2 min) |

Ao voltar, todos os problemas resolvem. Após reiniciar o PostgreSQL, o template mostra
"PostgreSQL: Service has been restarted" (Média, informativo) por 10 minutos: comportamento padrão do template.

Limite do Zabbix a observar: uma trigger dependente só gera problema enquanto o pai não está em PROBLEM. Se
dois problemas nascem no mesmo ciclo de avaliação, o filho não é suprimido depois. Por isso a trigger de roteamento
usa `#2` (uma coleta antes do ICMP dos filhos, que usa `#3`).

A perda do r-filial seguiu a mesma regra e apareceu como problema visível na primeira falha: com
`max(icmppingloss,2m)>0`, ela dispara na mesma coleta em que a WAN cai. A expressão ganhou o gate
`min(/r-filial/icmpping,2m)=1`: fica falsa enquanto o r-filial está inalcançável e nos 2 minutos após a volta,
quando a janela ainda contém as amostras da queda. Assim não nasce durante a queda nem depois dela.

**Eventos tardios após restaurar a WAN.** Na primeira execução da falha 1, depois de `ip link set eth1 up`,
chegaram dois eventos de dependentes: "SNMP do roteador da filial sem resposta" e "CP filial: loja inacessível a partir
da filial". A causa: enquanto o pai está em PROBLEM, o Zabbix suprime o filho, mas o filho continua avaliando. Ao
voltar a WAN, os dados da queda chegam atrasados (o proxy da filial guarda o histórico que não conseguiu enviar e o
envia depois da reconexão) e são avaliados quando o pai já resolveu, então o evento é criado depois dele. Essa é a
explicação mais provável, pelo comportamento do buffer do proxy; não foi isolada com medição de cada item.
Ajustes aplicados: a trigger do SNMP usa `nodata` de 120 s (antes 60 s), e a janela maior evita que ela dispare
durante a queda de 90 s. A trigger "loja inacessível" da filial-local (`max(...,#3)=0`) não foi alterada: uma janela
maior não separa os dados da queda dos dados novos, que chegam juntos. Na execução seguinte aos ajustes (falha 1
repetida), nenhum evento tardio apareceu nos 150 s após a restauração; como o envio do proxy depende do momento da
reconexão, isso não é garantia.

### Mapa (Z7)

Mapa **Café Planalto - Topologia** (`zabbix/config/3b/mapa-topologia.yaml`): r-matriz, r-filial, nuvem WAN,
os três switches (imagens), os hosts de cada LAN e zabbix-server, zabbix-web e zabbix-db. Hosts mostram nome e IP
e ficam vermelhos com problema. Os links WAN ficam vermelhos (negrito) quando "Enlace WAN fora" está ativo, e o link
filial↔sw-filial fica laranja com "Filial inacessível com enlace WAN ativo" (linktriggers).
Os rótulos dos links mostram o tráfego (`In`/`Out`) das interfaces `eth1`, `eth2` e `eth3` (chaves LLD `cp.if.in[ifName]`).

Capturas (Monitoring > Maps, Playwright): `docs/img/mapa-normal.png` e `docs/img/mapa-falha-wan.png`
(com `ip link set eth1 down` no r-filial).

Causa do linktrigger que não era gravado: o import de mapa só lê `linktriggers` de um link com
`indicator_type: TRIGGER`. Com a linha ausente, o validador ignora o bloco sem erro e o link fica sem trigger. A API
(`map.update`) recusa `linktriggers` em link estático ("should be empty"). Por isso o YAML declara
`indicator_type: TRIGGER` nos três links, e o trigger é localizado pelo par descrição + expressão + expressão de
recuperação, na forma exportada (`last(/r-matriz/cp.if.oper[eth1])<>1`). Verificado: `map.get` com
`selectLinkTriggers` retorna o trigger nos três links, e o `configuration.export` reexporta o mesmo bloco.

### Dashboard (Z8)

Dashboard global **Café Planalto - Infraestrutura** (`zabbix/config/3b/dashboard.json`), criado ou atualizado pela API:
problemas ativos, problemas por severidade, mapa de topologia, disponibilidade dos hosts, latência e perda do enlace
WAN (r-filial), tráfego da eth1 do r-matriz, tempo de resposta do cenário web e CPU dos hosts.

### Notificação por e-mail (Z8)

Configuração em `zabbix/config/3b/notificacao.json` (mensagens em português, macros do Zabbix). O provisionador cria
a mídia **Email Café Planalto** (SMTP com autenticação opcional), associa ao usuário `Admin` com destinatário
`ALERTA_EMAIL_PARA` e cria a ação **Notificar problemas Café Planalto**:

- eventos de trigger com severidade ≥ Média; problemas suprimidos por dependência não são notificados;
- mensagem de problema (assunto com severidade, host e problema; corpo com horário, host, IP, valor e link para o evento);
- escalonamento: segundo envio a partir de 5 minutos, com `[ESCALONAMENTO]`;
- mensagem de recuperação (`[RESOLVIDO]`) a quem recebeu o problema.

**Novas tentativas de envio** (`maxattempts` 11 e `attempt_interval` 30 s, em `notificacao.json`, limites da API 8.0:
1 a 100 e 0 a 1 h). Uma tentativa e uma nova a cada 30 s: 11 tentativas cobrem cerca de 5 minutos.

Queda do DNS interno (falha 7, `docker stop dns`): o zabbix-server resolve `smtp.gmail.com` pelo DNS interno
(172.20.10.10). Com o DNS parado, o envio falha com "Could not resolve host". Com o padrão do Zabbix (3 tentativas,
10 s entre elas) a janela era de segundos: no T17, 2 alertas ficaram com status de falha, sem reenvio. Com 11
tentativas a cada 30 s, o e-mail sai na primeira tentativa que resolver: se o DNS voltar em até cerca de 5 minutos,
o alerta é enviado; depois disso a tentativa é marcada como falha. Não se adicionam servidores DNS externos ao
`resolv.conf` do zabbix-server: o musl (Alpine) consulta todos os servidores listados em paralelo, e um resolvedor
externo poderia responder NXDOMAIN para nomes internos como `loja.cafeplanalto.lab` e quebrar a coleta.
Este ajuste foi aplicado e lido pela API (`mediatype.get`: `maxattempts` 11, `attempt_interval` 30s); a queda do DNS
não foi repetida depois dele.

**Configuração pelo `.env`** (copie `.env.example`; o `.env` não vai para o Git, e `.env.*` também é ignorado):

| Variável | Uso |
|---|---|
| `ZBX_SMTP_SERVER`, `ZBX_SMTP_PORT` | servidor e porta SMTP |
| `ZBX_SMTP_SECURITY` | `STARTTLS`, `SSL` ou `NONE` |
| `ZBX_SMTP_USER`, `ZBX_SMTP_PASSWORD` | autenticação (vazios = sem autenticação) |
| `ZBX_SMTP_FROM` | remetente (vazio = usuário SMTP) |
| `ALERTA_EMAIL_PARA` | destinatário dos alertas |
| `ZBX_URL_PUBLICA` | endereço da interface do Zabbix citado nos links dos e-mails |

Se `ZBX_SMTP_SERVER` ou `ALERTA_EMAIL_PARA` estiver vazio, o provisionador avisa e pula só a parte de e-mail.
Para testar outro arquivo: `make zabbix-provision ENV_FILE=.env.teste`.

O zabbix-server envia e-mail pela rota padrão (eth0, gerência fora de banda). Isso é aceitável porque
notificação não é coleta: nenhum dado de monitoramento passa pela gerência.

Teste feito com um Mailpit descartável (`axllent/mailpit:v1.27.10`, rede `clab-mgmt`, porta 1025, sem TLS): o
problema e a recuperação chegaram com assunto e corpo corretos e `alert.get` com status 1 (enviado). Depois, com o
SMTP real, uma falha curta gerou um problema e uma recuperação, e os dois alertas constam como enviados
(status 1, sem erro).

### Provisionamento e exportação

- `make zabbix-provision`: roda `zabbix/provisionar.py` num contêiner `python:3.12-alpine` na rede `clab-mgmt`.
  Espera a API ficar pronta (até 5 min) e aplica `zabbix/config/<etapa>/` em ordem: proxies, YAML (grupos, templates,
  hosts), vínculos, cenário web e triggers de host, dependências, mapa (depois das triggers), notificação e dashboard.
  Rodar de novo não duplica nada.
- `make zabbix-export`: exporta os templates `CP`, os hosts do laboratório, os grupos e o mapa para
  `zabbix/export/cafeplanalto.yaml`.

Por que a API para algumas partes: o YAML desta versão não aceita trigger de host fora de item, não define dependência
de trigger herdada de template e não cria mídias, ações nem dashboards. Essas partes estão em JSON
(`extras.json`, `dependencias.json`, `notificacao.json`, `dashboard.json`), aplicadas pela API de forma idempotente.

### Verificar a coleta

Pela interface, em *Monitoring > Latest data*, ou pela API (`host.get` com `selectInterfaces`).
O SNMP aparece em r-matriz e r-filial. O `filial-local` mostra dados vindos do proxy.
