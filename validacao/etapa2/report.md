# Validação independente — etapa2

Validacao independente da Etapa 2 (loja em tres camadas e carga continua), 2026-11-18, 22:08 a 22:25 (-03:00). Laboratorio Containerlab cafeplanalto sobre a Etapa 1. Sem correcoes no repositorio e sem commit. Resultado: 12 PASSOU, 2 PARCIAL (T07, T13), 0 FALHOU. Estado final: 17 nos running, k6 em execucao (PID 499001), caos desligado (latencia_ms=0, taxa_erro=0).

Resultado: **12 PASSOU · 2 PARCIAL · 0 FALHOU** (14 testes).

Dados estruturados em `report.json`; saídas brutas em `evidencias/`.

| ID | Requisito | Descrição | Resultado | Evidência |
|---|---|---|---|---|
| T00 | I3 | Reprodutibilidade: make down, make up cronometrado, 17 nos running, loja saudavel | ✅ PASSOU | [evidencias/T00.txt](evidencias/T00.txt) |
| T01 | A1 | Filial acessa loja.cafeplanalto.lab: pagina, catalogo, pedido 201, produto inexistente 404, pedido gravado no banco | ✅ PASSOU | [evidencias/T01.txt](evidencias/T01.txt) |
| T02 | A1 | Caminho da filial atravessa a WAN: traceroute e captura no r-filial eth1 | ✅ PASSOU | [evidencias/T02.txt](evidencias/T02.txt) |
| T03 | A2 | Metricas exigidas: nomes, TYPE, labels exatos, sem alta cardinalidade; contadores crescem | ✅ PASSOU | [evidencias/T03.txt](evidencias/T03.txt) |
| T04 | A2 | /health 200 com banco; docker stop db: 503 rapido, /produtos falha rapido, logs JSON de erro, db_pool; start: reconexao sem reinicio da api | ✅ PASSOU | [evidencias/T04.txt](evidencias/T04.txt) |
| T05 | A2 | Caos de latencia 800 ms em /produtos (direto e via loja); histograma muda; desligar restaura | ✅ PASSOU | [evidencias/T05.txt](evidencias/T05.txt) |
| T06 | A2 | Caos de erro taxa_erro=0,2: fracao de 500 entre 0,12 e 0,28; contador status=500; logs; desligar | ✅ PASSOU | [evidencias/T06.txt](evidencias/T06.txt) |
| T07 | A2 | Logs JSON da API e do web: JSON valido, campos timestamp/nivel/rota/status/duracao_ms/trace_id, trace_id nao vazio | ⚠️ PARCIAL | [evidencias/T07.txt](evidencias/T07.txt) |
| T08 | A2 | nginx stub_status: acessivel de 172.20.0.0/16 e negado (403) de fora | ✅ PASSOU | [evidencias/T08.txt](evidencias/T08.txt) |
| T09 | A3 | Carga continua 5 a 20 req/s medida pela API, mix produtos e pedidos, origem 172.20.20.20 pela WAN | ✅ PASSOU | [evidencias/T09.txt](evidencias/T09.txt) |
| T10 | A3 | Resiliencia: docker stop dns por 20 s; k6 vivo (mesmo PID); docker start; taxa volta em ate 30 s | ✅ PASSOU | [evidencias/T10.txt](evidencias/T10.txt) |
| T11 | I1 | Regressao etapa 1: make test-rede 7/7; sem 172.30 em /etc/hosts de api, web, db e cliente-carga | ✅ PASSOU | [evidencias/T11.txt](evidencias/T11.txt) |
| T12 | A1 | Screenshot da loja renderizada (vitrine com produtos), capturada pela gerencia | ✅ PASSOU | [evidencias/T12.txt](evidencias/T12.txt) |
| T13 | I3 | Versionamento: arquivos no repositorio, COPY existentes, sem passo manual | ⚠️ PARCIAL | [evidencias/T13.txt](evidencias/T13.txt) |

