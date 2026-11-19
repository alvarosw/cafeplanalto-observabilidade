# Validação independente — etapa3

Validacao independente da Etapa 3 (Zabbix 8.0 LTS: coleta, provisionamento como codigo, cenario web, triggers, mapa, dashboard e notificacao), 2026-11-19, 00:08 a 00:43 (-03:00). Lab Containerlab cafeplanalto sobre as etapas 1 e 2 e a configuracao da etapa 3 do repositorio. Sem correcoes no repositorio e sem commit. Resultado: 13 PASSOU, 2 PARCIAL (T08, T10), 6 FALHOU (T00, T01, T09, T15, T16, T17).

Resultado: **13 PASSOU · 2 PARCIAL · 6 FALHOU** (21 testes).

Dados estruturados em `report.json`; saídas brutas em `evidencias/`.

| ID | Requisito | Descrição | Resultado | Evidência |
|---|---|---|---|---|
| T00 | I3 | Reprodutibilidade: make down e make up do zero, cronometrados, sem passos manuais | ❌ FALHOU | [evidencias/T00.txt](evidencias/T00.txt) |
| T01 | A1 (idempotencia do provisionamento) | Idempotencia: contagens via API antes e depois de make zabbix-provision | ❌ FALHOU | [evidencias/T01.txt](evidencias/T01.txt) |
| T02 | Z1 | Versao do Zabbix 8.0.x LTS e contêineres zabbix-server/web/db na LAN Gerencia | ✅ PASSOU | [evidencias/T02.txt](evidencias/T02.txt) |
| T03 | Z2 | Hosts dns, web, api, db com agente disponivel e templates vinculados | ✅ PASSOU | [evidencias/T03-hosts.png](evidencias/T03-hosts.png) |
| T04 | Z3 | SNMP disponivel em r-matriz e r-filial (v3) com LLD de interface (eth1, eth2, eth3) e eth0 ausente | ✅ PASSOU | [evidencias/T04-lld.png](evidencias/T04-lld.png) |
| T05 | Bonus SNMPv3 | Interface SNMP dos roteadores com version=3 e securitylevel authPriv | ✅ PASSOU | [evidencias/T05.txt](evidencias/T05.txt) |
| T06 | Z4 | ICMP: icmpping, icmppingloss, icmppingsec com dados e intervalo para r-matriz, r-filial, cliente-carga, sonda | ✅ PASSOU | [evidencias/T06-icmp-wan.png](evidencias/T06-icmp-wan.png) |
| T07 | Z5 | Cenario web com 2 passos, verificacao de codigo (200/201) e de conteudo (required) | ✅ PASSOU | [evidencias/T07-web.png](evidencias/T07-web.png) |
| T08 | Z6 | Triggers relevantes com severidade e dependencias entre triggers | ⚠️ PARCIAL | [evidencias/T08.txt](evidencias/T08.txt) |
| T09 | Falha 1 + Z6 (dependencias), bonus proxy | ip link set eth1 down no r-filial: problema raiz unico, mapa e historico do proxy | ❌ FALHOU | [evidencias/T09.txt](evidencias/T09.txt) |
| T10 | Falha 2 + Z6 | ip route del 172.20.20.0/24 no r-matriz: filial inacessivel com enlace ativo, sem 'Enlace WAN fora' | ⚠️ PARCIAL | [evidencias/T10.txt](evidencias/T10.txt) |
| T11 | Falha 3 | tc netem delay 300 ms e loss 5% na eth1 do r-filial: icmppingsec e perda no history | ✅ PASSOU | [evidencias/T11.txt](evidencias/T11.txt) |
| T12 | Falha 4 | docker stop db: problema PostgreSQL e Loja fora; agente do db segue disponivel; start e resolucao | ✅ PASSOU | [evidencias/T12.txt](evidencias/T12.txt) |
| T13 | Falha 5 | Caos na API (latencia 800 ms) e alerta Loja lenta em ate 120 s; desligar e resolucao | ✅ PASSOU | [evidencias/T13.txt](evidencias/T13.txt) |
| T14 | Falha 7 | docker stop dns: problema DNS (CP DNS) e Loja fora; start e resolucao | ✅ PASSOU | [evidencias/T14.txt](evidencias/T14.txt) |
| T15 | Z7 | Mapa 'Cafe Planalto - Topologia' com elementos, links, rotulos de trafego e linktriggers | ❌ FALHOU | [evidencias/T15.txt](evidencias/T15.txt) |
| T16 | Z8 | Dashboard 'Cafe Planalto - Infraestrutura' com widgets | ❌ FALHOU | [evidencias/T16-dashboards-lista.png](evidencias/T16-dashboards-lista.png) |
| T17 | Z8 (notificacao) | Midia de e-mail SMTP, midia do Admin, acao com severidade minima e recuperacao; alertas enviados | ❌ FALHOU | [evidencias/T17.txt](evidencias/T17.txt) |
| T18 | Regra de coleta | SNMP e agentes saem pela rede de dados, sem a gerencia 172.30.x | ✅ PASSOU | [evidencias/T18.txt](evidencias/T18.txt) |
| T19 | Versionamento | Arquivos zabbix/config, export, .env.example com SMTP e .env ignorado pelo Git | ✅ PASSOU | [evidencias/T19.txt](evidencias/T19.txt) |
| T20 | Regressao (I3, A1) | make test-rede 7/7; loja 200 na filial; free -m | ✅ PASSOU | [evidencias/T20.txt](evidencias/T20.txt) |

