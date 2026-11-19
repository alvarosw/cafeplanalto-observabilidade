# Validação independente — etapa3

Validacao independente (rodada 2) da Etapa 3 (Zabbix 8.0 LTS), 2026-11-19, 01:17 a 01:44 (-03:00). Repositorio sem alteracoes e sem commit; execucao completa de T00 a T20 do zero (make down + make up cronometrados), sem passo manual. Resultado: 17 PASSOU, 4 PARCIAL (T09, T15, T17, T19), 0 FALHOU. Estado final: lab no ar, sem falhas injetadas, sem caos, sem netem, rota restaurada.

Resultado: **17 PASSOU · 4 PARCIAL · 0 FALHOU** (21 testes).

Dados estruturados em `report.json`; saídas brutas em `evidencias/`.

| ID | Requisito | Descrição | Resultado | Evidência |
|---|---|---|---|---|
| T00 | I3 | make down e make up do zero cronometrados | ✅ PASSOU | [evidencias/T00.txt](evidencias/T00.txt) |
| T01 | Idempotencia | Segundo make zabbix-provision sem diferenca de objetos; zero hosts duplicados | ✅ PASSOU | [evidencias/T01.txt](evidencias/T01.txt) |
| T02 | Z1 | Versao Zabbix 8.0.x e IPs da gerencia | ✅ PASSOU | [evidencias/T02.txt](evidencias/T02.txt) |
| T03 | Z2 | Agente disponivel e templates em dns, web, api e db | ✅ PASSOU | [evidencias/T03.txt](evidencias/T03.txt) |
| T04 | Z3 | SNMP v3 nos roteadores; LLD eth1..eth3 com trafego, erros e oper; sem eth0 | ✅ PASSOU | [evidencias/T04.txt](evidencias/T04.txt) |
| T05 | Bonus | SNMPv3 authPriv nas interfaces dos roteadores | ✅ PASSOU | [evidencias/T05.txt](evidencias/T05.txt) |
| T06 | Z4 | ICMP em r-matriz, r-filial, cliente-carga e sonda; grafico latencia/perda do r-filial | ✅ PASSOU | [evidencias/T06.txt](evidencias/T06.txt) |
| T07 | Z5 | Cenario web 2 passos com codigos 200/201 e required strings; ultimas execucoes OK | ✅ PASSOU | [evidencias/T07.txt](evidencias/T07.txt) |
| T08 | Z6 | Triggers com severidades corretas e dependencias aplicadas | ✅ PASSOU | [evidencias/T08.txt](evidencias/T08.txt) |
| T09 | Falha1 | Queda da eth1 do r-filial: 1 problema raiz, dependentes suprimidos, mapa e Problems com a falha | ⚠️ PARCIAL | [evidencias/T09.txt](evidencias/T09.txt) |
| T10 | Falha2 | Rota removida no r-matriz: raiz 'Filial inacessivel com enlace WAN ativo', nao 'Enlace WAN fora' | ✅ PASSOU | [evidencias/T10.txt](evidencias/T10.txt) |
| T11 | Falha3 | Netem 300 ms / 5 % na eth1 do r-filial; latencia medida ~0,3 s; remocao | ✅ PASSOU | [evidencias/T11.txt](evidencias/T11.txt) |
| T12 | Falha4 | docker stop db: PostgreSQL e Loja fora em ate 90 s; agente do db disponivel; start e resolucao | ✅ PASSOU | [evidencias/T12.txt](evidencias/T12.txt) |
| T13 | Falha5 | Caos latencia_ms=800: Loja lenta em ate 120 s; desligar e resolver | ✅ PASSOU | [evidencias/T13.txt](evidencias/T13.txt) |
| T14 | Falha7 | docker stop dns: problema DNS; start e resolucao | ✅ PASSOU | [evidencias/T14.txt](evidencias/T14.txt) |
| T15 | Z7 | Mapa com elementos, links com rotulos de trafego e linktriggers | ⚠️ PARCIAL | [evidencias/T15.txt](evidencias/T15.txt) |
| T16 | Z8 | Dashboard Café Planalto - Infraestrutura com widgets e tela | ✅ PASSOU | [evidencias/T16.txt](evidencias/T16.txt) |
| T17 | Z8-notif | Midia SMTP ativa (sem senha), midia do Admin, acao ativa com severidade minima e recuperacao; alertas com status 1 | ⚠️ PARCIAL | [evidencias/T17.txt](evidencias/T17.txt) |
| T18 | Regra-coleta | SNMP de 172.20.99.10 para 10.0.0.2 pela WAN; agentes recebem de 172.20.99.10 | ✅ PASSOU | [evidencias/T18.txt](evidencias/T18.txt) |
| T19 | Versionamento | zabbix/config, export, .env.example com SMTP, .env ignorado pelo git | ⚠️ PARCIAL | [evidencias/T19.txt](evidencias/T19.txt) |
| T20 | Regressao | make test-rede 7/7; loja 200 pela filial; memoria | ✅ PASSOU | [evidencias/T20.txt](evidencias/T20.txt) |