## Detalhes

### T00 — Reprodutibilidade: make down, make up cronometrado, 17 nos running, loja saudavel (PASSOU)

- **Requisito:** I3
- **Esperado:** make up sem erro e sem passos manuais; 17 nos running; /health 200 em ate 90 s
- **Obtido:** make down exit 0. make up exit 0 em 14 s (cache do BuildKit; nao foi build --no-cache). 17 nos clab-cafeplanalto-* running. /api/health 200 em 1 s (2 tentativas do poll). Nenhum passo manual.
- **Quando:** 2026-11-18T22:08:49-03:00

Entrada:

```bash
make down; make up (cronometrado); docker ps --filter name=clab-cafeplanalto-; docker exec clab-cafeplanalto-cliente-carga curl -s http://loja.cafeplanalto.lab/api/health (poll ate 90 s)
```

### T01 — Filial acessa loja.cafeplanalto.lab: pagina, catalogo, pedido 201, produto inexistente 404, pedido gravado no banco (PASSOU)

- **Requisito:** A1
- **Esperado:** dig -> 172.20.10.20; HTML 200; /api/produtos com produtos; POST 201 com valor; produto inexistente 404; count de pedidos aumenta 1
- **Obtido:** dig -> 172.20.10.20. GET / -> 200, HTML 'Café Planalto - Loja' (4602 bytes). GET /api/produtos -> 200, 8 produtos. POST /api/pedidos produto 2 qtd 2 -> 201, valor_reais 77.0, id 26. Produto 9999 -> 404 {"detail":"produto nao encontrado"}. Banco: count 25 -> 26 (delta 1); linha id 26 = produto 2, qtd 2, valor 77.00.
- **Quando:** 2026-11-18T22:09:20-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-cliente-carga dig +short loja.cafeplanalto.lab; curl http://loja.cafeplanalto.lab/ ; curl .../api/produtos ; curl -X POST .../api/pedidos -d '{"produto_id":2,"quantidade":2}' ; curl -X POST .../api/pedidos -d '{"produto_id":9999,"quantidade":1}' ; docker exec clab-cafeplanalto-db psql -U loja -d loja -c 'select count(*) from pedidos'
```

### T02 — Caminho da filial atravessa a WAN: traceroute e captura no r-filial eth1 (PASSOU)

- **Requisito:** A1
- **Esperado:** traceroute passa por 10.0.0.1 (r-matriz eth1); captura mostra HTTP da filial (172.20.20.20) atravessando r-filial eth1
- **Obtido:** traceroute: 172.20.20.1 -> 10.0.0.1 -> 172.20.10.20. Captura no r-filial eth1: pacotes 172.20.20.20 > 172.20.10.20.80 com 'HTTP: GET /api/produtos' e 'HTTP/1.1 200 OK'. 3 GET / -> 200. Contador RX de eth1 cresceu de 650057 para 786322 bytes.
- **Quando:** 2026-11-18T22:09:40-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-cliente-carga traceroute -n -w 2 172.20.10.20 ; docker exec clab-cafeplanalto-r-filial tcpdump -c 10 -ni eth1 tcp port 80 (durante 3 requisicoes HTTP); ip -s link show eth1
```

### T03 — Metricas exigidas: nomes, TYPE, labels exatos, sem alta cardinalidade; contadores crescem (PASSOU)