## Detalhes

### T00 — Reprodutibilidade: make down e make up do zero, cronometrados, sem passos manuais (FALHOU)

- **Requisito:** I3
- **Esperado:** make up rc 0 com provisionamento automatico concluido; 20 nos (contêineres) no ar
- **Obtido:** make down rc 0 em 3 s. make up rc 2 apos 8 min 14 s (00:08:24 a 00:16:38): falhou em zabbix-provision, dependencias: 'trigger inexistente: r-matriz: Interface eth1: link down'. make zabbix-provision manual: rc 2 com 'Host with the same name filial-local already exists'. Hosts duplicados na API e passos 6 a 8 (mapa, notificacao, dashboard) nao executados. Lab com 20 contêineres no ar.
- **Quando:** 2026-11-19T00:08:21-03:00

Entrada:

```bash
make down; make up (cronometrado); make zabbix-provision (1x, para continuar)
```

### T01 — Idempotencia: contagens via API antes e depois de make zabbix-provision (FALHOU)

- **Requisito:** A1 (idempotencia do provisionamento)
- **Esperado:** Contagens iguais antes e depois
- **Obtido:** Hosts: 20 (19 ativos), com 9 nomes duplicados (dns, web, api, db, r-matriz, r-filial, cliente-carga, sonda, filial-local). Templates 394, httptests 1, mapas 1 (apenas 'Local network'), dashboards 3, acoes 5, midias ativas 0. Triggers 4006 antes e 4044 depois (+38). make zabbix-provision falhou nas duas execucoes (rc 2, 'Host with the same name filial-local already exists').
- **Quando:** 2026-11-19T00:17:00-03:00

Entrada:

```bash
tmp/contagens.py antes; make zabbix-provision; tmp/contagens.py depois
```

### T02 — Versao do Zabbix 8.0.x LTS e contêineres zabbix-server/web/db na LAN Gerencia (PASSOU)

- **Requisito:** Z1
- **Esperado:** 8.0.x; 172.20.99.10, .11 e .12
- **Obtido:** apiinfo.version = 8.0.0. zabbix-server 172.20.99.10/24, zabbix-web 172.20.99.11/24, zabbix-db 172.20.99.12/24 (todos UP).
- **Quando:** 2026-11-19T00:10:00-03:00

Entrada:

```bash
apiinfo.version; docker exec ip -br addr show eth1 nos tres contêineres
```

### T03 — Hosts dns, web, api, db com agente disponivel e templates vinculados (PASSOU)

- **Requisito:** Z2
- **Esperado:** Agente disponivel (verde); Linux by Zabbix agent nos quatro; Nginx (web); PostgreSQL (db)
- **Obtido:** Interface agente disponivel = 1 nos quatro hosts (dns 172.20.10.10, web .20, api .21, db .22). Templates: dns e db (Linux by Zabbix agent; db tambem CP PostgreSQL by Zabbix agent 2), web (Linux + Nginx by Zabbix agent), api (Linux + CP Loja). Screenshot T03-hosts.png. Observacao: cada host aparece duplicado (T01).
- **Quando:** 2026-11-19T00:40:00-03:00

Entrada:

```bash
host.get com selectInterfaces e selectParentTemplates; screenshot Monitoramento de hosts
```

### T04 — SNMP disponivel em r-matriz e r-filial (v3) com LLD de interface (eth1, eth2, eth3) e eth0 ausente (PASSOU)