## Detalhes

### T00 — make down e make up do zero cronometrados (PASSOU)

- **Requisito:** I3
- **Esperado:** rc do make up = 0; log com passos de mapa, notificacao e dashboard
- **Obtido:** make down 3 s; make up 147 s, rc_up=0; log: importado mapa-topologia.yaml; midia Email Café Planalto configurada; acao criada; dashboard criado; [ok] provisionamento concluido
- **Quando:** 2026-11-19T01:24:23-03:00

Entrada:

```bash
make down; make up (sem passo manual)
```

### T01 — Segundo make zabbix-provision sem diferenca de objetos; zero hosts duplicados (PASSOU)

- **Requisito:** Idempotencia
- **Esperado:** contagens iguais; hosts duplicados = {}
- **Obtido:** antes e depois: hosts 11, templates 394, httptests 1, maps 2, dashboards 4, actions 6, mediatypes 41, triggers flags0 3771 (deps 996), flags4 109 (deps 48); diff vazio; hosts duplicados {}; provisionamento rc 0 em 11 s
- **Quando:** 2026-11-19T01:24:23-03:00

Entrada:

```bash
contar via API (tmp/contar.py); make zabbix-provision; contar de novo; diff
```

### T02 — Versao Zabbix 8.0.x e IPs da gerencia (PASSOU)

- **Requisito:** Z1
- **Esperado:** versao 8.0.x; 172.20.99.10, 172.20.99.11, 172.20.99.12
- **Obtido:** apiinfo.version 8.0.0; zabbix_server 8.0.0; eth1 zabbix-server 172.20.99.10/24, zabbix-web 172.20.99.11/24, zabbix-db 172.20.99.12/24
- **Quando:** 2026-11-19T01:24:37-03:00

Entrada:

```bash
apiinfo.version; ip addr dos containeres zabbix-server/web/db
```

### T03 — Agente disponivel e templates em dns, web, api e db (PASSOU)

- **Requisito:** Z2
- **Esperado:** 4 hosts com agente ZBX disponivel; Linux by Zabbix agent; Nginx em web; PostgreSQL em db
- **Obtido:** available=1 nos 4 hosts (porta 10050); templates: dns/web/api/db=Linux by Zabbix agent; web=+Nginx by Zabbix agent; api=+CP Loja; db=+CP PostgreSQL by Zabbix agent 2. Screenshot: lista de hosts com 11 hosts, sem duplicados; db com 1 problema ativo
- **Quando:** 2026-11-19T01:24:53-03:00

Entrada:

```bash
host.get filtro dns/web/api/db + screenshot hosts
```

### T04 — SNMP v3 nos roteadores; LLD eth1..eth3 com trafego, erros e oper; sem eth0 (PASSOU)