- **Requisito:** A2
- **Esperado:** 5 metricas com TYPE counter/histogram/counter/counter/gauge; labels de http_requests_total = metodo, rota, status; histograma por rota; rota sem IDs; contadores crescem
- **Obtido:** TYPE: http_requests_total counter; http_request_duration_seconds histogram (label rota); pedidos_criados_total counter; pedidos_valor_reais_total counter; db_pool_conexoes_em_uso gauge. http_requests_total tem so os labels metodo, rota, status. Valores de rota: /health, /pedidos, /produtos (sem digitos). Soma http_requests_total 554 -> 851 em 30 s (297 req, ~9,9/s); pedidos_criados_total 114 -> 185. Observacao: o prometheus_client acrescenta series *_created (nao exigidas, inofensivas).
- **Quando:** 2026-11-18T22:10:02-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-prometheus curl -s http://172.20.10.21:8000/metrics (leitura t0 e t0+30 s; grep das metricas e dos valores do label rota)
```

### T04 — /health 200 com banco; docker stop db: 503 rapido, /produtos falha rapido, logs JSON de erro, db_pool; start: reconexao sem reinicio da api (PASSOU)

- **Requisito:** A2
- **Esperado:** /health 200 com banco; 503 com banco parado; /produtos < 3 s; logs JSON de conexao; db_pool presente; /health 200 apos start; RestartCount da api = 0
- **Obtido:** Antes: /health 200 (13 ms). Com db parado: /health 503 em 3 ms; /produtos 503 em 2,03 s; /pedidos 503 em 2,01 s. Logs JSON: 'falha de banco em /produtos: couldn't get a connection after 2.00 sec; erro de conexao: ... Connection refused'. db_pool_conexoes_em_uso = 3.0 na falha. Apos docker start db: /health 200 em 1,5 s desde o start. /produtos 200 em 0,84 s. RestartCount api = 0 (StartedAt inalterado); db = 0.
- **Quando:** 2026-11-18T22:10:55-03:00

Entrada:

```bash
curl http://172.20.10.21:8000/health ; docker stop clab-cafeplanalto-db ; curl /health ; curl /produtos ; docker logs --since 60s clab-cafeplanalto-api ; curl /metrics | grep db_pool ; docker start clab-cafeplanalto-db ; poll /health ; docker inspect -f '{{.RestartCount}}' clab-cafeplanalto-api
```

### T05 — Caos de latencia 800 ms em /produtos (direto e via loja); histograma muda; desligar restaura (PASSOU)

- **Requisito:** A2
- **Esperado:** 10 requisicoes ~0,8 s; contagem acima de le=0,5 cresce; apos desligar latencia normal
- **Obtido:** Caos aceito direto (HTTP 200) e pela loja (HTTP 200, /api/admin/caos funciona). 10 req com caos: 0,808 a 0,815 s (media 0,812). Contagem acima de le=0.5 de /produtos: 140 -> 206 (count 1239 -> 1305 com le=0.5 em 1099). Desligado: 10 req entre 0,002 e 0,005 s (media 0,003).
- **Quando:** 2026-11-18T22:11:42-03:00

Entrada:

```bash
curl -X POST http://172.20.10.21:8000/admin/caos -d '{"latencia_ms":800}' ; curl -X POST http://loja.cafeplanalto.lab/api/admin/caos -d '{"latencia_ms":800}' ; 10x GET /produtos (time_total) ; curl /metrics | grep 'rota="/produtos"' ; POST /admin/caos latencia_ms=0 ; 10x GET /produtos
```

### T06 — Caos de erro taxa_erro=0,2: fracao de 500 entre 0,12 e 0,28; contador status=500; logs; desligar (PASSOU)

- **Requisito:** A2
- **Esperado:** fracao de 500 entre 0,12 e 0,28; http_requests_total status=500 cresce; logs com status 500; desligado
- **Obtido:** 200 requisicoes: 153 x 200 e 47 x 500 (fracao 0,235). Contador http_requests_total{rota="/produtos",status="500"} = 49 apos o teste (serie inexistente antes). Logs: 'GET /produtos -> 500' (51 linhas com status 500 nos ultimos 60 s, incluindo k6). Desligado: 5 de 5 requisicoes 200.
- **Quando:** 2026-11-18T22:12:09-03:00

Entrada:

```bash
curl -X POST http://172.20.10.21:8000/admin/caos -d '{"taxa_erro":0.2}' ; 200x GET /produtos (codigo HTTP) ; curl /metrics | grep 'status="500"' ; docker logs --since 60s clab-cafeplanalto-api | grep '"status": 500' ; POST /admin/caos taxa_erro=0
```

### T07 — Logs JSON da API e do web: JSON valido, campos timestamp/nivel/rota/status/duracao_ms/trace_id, trace_id nao vazio (PARCIAL)

- **Requisito:** A2
- **Esperado:** todas as linhas da API sao JSON com os 6 campos e trace_id nao vazio nas requisicoes; web idem, linhas nao-JSON registradas
- **Obtido:** API: 2322 linhas, todas JSON valido com os 6 campos. trace_id nao vazio em todas as requisicoes de negocio (2229 linhas); vazio (null) em 18 linhas de /health (8) e /metrics (10), excluidos da instrumentacao OTel por desenho. Web: 2015 linhas JSON validas com os campos; 168 linhas nao-JSON (8 do entrypoint do nginx e 160 do error_log: 159 'OTel export failure' pois o Tempo ainda nao existe, 1 'connect() refused' no arranque). Campo nivel do web e sempre 'info', inclusive nas 53 respostas 5xx.
- **Quando:** 2026-11-18T22:12:26-03:00

Entrada:

```bash
docker logs --tail 20 clab-cafeplanalto-api | python3 json.loads ; docker logs clab-cafeplanalto-api (todo o log) ; docker logs --tail 20 clab-cafeplanalto-web ; docker logs clab-cafeplanalto-web (todo o log)
```

### T08 — nginx stub_status: acessivel de 172.20.0.0/16 e negado (403) de fora (PASSOU)

- **Requisito:** A2
- **Esperado:** 200 com Active connections de 172.20.x; 403 de 127.0.0.1, da gerencia 172.30.x e do host
- **Obtido:** Prometheus (172.20.99.20) -> 200 com 'Active connections: 1'. Cliente-carga -> 200. De 127.0.0.1 no web -> 403. zabbix-server (gerencia) -> IP de gerencia do web 172.30.0.14 -> 403. Host -> 172.30.0.14 -> 403. Sanity: / pelo IP de gerencia -> 200.
- **Quando:** 2026-11-18T22:13:01-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-prometheus curl -s http://172.20.10.20/nginx_status ; docker exec clab-cafeplanalto-web curl http://127.0.0.1/nginx_status ; docker exec clab-cafeplanalto-zabbix-server curl http://172.30.0.14/nginx_status ; curl http://172.30.0.14/nginx_status (host)
```