- **Requisito:** Z3
- **Esperado:** SNMP disponivel; itens in/out, erros e oper para eth1-eth3 com valores recentes; sem eth0
- **Obtido:** Interface SNMP disponivel = 1 nos dois roteadores, versao 3. Itens cp.if.in/out/err/oper[eth1|eth2|eth3] com lastclock de menos de 1 min (ex.: r-matriz eth1 in 65144, oper 1). Nenhum item eth0. Observacao: duplicidade (T01).
- **Quando:** 2026-11-19T00:40:30-03:00

Entrada:

```bash
host.get (interfaces SNMP); item.get das chaves cp.if.*; screenshot Latest data do r-matriz
```

### T05 — Interface SNMP dos roteadores com version=3 e securitylevel authPriv (PASSOU)

- **Requisito:** Bonus SNMPv3
- **Esperado:** version=3, securitylevel=2 (authPriv)
- **Obtido:** r-matriz e r-filial: details version=3, securitylevel=2 (authPriv), authprotocol=1 (SHA1), privprotocol=1 (AES128), macros {$SNMPV3_*}.
- **Quando:** 2026-11-19T00:11:00-03:00

Entrada:

```bash
hostinterface.get / host.get com details
```

### T06 — ICMP: icmpping, icmppingloss, icmppingsec com dados e intervalo para r-matriz, r-filial, cliente-carga, sonda (PASSOU)

- **Requisito:** Z4
- **Esperado:** Dados recentes para os quatro hosts; intervalo de 10 s; grafico de latencia e perda do r-filial
- **Obtido:** Os quatro hosts tem icmpping, icmppingloss e icmppingsec com delay 10 s e valores em todos os ultimos ciclos (ex.: r-filial icmppingsec 0.0001 s). Grafico salvo em T06-icmp-wan.png.
- **Quando:** 2026-11-19T00:39:00-03:00

Entrada:

```bash
item.get chaves icmp*; grafico do r-filial (chart.php)
```

### T07 — Cenario web com 2 passos, verificacao de codigo (200/201) e de conteudo (required) (PASSOU)

- **Requisito:** Z5
- **Esperado:** Passo 1 200 + 'Arabica'; passo 2 201 + 'valor_reais'; web.test.* com ultima execucao OK
- **Obtido:** Passo 1 Catalogo: status_codes 200, required 'Arabica'. Passo 2 Pedido: POST JSON, status_codes 201, required 'valor_reais'. Itens web.test.fail[Loja]=0; rspcode Catalogo=200 e Pedido=201; time ~0.004 s. Unico erro registrado (web.test.error) e historico do DNS (00:36:31). Screenshot T07-web.png.
- **Quando:** 2026-11-19T00:39:30-03:00

Entrada:

```bash
httptest.get (Loja); item.get webitems=true chave web.test; screenshot Monitoring > Web
```

### T08 — Triggers relevantes com severidade e dependencias entre triggers (PARCIAL)

- **Requisito:** Z6
- **Esperado:** WAN e host indisponivel = Alta; loja fora = Desastre; CPU = Atencao ou Media; loja lenta, Nginx, API, DNS, PostgreSQL e filial inacessivel definidos; dependencias configuradas (filhos suprimidos pela raiz)
- **Obtido:** Severidades corretas: Enlace WAN fora ALTA; Filial inacessivel ALTA; Host indisponivel (dns/web/api/db) ALTA; Loja fora DESASTRE; Loja lenta MEDIA; Nginx MEDIA; API ALTA; CP DNS ALTA; PostgreSQL ALTA; CP ICMP ALTA; SNMP filial MEDIA; Proxy ALTA; High CPU AVISO. Porem nenhuma trigger do projeto tem dependencia (selectDependencies vazio): dependencias.json nao foi aplicado.
- **Quando:** 2026-11-19T00:17:30-03:00

Entrada:

```bash
trigger.get com selectDependencies (tmp/q3.py)
```

### T09 — ip link set eth1 down no r-filial: problema raiz unico, mapa e historico do proxy (FALHOU)