- **Requisito:** Z3
- **Esperado:** SNMP disponivel (available=1) em r-matriz e r-filial; r-matriz tem eth1..eth3 (bits in/out, erros in/out, oper); r-filial tem eth1 e eth2 (sem eth3 na topologia); nenhum item com eth0
- **Obtido:** available=1 nos dois; r-matriz: 15 itens Interface eth1/eth2/eth3 com valores (oper=1); r-filial: cp.if.oper eth1=1 e eth2=1; eth0: 0 itens
- **Quando:** 2026-11-19T01:26:09-03:00

Entrada:

```bash
host.get interfaces; item.get cp.if.*; item.get eth0; Latest data r-matriz
```

### T05 — SNMPv3 authPriv nas interfaces dos roteadores (PASSOU)

- **Requisito:** Bonus
- **Esperado:** version=3 e securitylevel=2 (authPriv) em r-matriz e r-filial
- **Obtido:** version 3 em 2 de 2 interfaces; securitylevel 2 (authPriv); SHA (authprotocol 1) e AES (privprotocol 1)
- **Quando:** 2026-11-19T01:26:09-03:00

Entrada:

```bash
host.get selectInterfaces details
```

### T06 — ICMP em r-matriz, r-filial, cliente-carga e sonda; grafico latencia/perda do r-filial (PASSOU)

- **Requisito:** Z4
- **Esperado:** icmpping=1, perda 0%, latencia em segundos nos 4 hosts; grafico do r-filial
- **Obtido:** icmpping=1 e icmppingloss=0 nos 4 hosts; icmppingsec ~0,00013 s (0,13 ms) em r-filial; grafico latencia+perda do r-filial renderizado (last 0,13 ms, perda 0 %). Ressalva: o grafico e ad-hoc (sem grafico salvo no lab)
- **Quando:** 2026-11-19T01:26:34-03:00

Entrada:

```bash
item.get icmp*; history.php showgraph itens 72589 e 72588
```

### T07 — Cenario web 2 passos com codigos 200/201 e required strings; ultimas execucoes OK (PASSOU)

- **Requisito:** Z5
- **Esperado:** Loja com 2 passos: Catalogo 200 + Arabica; Pedido 201 + valor_reais; falha 0 nas ultimas execucoes
- **Obtido:** httptest Loja (2 passos): Catalogo status 200 required Arabica; Pedido POST status 201 required valor_reais; ultimas 5 execucoes: fail=0, rspcode 200 e 201; tela Web monitoring: Loja OK
- **Quando:** 2026-11-19T01:27:00-03:00

Entrada:

```bash
httptest.get Loja; item.get webitems; history.get fail/rspcode; Web monitoring screenshot
```

### T08 — Triggers com severidades corretas e dependencias aplicadas (PASSOU)

- **Requisito:** Z6
- **Esperado:** severidades conforme Z6; dependencias: WAN fora como raiz; proxy e filial suprimidos
- **Obtido:** severidades conferem com a tabela do README; dependencias: r-filial ICMP/SNMP/loja-filial/latencia -> Enlace WAN fora; proxy -> Enlace WAN fora e Filial inacessivel; cliente-carga/sonda -> Filial inacessivel; agente indisponivel -> Host indisponivel; 996 dependencias em flags 0 (834 triggers)
- **Quando:** 2026-11-19T01:27:10-03:00

Entrada:

```bash
trigger.get (flags 0) com priority e selectDependencies
```

### T09 — Queda da eth1 do r-filial: 1 problema raiz, dependentes suprimidos, mapa e Problems com a falha (PARCIAL)

