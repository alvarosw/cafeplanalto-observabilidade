# Validação independente — etapa4

Validacao independente da Etapa 4 (Prometheus, Alertmanager, Grafana, exporters e falhas injetadas) do Cafe Planalto. Testes executados no lab cafeplanalto ja no ar; nenhuma configuracao, codigo ou topologia alterados.

Resultado: **16 PASSOU · 0 PARCIAL · 0 FALHOU** (16 testes).

Dados estruturados em `report.json`; saídas brutas em `evidencias/`.

| ID | Requisito | Descrição | Resultado | Evidência |
|---|---|---|---|---|
| T01 | P1 | Todos os alvos do Prometheus up e jobs obrigatorios cobertos; enderecos de scrape 172.20.x/10.0.0.x | ✅ PASSOU | [evidencias/T01-resumo.txt](evidencias/T01-resumo.txt) |
| T02 | P1 | Metricas de cada exporter existem com series reais | ✅ PASSOU | [evidencias/T02-metricas.txt](evidencias/T02-metricas.txt) |
| T03 | P2 | Sonda blackbox na filial (172.20.20.30), coletada pela WAN; modulos http/dns/icmp; probe_success=1 por alvo | ✅ PASSOU | [evidencias/T03-sonda.txt](evidencias/T03-sonda.txt) |
| T04 | P3 | Regras: promtool check rules/config passam; for e severity em todos os alertas; recording rules usadas em painel/alerta | ✅ PASSOU | [evidencias/T04-promtool.txt](evidencias/T04-promtool.txt) |
| T05 | P3 | Alertmanager: amtool check-config; rota com group_by; receiver de e-mail; evidencia de envio real | ✅ PASSOU | [evidencias/T05-amtool.txt](evidencias/T05-amtool.txt) |
| T06 | Falha 4 | db fora (docker stop): alerta de Postgres/loja firing; restauracao e resolucao | ✅ PASSOU | [evidencias/T06-falha4-stop.txt](evidencias/T06-falha4-stop.txt) |
| T07 | Falha 6 | Erro de 20% na API via /admin/caos: TaxaErrosAlta firing e resolucao ao desligar | ✅ PASSOU | [evidencias/T07-erro20.txt](evidencias/T07-erro20.txt) |
| T08 | Falha 5 | Latencia de 800 ms via /admin/caos: LojaLenta firing e resolucao ao desligar | ✅ PASSOU | [evidencias/T08-latencia800.txt](evidencias/T08-latencia800.txt) |
| T09 | Falha 1 | WAN fora (eth1 do r-filial down): alerta da sonda firing; restauracao; test-rede | ✅ PASSOU | [evidencias/T09-wan-fora.txt](evidencias/T09-wan-fora.txt) |
| T10 | Falha 7 | DNS fora (docker stop dns): DnsFalhando firing; restauracao | ✅ PASSOU | [evidencias/T10-dns-fora.txt](evidencias/T10-dns-fora.txt) |
| T11 | P4 | Grafana: datasource Prometheus, 3 dashboards uids cp-use/cp-red/cp-negocio provisionados por arquivo | ✅ PASSOU | [evidencias/T11-grafana-api.txt](evidencias/T11-grafana-api.txt) |
| T12 | P4 | Dashboard USE: Utilization, Saturation e Errors para CPU, memoria, disco e rede; screenshot | ✅ PASSOU | [evidencias/T12-use.png](evidencias/T12-use.png) |
| T13 | P4 | Dashboard RED: Rate, Errors e Duration (p50/p95/p99) da loja/API; screenshot | ✅ PASSOU | [evidencias/T13-red.png](evidencias/T13-red.png) |
| T14 | P4 | Dashboard de negocio: pedidos/min e faturamento com consultas retornando dados; screenshot | ✅ PASSOU | [evidencias/T14-queries.txt](evidencias/T14-queries.txt) |
| T15 | P4/Reprodutibilidade | README com secao Prometheus/Grafana (portas, credenciais); .env.example com GRAFANA_ADMIN_PASSWORD; .env ignorado pelo git; sem senha SMTP literal | ✅ PASSOU | [evidencias/T15-readme-checagem.txt](evidencias/T15-readme-checagem.txt) |
| T16 | Estado final | Lab sem falhas: zero alertas firing, caos desligado, alvos up, make test-rede 7/7 | ✅ PASSOU | [evidencias/T16-estado-final.txt](evidencias/T16-estado-final.txt) |