- **Requisito:** Falha 1 + Z6 (dependencias), bonus proxy
- **Esperado:** Um problema raiz ativo nao suprimido ('Enlace WAN fora'); filhos suprimidos; mapa Cafe Planalto vermelho; historico do filial-local sem buraco
- **Obtido:** Deteccao: 'Enlace WAN fora' em 9 s (eth1 caiu 00:17:56; evento 00:18:05). Mas 23 problemas ativos: 'Interface eth1: link down' (LLD), 'CP ICMP: host inacessivel' para sonda, cliente-carga e r-filial (14 eventos), SNMP do r-filial e 'Proxy da filial sem comunicacao', sem supressao. Mapa exibido nas capturas e 'Local network' (nao existe o 'Cafe Planalto - Topologia' no lab). Historico do filial-local via proxy: 234 amostras, sem lacuna acima de 30 s. Restauracao 00:20:41; 'Enlace WAN fora' resolvido 00:20:45 (4 s); SNMP do r-filial resolvido 00:21:14 (33 s).
- **Quando:** 2026-11-19T00:17:56-03:00

Entrada:

```bash
docker exec r-filial ip link set eth1 down; poll problem.get 95 s; screenshots; restaurar eth1
```

### T10 — ip route del 172.20.20.0/24 no r-matriz: filial inacessivel com enlace ativo, sem 'Enlace WAN fora' (PARCIAL)

- **Requisito:** Falha 2 + Z6
- **Esperado:** Problema 'Filial inacessivel com enlace ativo' e nao 'Enlace WAN fora'; filhos suprimidos; SNMP eth1 up
- **Obtido:** Problema 'Filial inacessivel com enlace WAN ativo' em 12 s (00:23:29). 'Enlace WAN fora' nao disparou. SNMP cp.if.oper[eth1] do r-matriz = 1 (up). Porem cliente-carga, sonda e 'Proxy da filial' nao foram suprimidos (15 problemas no total), porque as dependencias nao foram aplicadas. Rota restaurada 00:24:51.
- **Quando:** 2026-11-19T00:23:17-03:00

Entrada:

```bash
docker exec r-matriz ip route del 172.20.20.0/24; poll 90 s; SNMP eth1; ip route add restaurar
```

### T11 — tc netem delay 300 ms e loss 5% na eth1 do r-filial: icmppingsec e perda no history (PASSOU)

- **Requisito:** Falha 3
- **Esperado:** icmppingsec ~0,3 s e perda > 0 em alguma amostra
- **Obtido:** icmppingsec = 0,3 s de 00:25:05 em diante (ex.: 0,30033 s). icmppingloss = 33,3% em 00:25:55 e 00:26:15. Netem removido 00:26:40; qdisc final noqueue.
- **Quando:** 2026-11-19T00:25:00-03:00

Entrada:

```bash
docker exec r-filial tc qdisc add dev eth1 root netem delay 300ms loss 5%; history icmp; tc qdisc del
```

### T12 — docker stop db: problema PostgreSQL e Loja fora; agente do db segue disponivel; start e resolucao (PASSOU)

- **Requisito:** Falha 4
- **Esperado:** PostgreSQL e Loja fora em ate 90 s; agente do db disponivel; resolucao apos start
- **Obtido:** Parada 00:26:47. 'PostgreSQL: Service is down' em 00:26:51 (4 s); 'Loja fora' em 00:27:03 (16 s); 'Loja lenta' em 00:27:33. Agente do db disponivel (zabbix[host,agent,available]=1). Start 00:28:21. PostgreSQL resolvido 00:28:31; Loja fora e Loja lenta resolvidos 00:29:01. Ficou o informativo 'Service has been restarted' (esperado pelo template).
- **Quando:** 2026-11-19T00:26:47-03:00

Entrada:

```bash
docker stop clab-cafeplanalto-db; poll 90 s; docker start; poll 150 s
```

### T13 — Caos na API (latencia 800 ms) e alerta Loja lenta em ate 120 s; desligar e resolucao (PASSOU)

- **Requisito:** Falha 5
- **Esperado:** Loja lenta em ate 120 s; resolucao apos desligar
- **Obtido:** Caos ligado 00:31:03. 'Loja lenta' em 00:32:02 (59 s). Caos desligado 00:33:08. Resolvido 00:33:31 (23 s).
- **Quando:** 2026-11-19T00:31:03-03:00

Entrada:

```bash
curl POST /admin/caos via contêiner prometheus (800 ms); poll 120 s; desligar; poll 100 s
```

### T14 — docker stop dns: problema DNS (CP DNS) e Loja fora; start e resolucao (PASSOU)