- **Requisito:** Falha1
- **Esperado:** Enlace WAN fora detectado em <=60 s; exatamente 1 problema nao suprimido em 90 s; dependentes sem problema; resolucao apos restauracao
- **Obtido:** Detectado em 8,7 s; em 90 s: 1 problema nao suprimido (Enlace WAN fora, eventid 6); durante a falha, event.get listou so 6, 7, 8 (sem dependentes). Ressalva: apos a restauracao surgiram eventos de dependentes criados depois do WAN voltar: 'CP filial: loja inacessivel' (eventid 10, clock 495, criado apos o 9) e 'SNMP do roteador da filial sem resposta' (eventid 11, clock 589), resolvidos em 585 e 599. Resolucao do WAN 6,6 s apos a restauracao. Bonus proxy: icmpping filial-local com 25 amostras, maior lacuna 10 s. Mapa 'Café Planalto - Topologia' (sysmapid 2) mostra r-matriz vermelho e rotulo 'Enlace WAN fora' durante a falha
- **Quando:** 2026-11-19T01:30:59-03:00

Entrada:

```bash
docker exec r-filial ip link set eth1 down; poll 90 s; event.get; screenshots Problems e mapa; ip link set eth1 up; poll resolucao
```

### T10 — Rota removida no r-matriz: raiz 'Filial inacessivel com enlace WAN ativo', nao 'Enlace WAN fora' (PASSOU)

- **Requisito:** Falha2
- **Esperado:** Em ate 90 s: problema raiz 'Filial inacessivel com enlace WAN ativo' e nenhum 'Enlace WAN fora'; eth1 up no SNMP; rota restaurada
- **Obtido:** Raiz detectada em 17,0 s; 1 problema nao suprimido em 90 s (eventid 14, 'Filial inacessivel com enlace WAN ativo'); event.get desde T0: so o evento 14 (sem Enlace WAN fora, sem dependentes); cp.if.oper[eth1] do r-matriz = 1; rota restaurada e problema resolvido em 4,5 s
- **Quando:** 2026-11-19T01:32:56-03:00

Entrada:

```bash
docker exec r-matriz ip route del 172.20.20.0/24; poll 90 s; event.get; SNMP eth1; ip route add restaurado
```

### T11 — Netem 300 ms / 5 % na eth1 do r-filial; latencia medida ~0,3 s; remocao (PASSOU)

- **Requisito:** Falha3
- **Esperado:** icmppingsec do r-filial ~0,3 s durante a injecao; netem removido
- **Obtido:** history icmppingsec (72589) na janela: 8 amostras, todas 0,300 a 0,301 s; qdisc restaurada para noqueue. Observacao: a trigger 'latencia acima de 200 ms' usa min(/r-filial/icmppingsec,3m)>0.2, logo so dispara apos 3 min; nao disparou nos 90 s do teste (esperado pelo desenho)
- **Quando:** 2026-11-19T01:34:56-03:00

Entrada:

```bash
tc qdisc add netem delay 300ms loss 5% (r-filial eth1); 90 s; history icmppingsec; tc qdisc del
```

### T12 — docker stop db: PostgreSQL e Loja fora em ate 90 s; agente do db disponivel; start e resolucao (PASSOU)

- **Requisito:** Falha4
- **Esperado:** PostgreSQL: Service is down e Loja fora em ate 90 s; agente do db available; resolvidos apos start
- **Obtido:** PostgreSQL: Service is down em 4,8 s; Loja fora em 6,9 s; agente db available=1 durante a falha; apos docker start, PG down e Loja fora resolvidos em 34,1 s (restante: PostgreSQL restarted, informativo, esperado pelo template)
- **Quando:** 2026-11-19T01:37:09-03:00

Entrada:

```bash
docker stop clab-cafeplanalto-db; poll 90 s; host.get db; docker start; poll resolucao
```

### T13 — Caos latencia_ms=800: Loja lenta em ate 120 s; desligar e resolver (PASSOU)

- **Requisito:** Falha5
- **Esperado:** Loja lenta detectada em <=120 s; resolvida apos desligar
- **Obtido:** Loja lenta detectada em 49,0 s (poll 120 s, 1 problema nao suprimido); caos desligado (latencia_ms=0, taxa_erro=0.0); resolvido em 17,4 s
- **Quando:** 2026-11-19T01:39:39-03:00

Entrada:

```bash
POST /admin/caos latencia_ms=800 via prometheus; poll 120 s; POST latencia_ms=0; poll
```

### T14 — docker stop dns: problema DNS; start e resolucao (PASSOU)

- **Requisito:** Falha7
- **Esperado:** problema DNS (CP DNS) detectado em ate 90 s; resolvido apos start
- **Obtido:** 'CP DNS: loja.cafeplanalto.lab nao resolve' detectado em 13,1 s (1 problema, mais 'Loja fora' esperado); resolvido em 13,3 s apos docker start
- **Quando:** 2026-11-19T01:41:29-03:00

Entrada:

```bash
docker stop clab-cafeplanalto-dns; poll 90 s; docker start; poll resolucao
```

### T15 — Mapa com elementos, links com rotulos de trafego e linktriggers (PARCIAL)

- **Requisito:** Z7
- **Esperado:** 16 elementos (roteadores, switches, hosts); links com rotulo de trafego; linktrigger 'Enlace WAN fora' nos links WAN
- **Obtido:** 16 elementos (10 hosts + 6 imagens); 15 links, 5 com rotulo de trafego In/Out (eth1, eth2, eth3 da matriz; eth2 da filial); linktriggers = 0 em todos os links; o YAML define linktriggers nos links WAN, mas a importacao nao as gravou; o link WAN fica verde na falha (T09-mapa-falha.png)
- **Quando:** 2026-11-19T01:41:59-03:00

Entrada:

```bash
map.get sysmapid 2 (selements, links, linktriggers)
```

### T16 — Dashboard Café Planalto - Infraestrutura com widgets e tela (PASSOU)

- **Requisito:** Z8
- **Esperado:** dashboard com widgets de problemas, mapa, severidades, disponibilidade, latencia/perda WAN, trafego eth1, web e CPU
- **Obtido:** dashboard id 439 com 9 widgets (problemas ativos, topologia, problemas por severidade, disponibilidade, 5 graficos: latencia WAN, perda WAN, trafego eth1 da matriz, tempo de resposta da loja, CPU); screenshot T16-dashboard.png mostra os widgets com dados
- **Quando:** 2026-11-19T01:42:25-03:00

Entrada:

```bash
dashboard.get + screenshot dashboard 439
```

### T17 — Midia SMTP ativa (sem senha), midia do Admin, acao ativa com severidade minima e recuperacao; alertas com status 1 (PARCIAL)

- **Requisito:** Z8-notif
- **Esperado:** midia ativa com servidor/porta/seguranca/autenticacao; midia Admin; acao ativa; alertas T09-T14 com status 1
- **Obtido:** midia Email Café Planalto ativa (smtp.gmail.com:587, STARTTLS, autenticacao sim; senha nao exposta); midia do Admin habilitada (severidade 63); acao ativa: severidade >= Media, operacoes problema e escalonamento 5 min, recuperacao; alert.get: 24 alertas, 22 status 1 (enviado), 2 status 2 (falha) com 'Could not resolve host: smtp.gmail.com' durante a parada do DNS (T14), 3 retentativas e sem reenvio posterior
- **Quando:** 2026-11-19T01:42:48-03:00

Entrada:

```bash
mediatype.get; user.get Admin; action.get; alert.get desde 01:26
```

### T18 — SNMP de 172.20.99.10 para 10.0.0.2 pela WAN; agentes recebem de 172.20.99.10 (PASSOU)

- **Requisito:** Regra-coleta
- **Esperado:** requisicoes SNMP de 172.20.99.10 para 10.0.0.2 na eth1 da matriz; roteador filial recebe de 172.20.99.10
- **Obtido:** r-matriz eth1: 6 pacotes 172.20.99.10 -> 10.0.0.2:161 (GetRequest/Report/SNMPv3); r-filial eth1: 12 pacotes com origem 172.20.99.10
- **Quando:** 2026-11-19T01:43:41-03:00

Entrada:

```bash
tcpdump -i eth1 udp 161 no r-matriz; tcpdump src 172.20.99.10 no r-filial (25 s)
```

### T19 — zabbix/config, export, .env.example com SMTP, .env ignorado pelo git (PARCIAL)

- **Requisito:** Versionamento
- **Esperado:** arquivos de configuracao e export no repositorio; variaveis SMTP no .env.example; .env ignorado
- **Obtido:** config 3a/3b, export cafeplanalto.yaml, provisionar.py presentes; .env.example com ZBX_SMTP_* e ALERTA_EMAIL_PARA; git check-ignore: .gitignore:5 .env. Ressalva: zabbix/ e images/zabbix-* estao NAO rastreados (git ls-files zabbix = 0): commit pendente, nao feito por instrucao
- **Quando:** 2026-11-19T01:43:47-03:00

Entrada:

```bash
find zabbix; git status; grep .env.example; git check-ignore -v .env
```

### T20 — make test-rede 7/7; loja 200 pela filial; memoria (PASSOU)

- **Requisito:** Regressao
- **Esperado:** 7/7 OK; HTTP 200; memoria disponivel
- **Obtido:** make test-rede: 7 de 7 OK ('Todos os testes passaram'); loja.cafeplanalto.lab/api/produtos HTTP 200 a partir da cliente-carga; free -m: 3625 MB usados, 8229 MB disponiveis
- **Quando:** 2026-11-19T01:43:55-03:00

Entrada:

```bash
make test-rede; curl loja pela cliente-carga; free -m
```

## Observações

