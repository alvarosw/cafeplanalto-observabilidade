# Validação independente — etapa5

Validacao independente da Etapa 5 (Loki/Alloy, correlacao metrica-log-trace, SLOs e alertas de burn rate, Tempo, plugin Zabbix) do Cafe Planalto. Lab cafeplanalto no ar; nenhuma configuracao, codigo, dashboard ou topologia alterados. Injecoes de falha (caos de erro 20% e latencia 800 ms) feitas com silencio do Alertmanager e acao de e-mail do Zabbix desativada.

Resultado: **8 PASSOU · 3 PARCIAL · 0 FALHOU** (11 testes).

Dados estruturados em `report.json`; saídas brutas em `evidencias/`.

| ID | Requisito | Descrição | Resultado | Evidência |
|---|---|---|---|---|
| T01 | O1 | Loki recebe logs de api, web e db; labels de baixa cardinalidade (trace_id nao e label) | ✅ PASSOU | [evidencias/T01.txt](evidencias/T01.txt) |
| T02 | O1 | Logs de api e web sao JSON parseavel com campos de negocio | ✅ PASSOU | [evidencias/T02.txt](evidencias/T02.txt) |
| T03 | O1 | Alloy coleta por config versionada; Prometheus raspa loki, alloy e tempo | ✅ PASSOU | [evidencias/T03.txt](evidencias/T03.txt) |
| T04 | O2 | Correlacao metrica -> log em 1 clique no cp-red e painel de logs com linhas | ✅ PASSOU | [evidencias/T04.txt](evidencias/T04.txt) |
| T05 | O3 | SLOs 99,5% disponibilidade e 300 ms/95% latencia com recording rules, error budget e justificativa | ✅ PASSOU | [evidencias/T05.txt](evidencias/T05.txt) |
| T06 | Bonus O3 (burn rate) | Alertas multiwindow multi-burn-rate: tempo ate o primeiro firing com caos 20% de erro e tempo de resolucao | ⚠️ PARCIAL | [evidencias/T06.txt](evidencias/T06.txt) |
| T07 | Bonus O2 (traces) | Trace completo no Tempo com spans de web, api e banco | ✅ PASSOU | [evidencias/T07.txt](evidencias/T07.txt) |
| T08 | Bonus O2 (trace-log) | Correlacao trace<->log: configuracao dos datasources e prova funcional nos dois sentidos | ⚠️ PARCIAL | [evidencias/T08.txt](evidencias/T08.txt) |
| T09 | Bonus (plugin Zabbix) | Plugin Zabbix habilitado, datasource OK, painel Zabbix Problems, latencia ICMP e problema real com latencia 800 ms | ✅ PASSOU | [evidencias/T09.txt](evidencias/T09.txt) |
| T10 | Reprodutibilidade e seguranca | Componentes na topologia e no build; README com onde clicar; sem senha SMTP literal no repositorio | ✅ PASSOU | [evidencias/T10.txt](evidencias/T10.txt) |
| T11 | Estado final | Estado final: alertas, caos, alvos, make test-rede, silencio e acao Zabbix | ⚠️ PARCIAL | [evidencias/T11.txt](evidencias/T11.txt) |

## Detalhes

### T01 — Loki recebe logs de api, web e db; labels de baixa cardinalidade (trace_id nao e label) (PASSOU)