- **Requisito:** Falha 7
- **Esperado:** Problema de DNS e Loja fora em ate 90 s; resolucao apos start
- **Obtido:** Parada 00:34:59. 'CP DNS: loja.cafeplanalto.lab nao resolve' na api em 00:35:06 (7 s); 'Loja fora' em 00:35:01 (2 s). Agente do dns disponivel. Start 00:36:33. CP DNS resolvido 00:36:36 (3 s); Loja fora resolvido 00:37:01 (28 s).
- **Quando:** 2026-11-19T00:34:59-03:00

Entrada:

```bash
docker stop clab-cafeplanalto-dns; poll 90 s; docker start; poll 120 s
```

### T15 — Mapa 'Cafe Planalto - Topologia' com elementos, links, rotulos de trafego e linktriggers (FALHOU)

- **Requisito:** Z7
- **Esperado:** Mapa 'Cafe Planalto - Topologia' com elementos e links com linktriggers
- **Obtido:** O mapa nao existe na API: o unico mapa e 'Local network' (padrao). Os links nao tem linktriggers. O YAML versionado (zabbix/export/cafeplanalto.yaml e zabbix/config/3b/mapa-topologia.yaml) contem o mapa, mas o passo de importacao (6) nao rodou.
- **Quando:** 2026-11-19T00:41:00-03:00

Entrada:

```bash
map.get (busca por nome e lista completa)
```

### T16 — Dashboard 'Cafe Planalto - Infraestrutura' com widgets (FALHOU)

- **Requisito:** Z8
- **Esperado:** Dashboard global com widgets de problemas, mapa, disponibilidade, latencia, trafego, cenario web e CPU
- **Obtido:** Dashboard inexistente. Existem apenas 'Global view', 'Zabbix server health' e 'Zabbix server'. O passo 8 (dashboard.json) nao rodou. Screenshot da lista em T16-dashboards-lista.png.
- **Quando:** 2026-11-19T00:41:30-03:00

Entrada:

```bash
dashboard.get (busca e lista); screenshot da lista de dashboards
```

### T17 — Midia de e-mail SMTP, midia do Admin, acao com severidade minima e recuperacao; alertas enviados (FALHOU)

- **Requisito:** Z8 (notificacao)
- **Esperado:** Midia 'Email Cafe Planalto' ativa; Admin com destinatario; acao 'Notificar problemas Cafe Planalto' ativa; alertas com status 1
- **Obtido:** Nenhuma midia do projeto (apenas as padroes do Zabbix, todas desabilitadas: midias com status 0 = 0). Admin sem midias. Nenhuma acao do projeto (apenas as 5 padroes). alert.get vazio: nenhum e-mail gerado. O passo 7 (notificacao) nao rodou. Nao foi lido o .env; nao e possivel afirmar daqui se as variaveis SMTP estao preenchidas.
- **Quando:** 2026-11-19T00:41:45-03:00

Entrada:

```bash
mediatype.get; action.get; user.get (medias do Admin); alert.get
```

### T18 — SNMP e agentes saem pela rede de dados, sem a gerencia 172.30.x (PASSOU)

- **Requisito:** Regra de coleta
- **Esperado:** SNMP 172.20.99.10 -> 10.0.0.2 na eth1; conexoes 172.20.99.10 -> agentes 10050
- **Obtido:** SNMPv3 (usuario zabbix): 172.20.99.10.x > 10.0.0.2.161 (GetRequest, Report, scoped PDU) na eth1 do r-matriz. Agente: SYN 172.20.99.10 > 172.20.10.22.10050 (ns-db), 172.20.10.10.10050 (dns) e 172.20.10.20.10050 (web) na eth2. Nenhum trafego pela gerencia.
- **Quando:** 2026-11-19T00:41:10-03:00

Entrada:

```bash
tcpdump -c 10 udp port 161 em r-matriz eth1; tcpdump tcp port 10050 em r-matriz eth2
```

### T19 — Arquivos zabbix/config, export, .env.example com SMTP e .env ignorado pelo Git (PASSOU)

- **Requisito:** Versionamento
- **Esperado:** Arquivos existem com templates/hosts/mapa; .env.example com variaveis SMTP; .env ignorado
- **Obtido:** zabbix/config/3a e 3b com os arquivos esperados; zabbix/export/cafeplanalto.yaml com o mapa e os templates CP. .env.example lista ZBX_SMTP_* e ALERTA_EMAIL_PARA. git check-ignore: .env ignorado (.gitignore linha 5). .env nao foi lido.
- **Quando:** 2026-11-19T00:42:00-03:00

Entrada:

```bash
ls zabbix/config/**, grep export, grep .env.example, git check-ignore .env
```