## Detalhes

### T01 — Todos os alvos do Prometheus up e jobs obrigatorios cobertos; enderecos de scrape 172.20.x/10.0.0.x (PASSOU)

- **Requisito:** P1
- **Esperado:** Todos os alvos up; node_exporter com >=4 hosts; jobs cadvisor, api, postgres, nginx e blackbox presentes; nenhum scrape em 172.30.x
- **Obtido:** 21 alvos ativos, 21 up (0 down). Jobs: node=6 (dns, web, api, db, r-matriz, r-filial), api=1, cadvisor=1, postgres=1, nginx=1, blackbox-http=2, blackbox-dns=1, blackbox-icmp=5, dns-coredns=1, alertmanager=1, prometheus=1. Todas as URLs de scrape em 172.20.x (nenhuma 172.30.x). 10.0.0.1 e 10.0.0.2 aparecem apenas como parametro target do blackbox (probe ICMP da filial).
- **Quando:** 2026-11-19T03:23:06-03:00

Entrada:

```bash
curl -s http://localhost:9091/api/v1/targets | python3 (resumo por job/instance/health)
```

### T02 — Metricas de cada exporter existem com series reais (PASSOU)

- **Requisito:** P1
- **Esperado:** Cada consulta retorna series; pg_up==1; probe_success disponivel
- **Obtido:** node_cpu_seconds_total: 192 series (6 instancias); container_cpu_usage_seconds_total: 38 series (29 com name=clab-cafeplanalto-*); http_requests_total: 3 series (soma 12274); pedidos_criados_total=2568; pedidos_valor_reais_total=185367,10; pg_up=1; nginx_connections_active=2; probe_success: 8 series, todas =1; p95 da API (5 min)=0,0315 s.
- **Quando:** 2026-11-19T03:23:30-03:00

Entrada:

```bash
curl -s http://localhost:9091/api/v1/query?query=<metrica> (node_cpu_seconds_total, container_cpu_usage_seconds_total{name=~".+"}, http_requests_total, pedidos_criados_total, pg_up, nginx_connections_active, probe_success)
```

### T03 — Sonda blackbox na filial (172.20.20.30), coletada pela WAN; modulos http/dns/icmp; probe_success=1 por alvo (PASSOU)

- **Requisito:** P2
- **Esperado:** Sonda com eth1 172.20.20.30/24; rota de coleta passa por 10.0.0.2; modulos http_2xx, dns, icmp; probe_success=1 para loja HTTP, DNS e ICMP dos roteadores
- **Obtido:** Sonda: eth1 172.20.20.30/24 (LAN filial); eth0 172.30.0.16 e apenas gerencia. r-matriz: 172.20.20.30 via 10.0.0.2 dev eth1 (atravessa WAN). Modulos: http_2xx, dns, icmp. probe_success=1 em 8/8 alvos: loja-pagina e loja-catalogo (HTTP), dns-loja (172.20.10.10), r-matriz-wan 10.0.0.1, r-filial-wan 10.0.0.2, r-filial-lan 172.20.20.1, r-matriz-servicos 172.20.10.1, r-matriz-gerencia 172.20.99.1. probe_duration entre 0,0002 s e 0,0217 s.
- **Quando:** 2026-11-19T03:24:00-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-sonda ip -4 addr; ip route; docker exec clab-cafeplanalto-prometheus ip route get 172.20.20.30; docker exec clab-cafeplanalto-r-matriz ip route get 172.20.20.30; grep modulos sonda/blackbox.yml; curl /api/v1/query?query=probe_success
```

### T04 — Regras: promtool check rules/config passam; for e severity em todos os alertas; recording rules usadas em painel/alerta (PASSOU)

- **Requisito:** P3
- **Esperado:** promtool SUCCESS; 13 alertas com for e severity; >=1 recording rule usada em painel ou alerta
- **Obtido:** promtool config: SUCCESS (2 arquivos de regras). alertas.yml: 13 regras SUCCESS; regras-gravacao.yml: 12 regras SUCCESS. Os 13 alertas tem for: e severity: critical (LojaIndisponivelFilial 1m, SondaFilialInacessivel 30s, LojaLenta 30s, TaxaErrosAlta 30s, ApiForaDoAr 30s, PostgresForaDoAr 30s); warning (DnsFalhando 30s, RoteadorInacessivel 1m, LatenciaWanAlta 1m, CpuAltaHost 2m, MemoriaAltaHost 2m, ContainerReiniciando 30s, ExportadorIndisponivel 1m). Recording rules: 12 regras, 8 nomes distintos; usadas em painel e alerta (loja:latencia_p95:1m em LojaLenta e cp-red; loja:http_erros:ratio_rate1m em TaxaErrosAlta e cp-red; loja:pedidos/faturamento/ticket em cp-negocio e cp-red). Bonus: sim.
- **Quando:** 2026-11-19T03:25:00-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-prometheus promtool check config /etc/prometheus/prometheus.yml; promtool check rules alertas.yml regras-gravacao.yml; grep de regras em grafana/dashboards/*.json e alertas.yml
```