- **Requisito:** O1
- **Esperado:** contagem >0 para api, web e db; labels sem trace_id
- **Obtido:** 5 min: api=3010, web=3102, db=2 linhas. Labels indexados: container, nivel, service_name, servico (sem trace_id, status, rota ou duracao_ms). trace_id e structured metadata.
- **Quando:** 2026-11-19T05:01:00-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-prometheus wget -qO- 'http://172.20.99.23:3100/loki/api/v1/query?query=sum by (servico) (count_over_time({servico=~".+"}[5m]))'; ... /loki/api/v1/labels
```

### T02 — Logs de api e web sao JSON parseavel com campos de negocio (PASSOU)

- **Requisito:** O1
- **Esperado:** campos nivel, status, trace_id, rota, duracao_ms em cada linha
- **Obtido:** api: 3 linhas com chaves duracao_ms, mensagem, metodo, nivel, rota, status, timestamp, trace_id. web: 2 linhas com as mesmas chaves + upstream_ms.
- **Quando:** 2026-11-19T05:01:10-03:00

Entrada:

```bash
GET /loki/api/v1/query_range?query={servico="api"} | json&limit=3 (e servico="web")
```

### T03 — Alloy coleta por config versionada; Prometheus raspa loki, alloy e tempo (PASSOU)

- **Requisito:** O1
- **Esperado:** config identica; componentes healthy; alvos loki/alloy/tempo up
- **Obtido:** config do contêiner identica ao repositorio; 5 componentes healthy (discovery.docker, discovery.relabel, loki.source.docker, loki.process, loki.write); alvos loki, alloy, tempo up=1; loki_source_docker_target_parsing_errors_total=0.
- **Quando:** 2026-11-19T05:01:24-03:00

Entrada:

```bash
diff alloy/config.alloy <arquivo montado em /etc/alloy/config.alloy>; GET 172.20.99.25:12345/api/v0/web/components; GET localhost:9091/api/v1/targets
```

### T04 — Correlacao metrica -> log em 1 clique no cp-red e painel de logs com linhas (PASSOU)

- **Requisito:** O2
- **Esperado:** data links nos paineis de erro e latencia; Explore abre com linhas; painel de logs com linhas
- **Obtido:** cp-red: 3 paineis com link 'Ver logs 5xx no Loki' e 3 com 'Ver logs lentos (> 300 ms)'. Link 5xx resolvido abre Explore com 148 linhas (Loki 1h = 148). Painel de logs do cp-red mostra linhas de ERROR 503. Link de latencia nao capturado em tela.
- **Quando:** 2026-11-19T05:02:00-03:00

Entrada:

```bash
GET /api/dashboards/uid/cp-red; resolver URL do data link; docker run ... screenshot.js http://localhost:3000 <caminho-explore>
```

### T05 — SLOs 99,5% disponibilidade e 300 ms/95% latencia com recording rules, error budget e justificativa (PASSOU)

- **Requisito:** O3
- **Esperado:** regras presentes; valores calculados; README justifica objetivos; cp-slo com dados
- **Obtido:** Regras: 16 ruins_ratio, 8+8 burn_rate, sli_30d e orcamento_restante_ratio por SLO. Disponibilidade SLI 30d=99,47% (orcamento -5,2%, janela parcial de ~1h de dados). Latencia SLI 30d=98,99% (orcamento 79,7%). README tem 'Por que 99,5%' e 'Por que 300 ms e 95%'. cp-slo mostra SLI, orcamento, burn rate e alertas.
- **Quando:** 2026-11-19T05:03:15-03:00

Entrada:

```bash
grep record/alert prometheus/rules/slo.yml; PromQL slo:disponibilidade:sli_30d, orcamento_restante_ratio, slo:latencia:sli_30d, ...; screenshot cp-slo
```

### T06 — Alertas multiwindow multi-burn-rate: tempo ate o primeiro firing com caos 20% de erro e tempo de resolucao (PARCIAL)

- **Requisito:** Bonus O3 (burn rate)
- **Esperado:** primeiro burn rate firing em ate 15 min; resolucao registrada (max 15 min) ou explicada
- **Obtido:** TaxaErrosAlta firing em 60 s. Primeiro burn rate firing: SLODisponibilidadeQueimaModerada (6x, 6h/30m) em 541 s (~9 min); burn 5m chegou a 41. SLODisponibilidadeQueimaRapida (14,4x) NAO disparou em 15 min. Caos desligado: TaxaErrosAlta resolveu em 60 s. QueimaModerada nao resolveu em 900 s: 30m burn travado em 12,3 (janela de 30 min ainda contem os 9 min de erro), volta a <=6 em ~25 min. Ticket3x tambem firing ao fim.
- **Quando:** 2026-11-19T05:11:47-03:00

Entrada:

```bash
POST /admin/caos?taxa_erro=0.2 (docker exec clab-cafeplanalto-web curl ...); GET localhost:9091/api/v1/alerts a cada 15 s; POST /admin/caos?taxa_erro=0 ; silencio Alertmanager ativo
```

### T07 — Trace completo no Tempo com spans de web, api e banco (PASSOU)

- **Requisito:** Bonus O2 (traces)
- **Esperado:** trace com spans web, api e db/postgresql (>=3 spans)
- **Obtido:** trace 016dd7c24d8fcb682e4aa10ebfe2459e: 6 spans. web: SERVER /api/ (http.route=/api/). api: SERVER GET /produtos, 3 CLIENT com db.system=postgresql (db.name=loja, SELECT FROM produtos), INTERNAL. Banco aparece como spans postgresql do service api, nao como service.name=db. Screenshot Explore com trace e spans.
- **Quando:** 2026-11-19T05:05:00-03:00

Entrada:

```bash
GET /api/search?tags=db.system%3Dpostgresql&limit=5; GET /api/traces/<traceID>; Explore tempo (TraceQL trace:id)
```

### T08 — Correlacao trace<->log: configuracao dos datasources e prova funcional nos dois sentidos (PARCIAL)

- **Requisito:** Bonus O2 (trace-log)
- **Esperado:** tracesToLogsV2 -> loki; derivedField trace_id -> tempo funcionando para api e web; ida e volta encontrando o trace
- **Obtido:** log->Tempo: 5 de 5 trace_ids (api e web) encontrados no Tempo (6 a 8 spans). Tempo->Loki: trace 016dd... retorna 2 linhas (api e web). DERIVED FIELD DEFEITUOSO: regex '"trace_id":"([0-9a-f]{32})"' casa com as linhas do web (sem espaco) e NAO casa com as linhas do api (JSON com espaco apos ':'): 0 de 3 linhas api casam, 3 de 3 web casam. Link 'Abrir trace no Tempo' nao aparece para api.
- **Quando:** 2026-11-19T05:08:00-03:00

Entrada:

```bash
GET /api/datasources/uid/tempo e /uid/loki; GET /loki/api/v1/query_range?query={servico="api"}|json; GET /api/traces/<trace_id>; Loki {servico=~"api|web|db"} |= "<trace_id>"
```

### T09 — Plugin Zabbix habilitado, datasource OK, painel Zabbix Problems, latencia ICMP e problema real com latencia 800 ms (PASSOU)

- **Requisito:** Bonus (plugin Zabbix)
- **Esperado:** plugin enabled; health OK; painel sem erro; 'Loja lenta' listado com caos 800 ms e resolvido apos desligar
- **Obtido:** plugin 6.10.2 enabled; health 'Zabbix API version 8.0.0' OK. Painel Zabbix Problems sem erro (No problems antes). Latencia ICMP WAN com dados (ate 160 us). Com latencia 800 ms, 'Loja lenta: tempo de resposta acima de 0,5 s' apareceu em 46 s; screenshot mostra web/Average. Desligado: problema resolvido em 30 s.
- **Quando:** 2026-11-19T05:36:47-03:00

Entrada:

```bash
GET /api/plugins/alexanderzobnin-zabbix-app/settings; GET /api/datasources/uid/zabbix/health; POST /admin/caos?latencia_ms=800 e latencia_ms=0; python3 -I validacao/etapa3/zapi.py problem.get; screenshots cp-combinado
```

### T10 — Componentes na topologia e no build; README com onde clicar; sem senha SMTP literal no repositorio (PASSOU)

- **Requisito:** Reprodutibilidade e seguranca
- **Esperado:** loki, alloy, tempo na topologia; build cobre images/*; secao Etapa 5 no README; nenhum valor SMTP literal
- **Obtido:** loki, alloy, tempo na topologia; Makefile constroi images/* (inclui loki, tempo, alloy); .env nao versionado (0 arquivos .env rastreados). Nenhuma atribuicao literal de senha SMTP; no historico so ha placeholders ('<valor>' e '<modelo>'). Nao executei make up do zero (lab nao foi reiniciado): reprodutibilidade verificada estaticamente. Observacao: senha de root do roteador 'CafePlanalto2026' literal em images/roteador/Dockerfile (nao e SMTP; senha de laboratorio documentada).
- **Quando:** 2026-11-19T05:12:00-03:00

Entrada:

```bash
grep loki/alloy/tempo topology/cafeplanalto.clab.yml; grep IMAGENS Makefile; git ls-files; grep -rIn SMTP password (excluindo .env, .git, evidencias); git log -p | grep ZBX_SMTP_PASSWORD=
```

### T11 — Estado final: alertas, caos, alvos, make test-rede, silencio e acao Zabbix (PARCIAL)

- **Requisito:** Estado final
- **Esperado:** 0 firing; caos 0; alvos up; make test-rede 7/7; silencio removido; acao Zabbix status 0; problemas Zabbix listados
- **Obtido:** 0 firing NAO atingido: SLODisponibilidadeTicket3x e SLODisponibilidadeTicket1x firing (ativos desde 05:13 e 05:12 local; burn 2h do Ticket3x caiu de 7,3 para 4,4 em ~36 min; Ticket1x usa janela 3d/6h e so zera em horas). Caos 0 (latencia_ms 0, taxa_erro 0). 24/24 alvos up. make test-rede 7/7 OK. Silencio validacao-etapa5 original expirou (08:51Z); dois silencios renovados automaticamente por um guard de fundo (4c0a3298 ate 09:21Z e 0ae6a4d1 ate 09:46Z), ativos. Acao Zabbix 'Notificar problemas' status 1 (desativada). Nenhum problema Zabbix ativo agora ('Loja lenta' resolveu 30 s apos desligar o caos). Alertmanager email=0 envios.
- **Quando:** 2026-11-19T06:16:13-03:00

Entrada:

```bash
GET localhost:9091/api/v1/alerts; GET 172.20.10.21:8000/admin/caos; GET localhost:9091/api/v1/targets; make test-rede; GET localhost:9093/api/v2/silences; zapi.py action.get status
```

## Observações

- DEFEITO (T08): o derivedField trace_id do datasource Loki usa a regex "trace_id":"([0-9a-f]{32})" (sem espaco). As linhas JSON da API tem espaco apos ':' e nao casam: o link 'Abrir trace no Tempo' nao aparece para api. Web casa. Medido com a regex configurada sobre linhas reais.
- T06: o primeiro alerta de burn rate a disparar foi SLODisponibilidadeQueimaModerada (6x) em 541 s. SLODisponibilidadeQueimaRapida (14,4x) nao disparou em 15 min: a janela de 1 h precisa de ~30 min de erro a 20%. O README (Etapa 5) cita QueimaRapida em firing aos 480 s e resolvido em 240 s; nao foi reproduzido nesta medicao.
- T06: SLODisponibilidadeQueimaModerada nao resolveu em 15 min; a janela de 30 min mantem o burn em ~12 ate ~25 min apos desligar o caos, por aritmetica da janela, e volta a 6x ou menos depois disso.
- Silencio e Alertmanager: o silencio de 40 min (991dd3a0) expirou as 08:51Z. Como SLODisponibilidadeTicket3x e Ticket1x continuam firing (janelas 2h, 1d, 3d, 6h dependem de horas de dados), remover o silencio enviaria e-mail real. Por isso ele foi renovado por um processo de fundo (guarda, scratchpad da sessao), que segue ativo. Decisao pendente: aguardar os alertas zerarem e depois remover os silencios validacao-etapa5 (DELETE /api/v2/silence/<id>) e reativar a acao Zabbix (action.update status 0). Nada foi enviado por e-mail (alertmanager_notifications_total email = 0 no fim).
- Zabbix: a acao 'Notificar problemas Café Planalto' (actionid 7) segue com status 1 (desativada) pelo mesmo motivo; reativar com status 0 e necessario para o estado final normal.
- Plugin Zabbix (T09): painel 'Zabbix Problems' sem erro, latencia ICMP WAN com dados (o README dizia 'No data' na etapa anterior; agora ha dados). 'Loja lenta' apareceu 46 s apos latencia 800 ms e resolveu 30 s apos desligar.
- Logs e traces (T07): db aparece como spans postgresql (CLIENT) do servico api, nao como servico 'db' proprio, como o README ja descreve.
- T10 e estatico: make up nao foi executado do zero (lab nao foi reiniciado). Literal 'CafePlanalto2026' como senha de root no images/roteador/Dockerfile (senha de laboratorio documentada, nao SMTP). No historico git ha apenas placeholders '<valor>' e '<modelo>' para ZBX_SMTP_PASSWORD.
- Silencio: o criador e 'validacao-etapa5'. Nenhum arquivo .env foi lido; nenhum e-mail real foi enviado pelos testes.
- Dados de janela de 30 dias: o lab tem ~1 h de dados de API; SLOs de 30 dias sao parciais (orcamento de disponibilidade negativo).

## Revisão do orquestrador

- Conferi o report.json: 8 PASSOU e 3 PARCIAL, com entradas e números medidos. Revisei os screenshots T04, T07 e T09: os painéis têm dados.
- Antes da validação, corrigi três problemas da entrega do dev: (1) no cp-combinado, a consulta de problemas do Zabbix usava queryType 3 (item ID) em vez de 5 (problemas), e o painel ICMP declarava o datasource Prometheus; (2) o template Linux do Zabbix descobria /etc/hosts, /etc/hostname e /etc/resolv.conf (bind mounts do Docker) como filesystems, gerando 12 falsos 'Space is low'; adicionei {$VFS.FS.FSNAME.NOT_MATCHES} com /etc/.+ nos 4 hosts e confirmei 0 itens /etc após make down && make up (9 min 31 s, rc 0); (3) o host padrão 'Zabbix server' agora é removido em vez de desativado, porque desativado ele mantinha aberto o problema de agente indisponível.
- T08 (PARCIAL → corrigido): a regex do derived field não aceitava o espaço após ':' do JSON da API. Troquei por '"trace_id":\s*"([0-9a-f]{32})"', recarreguei os datasources (POST /api/admin/provisioning/datasources/reload) e testei a regex contra uma linha real da API: casa e extrai o trace_id.
- T06 (PARCIAL, comportamento esperado): com SLO de 99,5% e erro de 20%, a página de 14,4x precisa de cerca de 21,6 min de erro na janela de 1 h; o teste durou 15 min. O README foi reescrito com as duas medições e a conta. A detecção rápida fica com TaxaErrosAlta (60 s).
- Alertmanager: os alertas de ticket (tipo=ticket) ficam ativos por horas depois de um ensaio, então ganharam rota própria com repeat_interval de 24 h (modelo e configuração viva; amtool SUCCESS, reload 200).
- T11 (PARCIAL, pendência controlada): troquei os silêncios do validador por um único silêncio 'orquestrador' de 8 h, e a ação do Zabbix segue desativada, porque a etapa 6 (ensaio das 7 falhas) vem em seguida. Os dois serão restaurados e conferidos ao fim da etapa 6. Nenhum e-mail foi enviado durante a etapa 5.
- docs/img/grafana-combinado.png foi trocado pela captura da validação, que mostra o problema 'Loja lenta' do Zabbix ao lado das métricas do Prometheus.
