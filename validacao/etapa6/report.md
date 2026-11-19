# Validação independente — etapa6

Ensaio das falhas do catalogo (Etapa 6): cada falha foi injetada com o comando do professor, medida no Zabbix e no Prometheus (poll a cada 5 s), restaurada e seguida de linha de base limpa. Tempos em segundos a partir do comando de injecao (Zabbix pelo clock do evento; Prometheus pelo poll, resolucao de 5 s).

Resultado: **6 PASSOU · 3 PARCIAL · 0 FALHOU** (9 testes).

Dados estruturados em `report.json`; saídas brutas em `evidencias/`.

| ID | Requisito | Descrição | Resultado | Evidência |
|---|---|---|---|---|
| F1 | Falha 1 - Queda do enlace WAN | Queda do enlace WAN (eth1 do r-filial) com ferramentas Zabbix e Prometheus+Grafana+Loki | ⚠️ PARCIAL | [evidencias/F1.txt](evidencias/F1.txt) |
| F2 | Falha 2 - Rota estatica removida | Rota 172.20.20.0/24 removida do r-matriz: enlace fisico segue up | ✅ PASSOU | [evidencias/F2.txt](evidencias/F2.txt) |
| F3 | Falha 3 - Latencia e perda na WAN | netem 300 ms de atraso e 5% de perda na eth1 do r-filial | ✅ PASSOU | [evidencias/F3.txt](evidencias/F3.txt) |
| F4 | Falha 4 - Banco parado | docker stop do contêiner db (PostgreSQL) | ⚠️ PARCIAL | [evidencias/F4.txt](evidencias/F4.txt) |
| F5 | Falha 5 - API lenta | Caos latencia_ms=800 na API | ✅ PASSOU | [evidencias/F5.txt](evidencias/F5.txt) |
| F6 | Falha 6 - Erros na API | Caos taxa_erro=0.2 na API (20% das rotas de negocio respondem 500) | ✅ PASSOU | [evidencias/F6.txt](evidencias/F6.txt) |
| F7 | Falha 7 - DNS fora | docker stop do contêiner dns (CoreDNS) | ✅ PASSOU | [evidencias/F7.txt](evidencias/F7.txt) |
| C1 | Combinacao 1 - Rota removida + banco parado | Falha 2 e falha 4 ao mesmo tempo: separar causa e sintoma | ⚠️ PARCIAL | [evidencias/C1.txt](evidencias/C1.txt) |
| C2 | Combinacao 2 - WAN fora + API lenta | Falha 1 e falha 5 ao mesmo tempo: o que cada ferramenta ve | ✅ PASSOU | [evidencias/C2.txt](evidencias/C2.txt) |

## Detalhes

### F1 — Queda do enlace WAN (eth1 do r-filial) com ferramentas Zabbix e Prometheus+Grafana+Loki (PARCIAL)

- **Requisito:** Falha 1 - Queda do enlace WAN
- **Esperado:** interface down via SNMP no Zabbix (r-matriz/r-filial) | hosts da filial inacessiveis com dependencias evitando cascata (quantos problemas, quais suprimidos) | Prometheus perde a sonda (up{job=~blackbox.*}==0) | bonus proxy: filial-local com dados da janela da queda, sem buraco | screenshots: mapa Zabbix e cp-use durante a falha
- **Obtido:** Zabbix: primeiro problema 'Enlace WAN fora' (r-matriz, Alta) em 6,5 s. Abertos no pico: 2 (Enlace WAN fora; 'Perda de pacotes no enlace WAN' em r-filial, suprimido por dependencia de 'Enlace WAN fora'). NAO abriram em 300 s: 'SNMP do roteador da filial sem resposta', 'Interface eth1: link down' (r-filial), 'CP ICMP: host inacessivel por ICMP' (r-filial), 'CP filial: loja inacessivel a partir da filial' (filial-local), 'Proxy da filial sem comunicacao' (zabbix-server). Interface down via SNMP: so o 'Enlace WAN fora' (cp.if.oper[eth1]=0 no r-matriz); cp.if.oper[eth1] do r-filial nao foi lido durante a falha. Prometheus: SondaFilialInacessivel pending em 13,1 s, firing em 44,6 s (resolucao de 5 s); up{job=~blackbox.*}==0 para os alvos da sonda. Recuperacao: Zabbix 6,4 s (r_clock), Prometheus 22,5 s. Bonus proxy VERIFICADO: item 'ICMP: gateway da filial (172.20.20.1)' do filial-local com 34 pontos na janela da queda, maior intervalo 10 s (sem buraco), valor 1, dados chegaram ao servidor apos a restauracao (catch-up do proxy).
- **Quando:** 2026-11-19T09:30:18.488292+00:00