### T05 — Alertmanager: amtool check-config; rota com group_by; receiver de e-mail; evidencia de envio real (PASSOU)

- **Requisito:** P3
- **Esperado:** check-config SUCCESS; route com group_by e receiver de e-mail; contadores de e-mail com envios e sem falhas; evidencia de envio em desenvolvimento
- **Obtido:** amtool check-config SUCCESS (1 receiver, 1 template). Rota padrao: receiver email-gerencia, group_by [alertname, severity], group_wait 30s, group_interval 2m, repeat_interval 2h. Contador vivo (desde o ultimo restart): alertmanager_notifications_total{integration=email}=2; alertmanager_notifications_failed_total=0 em todos os motivos. Evidencia de desenvolvimento: teste-real-email.txt (node-web pausado 03:11:09, ExportadorIndisponivel firing em 90 s, resolvido em 5 s, notificacoes email 0 -> 2, falhas 0); mailpit-alertmanager.txt (SMTP falso, lista de FIRING/RESOLVED, notificacoes email=28, falhas=0). Nenhum e-mail enviado nesta validacao.
- **Quando:** 2026-11-19T03:26:00-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-alertmanager amtool check-config /etc/alertmanager/alertmanager.yml; curl -s http://localhost:9093/api/v2/status (config redigida: so nomes e group_by); curl -s http://localhost:9093/metrics | grep notifications (integration=email); leitura de validacao/etapa4/desenvolvimento/teste-real-email.txt e mailpit-alertmanager.txt (emails redigidos)
```

### T06 — db fora (docker stop): alerta de Postgres/loja firing; restauracao e resolucao (PASSOU)

- **Requisito:** Falha 4
- **Esperado:** PostgresForaDoAr firing em <=120 s; resolucao apos docker start
- **Obtido:** docker stop levou 0,18 s (marco zero 03:24:05). PostgresForaDoAr: pending em 15 s, firing em 45,1 s. LojaIndisponivelFilial firing em ~76 s (observado 03:25:21). LojaLenta e TaxaErrosAlta tambem firing (efeito dos 500 da API). Restauracao (docker start 03:25:32): PostgresForaDoAr resolveu em 15 s; LojaIndisponivelFilial em 45 s; LojaLenta e TaxaErrosAlta em 90,1 s. pg_up=1 apos restauracao. Efeito colateral: ContainerReiniciando firing ate 120,1 s apos o restart (esperado).
- **Quando:** 2026-11-19T03:24:05-03:00

Entrada:

```bash
docker stop clab-cafeplanalto-db; poll /api/v1/alerts a cada 5 s ate PostgresForaDoAr firing (max 180 s); docker start clab-cafeplanalto-db; poll ate resolver
```

### T07 — Erro de 20% na API via /admin/caos: TaxaErrosAlta firing e resolucao ao desligar (PASSOU)

- **Requisito:** Falha 6
- **Esperado:** TaxaErrosAlta firing em <=180 s; resolve ao desligar
- **Obtido:** Caos ligado em 03:29:22 (resposta taxa_erro=0.2). TaxaErrosAlta: pending em 40 s, firing em 70,1 s. Taxa 5xx medida = 22,6% (limite 5%). Caos desligado em 03:30:36 (taxa_erro=0.0 confirmado); TaxaErrosAlta resolveu em 55,1 s.
- **Quando:** 2026-11-19T03:29:22-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-cliente-carga curl -s -X POST 'http://172.20.10.21:8000/admin/caos?taxa_erro=0.2'; poll TaxaErrosAlta (max 180 s); curl -X POST ...?taxa_erro=0; poll resolvido
```