### T09 — Carga continua 5 a 20 req/s medida pela API, mix produtos e pedidos, origem 172.20.20.20 pela WAN (PASSOU)

- **Requisito:** A3
- **Esperado:** taxa entre 5 e 20 req/s; /produtos e /pedidos; pacotes de origem 172.20.20.20 (nenhum da gerencia); contadores da WAN crescem; k6 vivo
- **Obtido:** k6 rodando (PID 499001, wrapper 498851). t0 22:13:29 -> t0+60 22:14:30: 588 req em 60 s = 9,80 req/s. Mix: /produtos 449 (76%), /pedidos 139 (24%); a pagina / nao e contada pela API. Captura no web eth1: 220 pacotes, todos de 172.20.20.20 (0 de outras origens), 38 requisicoes HTTP. RX/TX da eth1 do r-filial cresceram ~1,1 MB e ~0,43 MB na janela. Observacao: o gauge db_pool_conexoes_em_uso ficou em 0 nas 6 amostras sob carga (ver meta).
- **Quando:** 2026-11-18T22:13:25-03:00

Entrada:

```bash
docker top clab-cafeplanalto-cliente-carga ; curl /metrics (t0) ; sleep 60 ; curl /metrics (t0+60 s) ; captura no netns do web (tcpdump -nn -i eth1 tcp port 80) ; ip -s link show eth1 no r-filial
```

### T10 — Resiliencia: docker stop dns por 20 s; k6 vivo (mesmo PID); docker start; taxa volta em ate 30 s (PASSOU)