- T00 (PASSOU): make down 3 s; make up 147 s, rc 0. Log com importacao do mapa-topologia.yaml, midia 'Email Café Planalto' configurada (smtp.gmail.com), acao criada, dashboard criado e '[ok] provisionamento concluido'. Na rodada 1 o mesmo cenario falhou no passo 5.
- T01 (PASSOU): contagens antes e depois de make zabbix-provision identicas (hosts 11, sem duplicados por nome tecnico; templates 394; httptests 1; maps 2; dashboards 4; actions 6; mediatypes 41; triggers flags 0 = 3771 com 996 dependencias; flags 4 = 109 com 48 dependencias). Segundo provisionamento rc 0 em 11 s. Na rodada 1 havia 9 hosts duplicados e 23 problemas por dependencias ausentes.
- T09 (PARCIAL): deteccao de 'Enlace WAN fora' em 8,7 s; em 90 s, exatamente 1 problema nao suprimido. Durante a falha, event.get listou apenas o evento do WAN (sem eventos dos dependentes). Ressalva: logo apos a restauracao surgiram 2 eventos de dependentes criados depois do WAN voltar: 'CP filial: loja inacessivel a partir da filial' (eventid 10, clock de dentro da falha, dado do proxy atrasado) e 'SNMP do roteador da filial sem resposta' (eventid 11), resolvidos em 585 e 599 (epoch). Resolucao do WAN em 6,6 s apos ip link set eth1 up. Bonus proxy: icmpping do filial-local com 25 amostras, maior lacuna 10 s. O mapa correto ('Café Planalto - Topologia', sysmapid 2) foi capturado; na rodada 1 o mapa capturado era o 'Local network'.
- T10 (PASSOU): raiz 'Filial inacessível com enlace WAN ativo' detectada em 17,0 s; 'Enlace WAN fora' nao disparou; eth1 up no SNMP; rota restaurada e problema resolvido em 4,5 s. Na rodada 1 havia dependentes sem supressao (cliente-carga, sonda, proxy).
- T11 (PASSOU): icmppingsec do r-filial = 0,300 a 0,301 s durante o netem. Observacao de desenho: a trigger 'CP ICMP: latencia acima de 200 ms' usa min(/r-filial/icmppingsec,3m)>0.2, portanto so dispara apos 3 minutos; nao disparou nos 90 s do teste.
- T12 (PASSOU): PostgreSQL: Service is down em 4,8 s; Loja fora em 6,9 s; agente do db available=1 durante a falha; resolvidos em 34,1 s apos docker start. 'PostgreSQL: Service has been restarted' aparece como informativo (comportamento padrao do template, expira em 10 min).
- T13 (PASSOU): Loja lenta em 49,0 s (limite 120 s); resolvida em 17,4 s apos latencia_ms=0.
- T14 (PASSOU): CP DNS detectado em 13,1 s (Loja fora tambem disparou); resolvido em 13,3 s apos docker start.
- T15 (PARCIAL): o mapa tem 16 elementos (10 hosts, 6 imagens) e 5 links com rotulo de trafego In/Out. Nenhum link tem linktrigger: map.get retorna linktriggers vazio em todos os 15 links. O YAML (zabbix/config/3b/mapa-topologia.yaml) define linktrigger 'Enlace WAN fora' nos links WAN, mas a importacao nao gravou; o link WAN fica verde durante a falha (T09-mapa-falha.png). O import reportou sucesso sem aviso.
- T16 (PASSOU): dashboard 'Café Planalto - Infraestrutura' (id 439) com 9 widgets; screenshot mostra problemas, topologia, disponibilidade e graficos.
- T17 (PARCIAL): midia 'Email Café Planalto' ativa (smtp.gmail.com:587, STARTTLS, autenticacao sim; senha nao lida nem exibida); midia do Admin habilitada; acao ativa com condicao de severidade >= Media, escalonamento de 5 min e mensagem de recuperacao. alert.get desde 01:26: 24 alertas, 22 enviados (status 1). 2 falharam (status 2, 'Could not resolve host: smtp.gmail.com', 3 retentativas) durante a parada do DNS no T14 e nao foram reenviados. Ou seja, o envio depende do DNS do laboratorio para resolver o SMTP.
- T18 (PASSOU): tcpdump na eth1 do r-matriz: 6 pacotes SNMPv3 de 172.20.99.10 para 10.0.0.2:161; na eth1 do r-filial: 12 pacotes com origem 172.20.99.10.
- T19 (PARCIAL): arquivos de configuracao, export, provisionar.py e .env.example com variaveis ZBX_SMTP_* e ALERTA_EMAIL_PARA presentes; git check-ignore: .gitignore:5 '.env'. Ressalva: zabbix/ e images/zabbix-* estao nao rastreados (git ls-files zabbix = 0). O commit nao foi feito, por instrucao da validacao.
- T20 (PASSOU): make test-rede 7/7; loja HTTP 200 a partir da cliente-carga; free -m com 8229 MB disponiveis.
- Privacidade: o .env nao foi lido (apenas test -f). Os logs brutos de make up/zabbix-provision (T00, T01) contem o destinatario de e-mail configurado pelo provisionador; os demais registros mascaram o endereco (T17).

## Revisão do orquestrador

- Segunda validação (orquestrador, 2026-11-19): conferi report.json, a causa raiz da rodada 1 (hosts duplicados por reenvio de configuration.import após timeout do cliente — confirmados por mim na API) e as correções.
- Parciais desta rodada corrigidos após a validação por um ajuste dedicado: T15 (linktrigger exige indicator_type TRIGGER no YAML do mapa; screenshot docs/img/mapa-falha-wan.png conferido por mim: link WAN vermelho e r-matriz em problema), T17 (media type com 11 tentativas a cada 30 s para sobreviver à queda do DNS interno), T11 (triggers de latência/perda da WAN em ~44 s), T09 (nodata do SNMP do r-filial 120 s; efeito do buffer do proxy documentado no README).
- T19 era só falta de commit (resolvido neste commit). Destinatário de e-mail removido das evidências brutas.
- Pendências conhecidas: problema residual do host padrão 'Zabbix server' desativado (não aparece nas telas de problemas, que ocultam hosts desativados); tempo do make up do zero variou de 112 s a 8 min — investigar antes da apresentação.