### T08 — Latencia de 800 ms via /admin/caos: LojaLenta firing e resolucao ao desligar (PASSOU)

- **Requisito:** Falha 5
- **Esperado:** Baseline sem alertas; LojaLenta firing; resolve ao desligar
- **Obtido:** Baseline: 0 alertas firing, 0 pending. Caos 800 ms ligado em 03:31:37 (resposta latencia_ms=800). LojaLenta: pending em 25 s, firing em 55,1 s; p95 total = 0,99 s (limite 0,3 s). Caos desligado em 03:32:35 (latencia_ms=0 confirmado); LojaLenta resolveu em 60,1 s.
- **Quando:** 2026-11-19T03:31:37-03:00

Entrada:

```bash
curl /api/v1/alerts (baseline); docker exec clab-cafeplanalto-cliente-carga curl -s -X POST 'http://172.20.10.21:8000/admin/caos?latencia_ms=800'; poll LojaLenta; curl -X POST ...?latencia_ms=0; poll resolvido
```

### T09 — WAN fora (eth1 do r-filial down): alerta da sonda firing; restauracao; test-rede (PASSOU)

- **Requisito:** Falha 1
- **Esperado:** Alerta da sonda/filial firing; restauracao com alvos up e alerta resolvido; test-rede 7/7
- **Obtido:** Interface WAN do r-filial = eth1 (10.0.0.2/30), confirmada. Baseline: 0 alertas, 8/8 blackbox up. eth1 down em 03:33:44: SondaFilialInacessivel firing em 50,1 s (pending em 20 s). eth1 up em 03:34:40: alerta resolveu em 10,0 s; 8/8 alvos blackbox up. make test-rede apos restauracao: 7 de 7 OK, 'Todos os testes passaram' (exit 0).
- **Quando:** 2026-11-19T03:33:44-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-r-filial ip -br addr; docker exec clab-cafeplanalto-r-filial ip link set eth1 down; poll SondaFilialInacessivel (max 180 s); docker exec clab-cafeplanalto-r-filial ip link set eth1 up; poll resolvido; make test-rede
```

### T10 — DNS fora (docker stop dns): DnsFalhando firing; restauracao (PASSOU)

- **Requisito:** Falha 7
- **Esperado:** DnsFalhando firing; resolve apos restauracao
- **Obtido:** Baseline: 0 alertas. docker stop em 03:34:59: DnsFalhando pending em 25 s, firing em 55,1 s. docker start em 03:35:58: DnsFalhando e LojaIndisponivelFilial resolveram em 25,0 s; probe_success dns = 1. Efeito colateral: ContainerReiniciando em pending apos o restart (janela de 5 min).
- **Quando:** 2026-11-19T03:34:59-03:00

Entrada:

```bash
curl /api/v1/alerts (baseline); docker stop clab-cafeplanalto-dns; poll DnsFalhando (max 180 s); docker start clab-cafeplanalto-dns; poll resolvido; probe_success dns
```

### T11 — Grafana: datasource Prometheus, 3 dashboards uids cp-use/cp-red/cp-negocio provisionados por arquivo (PASSOU)

- **Requisito:** P4
- **Esperado:** Datasource prometheus; 3 dashboards na pasta Cafe Planalto; provisionedFile=true
- **Obtido:** Datasource: prometheus (tipo prometheus, http://172.20.99.20:9090, padrao, somente leitura). Dashboards na pasta 'Café Planalto': cp-use 'Infraestrutura — método USE' (30 paineis em 6 rows); cp-red 'Aplicação — método RED' (14 paineis em 6 rows); cp-negocio 'Negócio — pedidos e faturamento' (9 paineis em 2 rows). Todos com provisionedFile=true (use.json, red.json, negocio.json). Arquivos: grafana/provisioning/dashboards/cafe-planalto.yml e grafana/provisioning/datasources/prometheus.yml.
- **Quando:** 2026-11-19T03:29:00-03:00

Entrada:

```bash
curl -s -u admin:<senha> http://localhost:3000/api/datasources; /api/search?type=dash-db; /api/dashboards/uid/<uid>; find grafana/provisioning -type f
```

### T12 — Dashboard USE: Utilization, Saturation e Errors para CPU, memoria, disco e rede; screenshot (PASSOU)

- **Requisito:** P4
- **Esperado:** Paineis U/S/E para CPU, memoria, disco e rede; PNG com dados
- **Obtido:** CPU: U 'Utilização de CPU do host (%)' (valor 32,1%), S 'Saturação: load por CPU' e 'PSI de CPU', E 'Erros: steal de CPU'. Memoria: U 'Utilização de memória do host (%)' (41,3%), S 'PSI de memória' e 'swap em uso', E 'Erros: OOM kills (15 min)'. Disco: U 'Utilização de disco (%)', S 'fila de I/O' e 'taxa de I/O', E 'sistemas de arquivos somente leitura'. Rede (eth1-eth3): U 'Utilização de rede (bit/s)', S 'descartes de pacotes', E 'Erros de rede'. Alem disso: contêineres e sondas. Screenshot T12-use.png (1600x1000, com dados).
- **Quando:** 2026-11-19T03:37:30-03:00

Entrada:

```bash
grafana/dashboards/use.json (titulos e expr); docker run --rm --entrypoint node --network host -e GF_PASS=*** -v validacao/etapa4:/work mcp-hub-playwright:latest /work/screenshot.js http://localhost:3000 /work/evidencias/T12-use.png 'd/cp-use?kiosk&from=now-30m&to=now' 10000
```

### T13 — Dashboard RED: Rate, Errors e Duration (p50/p95/p99) da loja/API; screenshot (PASSOU)

- **Requisito:** P4
- **Esperado:** Paineis de Rate, Errors e Duration com p95/p99; PNG com dados
- **Obtido:** Rate: stat 'Requisições por segundo' (10,1 req/s no print), por rota e por status. Errors: stat 'Erros 5xx (taxa)' (0% no print), taxa de 5xx por rota, respostas 5xx por rota. Duration: stat 'Latência p95 (total)' (43,5 ms no print), 'Latência total (s)' com p50, p95 e p99 e linha de referencia 0,3 s, e 'Latência p95 por rota'. Screenshot T13-red.png com dados.
- **Quando:** 2026-11-19T03:37:45-03:00

Entrada:

```bash
grafana/dashboards/red.json (titulos e expr); screenshot.js em d/cp-red?kiosk&from=now-30m&to=now
```

### T14 — Dashboard de negocio: pedidos/min e faturamento com consultas retornando dados; screenshot (PASSOU)

- **Requisito:** P4
- **Esperado:** Consultas com valores nao vazios; PNG com dados
- **Obtido:** pedidos/min = 54,7 (query em 03:36); faturamento/min = R$ 4.325,20; ticket medio 5 min = R$ 71,38; faturamento acumulado da API = R$ 262.944,30. No print (03:38): pedidos/min 112-117, faturamento/min R$ 8,68 mil, ticket medio R$ 74,4 (a carga do k6 varia). Screenshot T14-negocio.png com dados.
- **Quando:** 2026-11-19T03:36:30-03:00

Entrada:

```bash
curl -s http://localhost:9091/api/v1/query?query=<expr> (sum(rate(pedidos_criados_total[1m]))*60; sum(rate(pedidos_valor_reais_total[1m]))*60; ticket medio; loja:pedidos:rate1m); screenshot T14-negocio.png
```

### T15 — README com secao Prometheus/Grafana (portas, credenciais); .env.example com GRAFANA_ADMIN_PASSWORD; .env ignorado pelo git; sem senha SMTP literal (PASSOU)

- **Requisito:** P4/Reprodutibilidade
- **Esperado:** Secao no README com portas 3000/9091/9093 e login; GRAFANA_ADMIN_PASSWORD no .env.example; .env ignorado; nenhum smtp_auth_password literal
- **Obtido:** README: secao 'Prometheus, Alertmanager e Grafana (etapa 4)' com portas 3000, 9091, 9093, login admin e variavel GRAFANA_ADMIN_PASSWORD. .env.example contem GRAFANA_ADMIN_PASSWORD. git check-ignore: '.gitignore:5:.env' (ignorado). Ocorrencias de 'smtp_auth_password:' com valor literal: 0 arquivos. README sem ZBX_SMTP_PASSWORD literal. Obs.: o README traz a senha padrao de laboratorio do Grafana (credencial do lab, nao SMTP).
- **Quando:** 2026-11-19T03:39:00-03:00

Entrada:

```bash
grep -n README.md; grep GRAFANA_ADMIN_PASSWORD .env.example (valor redigido); git check-ignore -v .env; grep -rln 'smtp_auth_password:' --exclude=.env --exclude-dir=.git --exclude-dir=evidencias .
```

### T16 — Lab sem falhas: zero alertas firing, caos desligado, alvos up, make test-rede 7/7 (PASSOU)

- **Requisito:** Estado final
- **Esperado:** 0 firing; caos zerado; todos os alvos up; test-rede 7/7; contêineres Up
- **Obtido:** Alertas firing: 0, pending: 0. Caos: latencia_ms=0, taxa_erro=0.0. Alvos: 21/21 up. make test-rede: 7 de 7 OK, exit 0. Contêineres clab-cafeplanalto Up: 29 de 29. eth1 do r-filial UP. Obs.: ContainerReiniciando levou 70,1 s para resolver apos o restart do dns (ultimo restart), e ficou firing ate la.
- **Quando:** 2026-11-19T03:42:00-03:00

Entrada:

```bash
curl -s http://localhost:9091/api/v1/alerts; GET /admin/caos; curl /api/v1/targets; make test-rede; docker ps
```

## Observações

- Falhas injetadas e restauradas, cada uma com medicao de disparo e resolucao em segundos: db (T06), caos 20% de erro (T07), caos 800 ms (T08), WAN r-filial eth1 (T09), dns (T10).
- Efeito colateral esperado: docker start de db e dns dispara ContainerReiniciando por ~5 min (janela da regra). Foi aguardado para resolver antes de cada proximo teste e no estado final.
- Medicoes com poll a cada 5 s na API do Prometheus; o instante de marco zero e o fim do docker stop ou a resposta do POST de caos. Precisao de ~5 s mais o intervalo de avaliacao.
- Alertmanager: o contador alertmanager_notifications_total{integration=email} e zerado a cada restart do contêiner; por isso o valor vivo (2) difere do registrado no Mailpit (28) em desenvolvimento.
- E-mail: nenhum e-mail real foi disparado nesta validacao. A configuracao foi validada por amtool e os envios reais foram conferidos nas evidencias de desenvolvimento (com enderecos e senhas redigidos).
- Screenshots feitos com o contêiner mcp-hub-playwright e login pelo formulario do Grafana (validacao/etapa4/screenshot.js). A senha foi passada por variavel de ambiente e nao foi gravada.
- Verificacao de segredos (T15) excluiu a propria pasta validacao/etapa4/evidencias, que contem saidas desta validacao, e o .env. Nenhum smtp_auth_password literal encontrado no restante do repositorio.
- Nenhum problema de funcionamento encontrado. Todos os testes T01 a T16 passaram.

## Revisão do orquestrador

- Conferi o report.json: os 16 testes têm entrada, esperado e obtido com números medidos, e as evidências brutas existem em evidencias/.
- Conferi o estado vivo: 21/21 alvos up, 0 alertas firing, e nenhum segredo ou endereço de e-mail nos arquivos versionados (grep pela senha e pelo endereço deu vazio).
- Tempos medidos (firing): F1 50 s, F4 45 s, F5 55 s, F6 70 s e F7 55 s, todos dentro de 2 min. F2 e F3 foram medidos no desenvolvimento (45 s e 75 s), ver desenvolvimento/.
- Corrigido depois da validação: as linhas de seção dos 3 dashboards estavam todas em y=0 e se empilhavam no topo; recalculei o gridPos. Também os indicadores 'PostgreSQL no ar' e 'nginx no ar' mostravam 1 em vermelho; agora exibem OK em verde e FORA em vermelho. Os screenshots em docs/img foram refeitos depois das correções.
- Limitação aceita para laboratório: a senha SMTP aparece em docker inspect do alertmanager, porque o containerlab injeta o env-file. Ela não fica no repositório.
- O Prometheus é publicado na porta 9091 do host, porque a 9090 já está ocupada por outro serviço da máquina; dentro do lab ele continua na 9090.