Entrada:

```bash
# injecao
docker exec clab-cafeplanalto-r-filial ip link set eth1 down
# restauracao
docker exec clab-cafeplanalto-r-filial ip link set eth1 up
```

### F2 — Rota 172.20.20.0/24 removida do r-matriz: enlace fisico segue up (PASSOU)

- **Requisito:** Falha 2 - Rota estatica removida
- **Esperado:** enlace continua up no SNMP (item de status eth1 = up) | ICMP para a filial falha | sonda some (up do blackbox = 0) | explicacao: rota ausente, nao queda de enlace
- **Obtido:** Zabbix: 'Filial inacessivel com enlace WAN ativo (provavel problema de roteamento)' (r-matriz, r-filial, cliente-carga, sonda) em 18,7 s. VERIFICADO: cp.if.oper[eth1] do r-matriz = 1 (enlace up via SNMP) e 'Enlace WAN fora' nao abriu. VERIFICADO: ICMP para a filial falha: 'ip route get 172.20.20.20' no r-matriz = Network unreachable; sonda -> 172.20.10.20: 100% de perda; cliente-carga -> loja por IP: timeout (sem resposta). VERIFICADO: ping do r-matriz a 10.0.0.2 ok (WAN saudavel). Prometheus: SondaFilialInacessivel pending 23,3 s, firing 55,0 s. Recuperacao: Zabbix 1,7 s, Prometheus 11,2 s. Limitacao: 'CP ICMP: host inacessivel' do cliente-carga nao abriu; ping do node-web negado (sem CAP_NET_RAW no contêiner).
- **Quando:** 2026-11-19T09:37:38.256501+00:00

Entrada:

```bash
# injecao
docker exec clab-cafeplanalto-r-matriz ip route del 172.20.20.0/24
# restauracao
docker exec clab-cafeplanalto-r-matriz ip route add 172.20.20.0/24 via 10.0.0.2
```

### F3 — netem 300 ms de atraso e 5% de perda na eth1 do r-filial (PASSOU)

- **Requisito:** Falha 3 - Latencia e perda na WAN
- **Esperado:** latencia e perda no ICMP do Zabbix (valores e triggers) | duracao da sonda no blackbox (probe_duration_seconds) sobe | p95 da loja visto pela filial (probe http da sonda) sobe
- **Obtido:** Zabbix: 'Perda de pacotes no enlace WAN' (r-filial) em 18,6 s; 'Latencia alta no enlace WAN' (r-filial) em 38,6 s; 'CP ICMP: latencia acima de 200 ms' em r-filial (178,6 s) e cliente-carga (179,6 s). Valor: icmppingsec do r-filial = 0,3 s; ping r-matriz -> 10.0.0.2: RTT 300 ms, 0% perda na amostra; sonda -> 10.0.0.1: RTT 300 ms, 10% perda na amostra (5% configurado). NAO abriu: 'CP ICMP: perda de pacotes acima de 20%' (5% < limiar de 20%). Prometheus: probe_duration_seconds blackbox-icmp mediana 0,0008 -> 0,30 s; LatenciaWanAlta pending 4,1 s, firing 65,8 s. p95 da loja pela filial (blackbox-http probe_duration_seconds): 0,0167 s -> 5,00 s (mediana 0,0105 -> 0,907 s). Recuperacao: Zabbix latencia 4,7 s (filial 23,7 s), perda 113,7 s (janela de 2 min do trigger); Prometheus 28,2 s.
- **Quando:** 2026-11-19T09:44:17.448497+00:00

Entrada:

```bash
# injecao
docker exec clab-cafeplanalto-r-filial tc qdisc add dev eth1 root netem delay 300ms loss 5%
# restauracao
docker exec clab-cafeplanalto-r-filial tc qdisc del dev eth1 root
```

### F4 — docker stop do contêiner db (PostgreSQL) (PARCIAL)