- **Requisito:** A3
- **Esperado:** k6 mesmo PID antes, durante e depois; taxa zero com DNS fora; taxa normal em ate 30 s apos o start
- **Obtido:** k6 PID 499001 antes, durante (06:18 de etime) e depois (07:20). Com DNS parado: dig timed out; taxa 0,00 req/s em 20 s. Apos docker start: t+5 s 4,4 req/s; t+10 s 10,2; t+15 a t+60 s entre 9,8 e 10,4 req/s. dig volta a resolver 172.20.10.20.
- **Quando:** 2026-11-18T22:14:47-03:00

Entrada:

```bash
docker top clab-cafeplanalto-cliente-carga ; docker stop clab-cafeplanalto-dns ; sleep 20 ; docker start clab-cafeplanalto-dns ; taxa por janelas de 5 s via /metrics
```

### T11 — Regressao etapa 1: make test-rede 7/7; sem 172.30 em /etc/hosts de api, web, db e cliente-carga (PASSOU)

- **Requisito:** I1
- **Esperado:** 7 checks OK, exit 0; 0 linhas com 172.30 nos quatro nos
- **Obtido:** make test-rede: 7 de 7 [ OK ], exit 0. grep 172.30 em /etc/hosts: 0 linhas em api, web, db e cliente-carga.
- **Quando:** 2026-11-18T22:16:29-03:00

Entrada:

```bash
make test-rede ; docker exec clab-cafeplanalto-<api|web|db|cliente-carga> grep -c 172.30 /etc/hosts
```

### T12 — Screenshot da loja renderizada (vitrine com produtos), capturada pela gerencia (PASSOU)

- **Requisito:** A1
- **Esperado:** evidencias/loja.png com a loja renderizada (produtos carregados via /api/produtos)
- **Obtido:** Capturado evidencias/loja.png (PNG 1280x900). A imagem mostra a vitrine com os 8 cafes, nomes e precos carregados pela API. Desvio: o pull de mcr.microsoft.com/playwright:v1.49.0-jammy nao terminou em 300 s; usada a imagem local mcp-hub-playwright:latest (CLI do Playwright e Chromium ja instalados). Acesso via IP de gerencia do web (172.30.0.14) em clab-mgmt; o nginx responde pelo default_server.
- **Quando:** 2026-11-18T22:21:00-03:00

Entrada:

```bash
docker run --rm --network clab-mgmt -v evidencias:/out mcp-hub-playwright:latest node .../playwright/cli.js screenshot --full-page --viewport-size=1280,900 --wait-for-timeout=2500 http://172.30.0.14/ /out/loja.png
```

### T13 — Versionamento: arquivos no repositorio, COPY existentes, sem passo manual (PARCIAL)