### T20 — make test-rede 7/7; loja 200 na filial; free -m (PASSOU)

- **Requisito:** Regressao (I3, A1)
- **Esperado:** 7/7 OK; HTTP 200; memoria registrada
- **Obtido:** make test-rede: 7 de 7 OK ('Todos os testes passaram.'). Loja a partir do cliente-carga: HTTP 200. free -m: total 11854 MB, usado 3577, livre 1564, disponivel 8277, swap 11809 livre.
- **Quando:** 2026-11-19T00:42:30-03:00

Entrada:

```bash
make test-rede; curl loja a partir do cliente-carga; free -m
```

## Observações

- T00 (FALHOU): o make up do zero falhou em zabbix-provision (passo 5, dependencias) por 'trigger inexistente: r-matriz: Interface eth1: link down'. A trigger LLD ainda nao existia quando o passo rodou. A tentativa unica de continuidade (make zabbix-provision) falhou em 'Host with the same name filial-local already exists'. Ambas as falhas pararam o provisionamento: os passos 5 (dependencias), 6 (mapa), 7 (notificacao) e 8 (dashboard) nao foram aplicados no lab.
- T01 (FALHOU): o provisionamento nao e idempotente nesta rodada. Ha 9 hosts duplicados na API (um conjunto com IDs 10822-10829, outro com 10830-10839), e as triggers passaram de 4006 para 4044. A origem provavel e o import 3a/03-hosts.yaml retentado apos 'tentativa 1 falhou por tempo esgotado' (o import anterior pode ter sido aplicado no servidor). Os duplicados afetam a leitura de T03, T04, T05, T06 e T07 (ha sempre duas copias de cada host e item), mas nao impediram a coleta.
- T08 (PARCIAL): severidades conferem com a especificacao, mas nenhuma trigger do projeto tem dependencias. A dependencia e requisito de T09 e T10.
- T09 (FALHOU): deteccao rapida (9 s), mas sem supressao: a queda de eth1 gerou 23 problemas ativos. A tela Problems foi capturada com a falha ativa. O mapa capturado e 'Local network' (sysmapid=1), e nao 'Cafe Planalto - Topologia', que nao existe no lab.
- T10 (PARCIAL): o problema correto apareceu ('Filial inacessivel com enlace WAN ativo', 12 s) e 'Enlace WAN fora' nao disparou, mas cliente-carga, sonda e o proxy nao foram suprimidos.
- T15 e T16 (FALHOU) e T17 (FALHOU): mapa, dashboard, midia de e-mail, acao de notificacao e alertas do projeto nao existem na API, porque o provisionamento parou antes dos passos 6 a 8. O YAML versionado contem o mapa, mas o lab nao o recebeu. Nao foi lido o .env (segredos); nao e possivel afirmar daqui se as variaveis SMTP estao preenchidas.
- Bonus proxy (T09): durante a queda da WAN, o historico icmpping do filial-local (via zabbix-proxy-filial) teve 234 amostras entre 00:16:20 e 00:22:40, maior intervalo 10 s, sem lacuna acima de 30 s.
- Tempos medidos: deteccao de queda WAN 9 s (T09), rota removida 12 s (T10), DB parado 4 s para PostgreSQL e 16 s para Loja fora (T12), caos 59 s para Loja lenta (T13), DNS parado 7 s para CP DNS e 2 s para Loja fora (T14). Recuperacao: 4 s (WAN), 3 s (CP DNS), 23 s (Loja lenta), 28 s (Loja fora apos DNS), 33 s (SNMP do r-filial apos restaurar eth1).
- Problema preexistente (fora dos testes): 'Linux: Zabbix agent is not available' no host padrao 'Zabbix server' (desativado) permanece ativo desde o inicio das medicoes.
- Evidencias de T09, T10, T11 e T13: ao gerar a saida, os comandos de falha e restauracao foram reexecutados curtos, o que ja esta anotado nos arquivos. O estado final foi verificado: eth1 do r-filial up, rota 172.20.20.0/24 presente, sem netem, caos desligado, 20 contêineres no ar.
- Screenshots gerados com screenshot.js (Playwright na imagem mcp-hub-playwright:latest, Chromium chromium-1246, viewport 1600x1000). A pasta evidencias contem os PNG; T16-dashboards-lista.png mostra a lista de dashboards (o dashboard do projeto nao existe).
- gerar_report.py tambem gera report.md (saida prevista pelo roteiro).