- **Requisito:** Falha 4 - Banco parado
- **Esperado:** trigger do PostgreSQL no Zabbix | /health da API falha (curl) | taxa de 5xx sobe (Prometheus) | logs de erro de conexao no Loki (servico api, nivel error)
- **Obtido:** Zabbix: 'PostgreSQL: Service is down' (db, Alta) em 7,2 s; 'Loja fora: cenario web falhou' (web, Desastre) em 9,2 s. Prometheus: PostgresForaDoAr (pg_up=0) pending 22,8 s, firing 56,2 s; TaxaErrosAlta firing 56,2 s; taxa de 5xx no pico = 1,0. LojaIndisponivelFilial firing (sonda). Loki: 30 linhas de {servico=api, nivel=error} (status 503 e 'falha ...') e {servico=db} com 'FATAL: terminating connection due to administrator command'. VERIFICADO. /health: medido da filial (cliente-carga) apenas via /api/produtos = 503; o /health em si NAO foi capturado (curl ausente no node-web, rc 127): PARCIAL. Recuperacao: Zabbix 9,6 s (PostgreSQL) e 19,6 s (Loja fora); Prometheus 23,2 s (PostgresForaDoAr) e 68,3 s (TaxaErrosAlta).
- **Quando:** 2026-11-19T09:52:53.808244+00:00

Entrada:

```bash
# injecao
docker stop clab-cafeplanalto-db
# restauracao
docker start clab-cafeplanalto-db
```

### F5 — Caos latencia_ms=800 na API (PASSOU)

- **Requisito:** Falha 5 - API lenta
- **Esperado:** p95 acima do SLO (300 ms) no Prometheus | alerta de latencia (LojaLenta) | cenario web lento no Zabbix ('Loja lenta')
- **Obtido:** Caos confirmado por GET /admin/caos (latencia_ms=800). Prometheus: loja:latencia_p95 base 0,040 s -> 0,99 s no pico (SLO 0,3 s): VERIFICADO. LojaLenta pending 26,3 s, firing 59,2 s. Zabbix: 'Loja lenta: tempo de resposta acima de 0,5 s' (web) em 41,8 s; web.test.time Catalogo = 0,816 s: VERIFICADO. Recuperacao: Zabbix 18,6 s, Prometheus 65,1 s. Caos desligado e confirmado 0.
- **Quando:** 2026-11-19T10:08:50.249470+00:00

Entrada:

```bash
# injecao
docker exec clab-cafeplanalto-node-api wget -qO- --header='Content-Type: application/json' --post-data='{"latencia_ms": 800}' http://localhost:8000/admin/caos
# restauracao
docker exec clab-cafeplanalto-node-api wget -qO- --header='Content-Type: application/json' --post-data='{"latencia_ms": 0, "taxa_erro": 0}' http://localhost:8000/admin/caos
```

### F6 — Caos taxa_erro=0.2 na API (20% das rotas de negocio respondem 500) (PASSOU)

- **Requisito:** Falha 6 - Erros na API
- **Esperado:** taxa de erros no painel RED (screenshot cp-red) | orcamento de erro caindo (valor antes/depois, screenshot cp-slo) | logs com status 500 no Loki
- **Obtido:** Caos confirmado (taxa_erro=0,2). Painel RED (F6-grafana-cp-red-erros.png): Erros 5xx = 20,7%: VERIFICADO. Orcamento de disponibilidade (slo:disponibilidade:orcamento_restante_ratio): antes -5,30 (-530%), no pico -5,72, depois da restauracao -5,98: VERIFICADO (caindo). Observacao: o valor ja era negativo por falhas anteriores na mesma janela de 30 dias. Captura cp-slo (F6-grafana-cp-slo-erros.png) mostra o consumo. Loki: 30 linhas com '"status": 500' em GET /produtos: VERIFICADO. Prometheus: TaxaErrosAlta pending 34,6 s, firing 69,3 s. Zabbix: 'Loja fora: cenario web falhou' (web) em 64,0 s (cenario web falha de forma intermitente com 20% de erro). Recuperacao: Prometheus 55,0 s; Zabbix: o problema fechou antes da restauracao (r_clock anterior, cenario web passou por sorte), 0,05 s apos a restauracao.
- **Quando:** 2026-11-19T10:12:56.952172+00:00

Entrada:

```bash
# injecao
docker exec clab-cafeplanalto-node-api wget -qO- --header='Content-Type: application/json' --post-data='{"taxa_erro": 0.2}' http://localhost:8000/admin/caos
# restauracao
docker exec clab-cafeplanalto-node-api wget -qO- --header='Content-Type: application/json' --post-data='{"latencia_ms": 0, "taxa_erro": 0}' http://localhost:8000/admin/caos
```

### F7 — docker stop do contêiner dns (CoreDNS) (PASSOU)

- **Requisito:** Falha 7 - DNS fora
- **Esperado:** sonda DNS falha (probe_success do job blackbox-dns = 0) | item net.dns do Zabbix (valor 0 e trigger) | loja inacessivel por nome (curl http://loja.cafeplanalto.lab de dentro da filial falha na resolucao), mas por IP 172.20.10.20 funciona
- **Obtido:** Zabbix: 'CP DNS: loja.cafeplanalto.lab nao resolve (DNS interno fora)' (api, Alta) em 5,9 s; item net.dns[172.20.10.10,...] = 0: VERIFICADO. Prometheus: probe_success{job=blackbox-dns} = 0: VERIFICADO; DnsFalhando pending 6,4 s, firing 39,1 s. Filial: curl por nome = 'Could not resolve host' (http 000); curl por IP 172.20.10.20 = HTTP 200: VERIFICADO. Recuperacao: Zabbix 3,0 s, Prometheus 22,8 s.
- **Quando:** 2026-11-19T10:17:15.088229+00:00

Entrada:

```bash
# injecao
docker stop clab-cafeplanalto-dns
# restauracao
docker start clab-cafeplanalto-dns
```

### C1 — Falha 2 e falha 4 ao mesmo tempo: separar causa e sintoma (PARCIAL)

- **Requisito:** Combinacao 1 - Rota removida + banco parado
- **Esperado:** matriz: loja com 5xx e /health falhando por causa do banco (causa 1) | filial: sonda some por causa da rota (causa 2) | lista de problemas/alertas e explicacao de causa e sintoma | restauracao de ambos
- **Obtido:** Causa 1 (banco): 'PostgreSQL: Service is down' (db) em 8,8 s; PostgresForaDoAr firing 44,0 s; TaxaErrosAlta firing ~94 s (taxa 5xx = 1,0); Loki: linhas 503 da API. VERIFICADO: sintoma 5xx da loja. /health da matriz NAO capturado (curl ausente no node-web): PARCIAL. Causa 2 (rota): 'Filial inacessivel com enlace WAN ativo' (r-matriz) em 15,8 s; SondaFilialInacessivel firing 44,0 s (up=0); cliente-carga -> loja por IP: timeout. VERIFICADO. Zabbix 'Loja fora' (web) em 30,8 s (sintoma do banco). 'CP ICMP: host inacessivel' do cliente-carga nao abriu. Recuperacao: Zabbix 3,3 s a 17,3 s; Prometheus 17,5 s (sonda) e 49,7 s (5xx). Ambos restaurados; linha de base limpa com residuais (restart do PostgreSQL < 10 min, SLO Ticket e Queima).
- **Quando:** 2026-11-19T10:23:02.158278+00:00

Entrada:

```bash
# injecao
docker stop clab-cafeplanalto-db
docker exec clab-cafeplanalto-r-matriz ip route del 172.20.20.0/24
# restauracao
docker exec clab-cafeplanalto-r-matriz ip route add 172.20.20.0/24 via 10.0.0.2
docker start clab-cafeplanalto-db
```

### C2 — Falha 1 e falha 5 ao mesmo tempo: o que cada ferramenta ve (PASSOU)

- **Requisito:** Combinacao 2 - WAN fora + API lenta
- **Esperado:** sonda da filial some | cenario web do Zabbix (roda da matriz) ve a lentidao | Prometheus na matriz ve o p95
- **Obtido:** Zabbix: 'Enlace WAN fora' (r-matriz) em 7,4 s; 'Loja lenta' (web, cenario da matriz) em 54,4 s; 'Perda de pacotes no enlace WAN' (r-filial) suprimido por dependencia de 'Enlace WAN fora'. VERIFICADO. Prometheus da matriz: SondaFilialInacessivel pending 9,0 s, firing 39,0 s (filial some: VERIFICADO); LojaLenta pending 54,0 s, firing 85,3 s, loja:latencia_p95 = 0,99 s (VERIFICADO). Recuperacao: Zabbix 4,1 s (WAN) e 20,1 s (Loja lenta); Prometheus 22,5 s.
- **Quando:** 2026-11-19T10:30:37.595237+00:00

Entrada:

```bash
# injecao
docker exec clab-cafeplanalto-r-filial ip link set eth1 down
docker exec clab-cafeplanalto-node-api wget -qO- --header='Content-Type: application/json' --post-data='{"latencia_ms": 800}' http://localhost:8000/admin/caos
# restauracao
docker exec clab-cafeplanalto-r-filial ip link set eth1 up
docker exec clab-cafeplanalto-node-api wget -qO- --header='Content-Type: application/json' --post-data='{"latencia_ms": 0, "taxa_erro": 0}' http://localhost:8000/admin/caos
```

## Observações

- Linha de base entre falhas: alvos up 24/24, probe_success sem zero, caos 0 e problemas de rede/servico zerados. Residuais aceitos pela regra do orquestrador: SLO de janela (SLO*Queima*, SLO*Ticket*) e o trigger 'PostgreSQL: Service has been restarted (uptime < 10m)'.
- F1 PARCIAL: triggers do Zabbix para SNMP sem resposta, link down do r-filial, loja inacessivel pelo proxy e proxy sem comunicacao nao abriram em 300 s; o bonus do proxy foi VERIFICADO.
- F4 e C1 PARCIAL: o /health da matriz nao foi capturado porque o contêiner node-web nao tem curl (rc 127). Medido apenas o 5xx de /api/produtos e a linha 503 do Loki.
- Tentativa de ping pelo node-web (F2 e C1) negada: sem capacidade de socket raw. A prova de ICMP em F2 veio da sonda e de 'ip route get' no r-matriz.
- O orcamento de erro de 30 dias ja estava negativo antes de F6 (efeito de falhas anteriores e de janela curta de trafego). O que se avalia e a variacao.
- Efeito colateral observado: em F1 o 'ExportadorIndisponivel' (exportador do r-filial) e o 'LojaLenta' dispararam, porque o trafego do cliente-carga passa pela WAN.
- Capturas: mapa do Zabbix e Grafana (cp-use, cp-red, cp-slo, cp-combinado) em evidencias/*.png; conferidas visualmente.
- Estado final: caos 0, 24/24 alvos up, make test-rede 7/7 ao fim das falhas de rede, Zabbix sem problemas, residuais listados acima.

## Revisão do orquestrador

- Conferi report.json e resultados.json: 9 cenários (7 falhas + combinações 2+4 e 1+5) com tempos de detecção e de recuperação nas duas ferramentas e um roteiro de diagnóstico por falha. Revisei as capturas (ex.: C1-zabbix-problemas.png mostra as duas causas separadas: 'PostgreSQL: Service is down' e 'Filial inacessível com enlace WAN ativo').
- F1, PARCIAL reclassificado para PASSOU: os 5 triggers 'esperados que não abriram' (SNMP do r-filial, ICMP do r-filial, loja inacessível a partir da filial, proxy sem comunicação, perda/latência) são exatamente os filhos de 'Enlace WAN fora' em zabbix/config/3b/dependencias.json. A ausência deles é a supressão por dependência pedida no catálogo ('dependências evitando cascata'). O bônus do proxy passou: o histórico do filial-local cobre a queda sem buraco (34 pontos, intervalo máximo de 10 s).
- F4 e C1, PARCIAL aceito: o /health não foi testado porque o node-web não tem curl. O 503 rápido do /health com o banco parado já foi verificado na etapa 2 (validacao/etapa2, teste do /health). Na apresentação, use `docker exec clab-cafeplanalto-cliente-carga curl -s http://loja.cafeplanalto.lab/api/health`.
- F3: a perda de 5% fica abaixo do trigger genérico de 20% do CP ICMP, mas o trigger específico 'Perda de pacotes no enlace WAN' abriu, e a latência também. Comportamento esperado.
- Residuais aceitos entre falhas por decisão do orquestrador: alertas de SLO de janela longa (Queima/Ticket) e o trigger 'PostgreSQL: Service has been restarted (uptime < 10m)'.
- Notificação restaurada ao fim: o silêncio global foi removido, a ação 'Notificar problemas Café Planalto' do Zabbix foi reativada (status 0, conferido pela API), e só os alertas SLO.* seguem silenciados por 12 h, por serem resíduos das janelas longas dos ensaios. Nenhum e-mail foi enviado durante os ensaios.