- **Requisito:** I3
- **Esperado:** todos os artefatos (Dockerfiles, codigo, configs nginx, script k6, SQL de init) versionados no repositorio; nenhum passo manual
- **Obtido:** Os 13 COPY dos Dockerfiles apontam para arquivos existentes. Topologia usa imagens cafeplanalto/*, sem .env. README sem passo manual, e T00 reconstruiu do zero sem passo manual. PENDENCIA: images/api, images/cliente-carga, images/db e images/web estao untracked, e README.md e topology/cafeplanalto.clab.yml estao modificados, nenhum commitado (o validador nao commita).
- **Quando:** 2026-11-18T22:21:33-03:00

Entrada:

```bash
git status --short ; git ls-files --others --exclude-standard images ; verificacao dos COPY dos Dockerfiles ; grep -n '.env' topology/cafeplanalto.clab.yml ; grep -niE 'manual' README.md
```

## Observações

- T00: o make up rodou com cache do BuildKit (14 s). Nao houve build --no-cache nesta rodada; o build frio ja foi validado na Etapa 1.
- T07 (PARCIAL): o campo nivel dos logs do web e sempre 'info', inclusive nas 53 respostas 5xx registradas (T04 e T06). O campo existe, mas nao reflete a severidade. Na API, trace_id e nulo em /health e /metrics, que a instrumentacao OTel exclui por desenho; em todas as requisicoes de negocio o trace_id nao e vazio.
- T07: o web tem 168 linhas nao-JSON no log do contêiner: 8 do entrypoint do nginx, 159 'OTel export failure' (o Tempo so entra na etapa 5) e 1 'connect() refused' no arranque. As linhas de acesso (2015) sao todas JSON valido.
- T03: alem das 5 metricas exigidas, o prometheus_client expoe series *_created (gauges de timestamp de criacao). Nao sao exigidas e nao atrapalham.
- db_pool_conexoes_em_uso (gauge) ficou em 0 nas 6 amostras sob carga (~10 req/s, consultas de milissegundos): o pool quase nunca tem conexao em uso no instante da amostra. Durante a queda do banco (T04) o gauge subiu para 3, pois as tentativas de conexao ocupam o pool. O gauge responde, mas a carga atual nao o exercita de forma visivel.
- T04 e T05: a resposta de /produtos durante a queda do banco (2,0 s) e o caos de latencia (0,81 s) ficam dentro dos limites pedidos. A reconexao do pool foi imediata: /health voltou a 200 em 1,5 s desde docker start, sem reinicio da api (RestartCount 0).
- T05 e T06: os contadores http_requests_total e os buckets incluem tambem o trafego do k6, que e afetado pelo mesmo caos. As contagens dos testes usam os valores totais; a fracao de 500 do T06 e medida so nas 200 requisicoes sequenciais do teste.
- T05 e T10: as evidencias contem linhas repetidas por causa do sh -x (trace de echo com quebra de linha). A saida real esta em blocos de 10 linhas, com 'n=10' no resumo.
- T09: a captura do pacote foi feita com contêiner auxiliar alpine:3.20 compartilhando o netns do web (o web nao tem tcpdump). O IP 172.20.20.20 foi confirmado nos pacotes; o nginx nao registra IP de cliente no log JSON.
- T12: a imagem oficial mcr.microsoft.com/playwright:v1.49.0-jammy nao terminou o pull dentro do timeout de 300 s. A captura usou mcp-hub-playwright:latest (CLI do Playwright e Chromium ja instalados), na rede clab-mgmt, apontando para o IP de gerencia do web (172.30.0.14). O nginx responde pelo default_server, sem depender do Host header.
- T13 (PARCIAL): os diretorios images/api, images/cliente-carga, images/db e images/web estao untracked, e README.md e topology/cafeplanalto.clab.yml estao modificados (git status). O conteudo esta no diretorio de trabalho e reconstroi o lab sem passo manual, mas ainda nao esta commitado. Commit e de responsabilidade do autor; o validador nao fez commit.
- Escrita acidental: dois redirecionamentos de teste gravaram arquivos temporarios em /tmp do host (m1.txt, v2-m1.txt, v2-m2.txt e v2t05-a.txt). Foram removidos. Todos os temporarios restantes ficaram em validacao/etapa2/tmp/, que foi apagado no fim.
- Nenhuma correcao foi feita no repositorio. A falha de etapa 1 (T14 da rodada 1) nao foi reexecutada nesta etapa.

## Revisão do orquestrador

- Segunda validação (orquestrador, 2026-11-18): conferi a screenshot (vitrine com 8 cafés), criei pedido pela filial (201), conferi métricas e logs JSON da API no lab vivo.
- T07 PARCIAL corrigido após a validação: access log do nginx agora usa map $status → nivel (5xx error, 4xx warn); verificado pelo desenvolvedor com taxa_erro=1 e por mim no docker logs.
- T13 PARCIAL era só a ausência de commit, resolvida no commit desta etapa.
- db_pool_conexoes_em_uso fica ~0 sob 10 req/s (consultas rápidas); registrar no relatório como limitação de observabilidade do gauge amostrado no scrape.
