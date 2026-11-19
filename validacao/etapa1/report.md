# Validação independente — etapa1

Rodada 2 do validador independente da Etapa 1 (2026-11-18, 21:07 a 21:30 -03:00). Laboratorio Containerlab cafeplanalto: build frio (T00 e T00b), todos os testes T01-T18 reexecutados do zero, sem correcoes no repositorio. Estado final: 17 nos Up (make status exit 0), make test-rede 7/7. Resultado: 20 PASSOU, 1 PARCIAL (T03), 0 FALHOU.

Resultado: **20 PASSOU · 1 PARCIAL · 0 FALHOU** (21 testes).

Dados estruturados em `report.json`; saídas brutas em `evidencias/`.

| ID | Requisito | Descrição | Resultado | Evidência |
|---|---|---|---|---|
| T00 | I3 | Build a frio: make down, remocao das imagens cafeplanalto/*, make up cronometrado | ✅ PASSOU | [evidencias/T00.txt](evidencias/T00.txt) |
| T00b | I3 | Build totalmente frio: docker build --no-cache das 3 imagens e make up | ✅ PASSOU | [evidencias/T00b.txt](evidencias/T00b.txt) |
| T01 | I1 | Rotas e ip_forward de r-matriz e r-filial vs contrato; sem rota default | ✅ PASSOU | [evidencias/T01.txt](evidencias/T01.txt) |
| T02 | I1 | IP da eth1 e rotas 172.20.0.0/16 e 10.0.0.0/30 via gateway em todos os hosts com netns proprio; dns e db com IP compartilhado do ns-* | ✅ PASSOU | [evidencias/T02.txt](evidencias/T02.txt) |
| T03 | I1 | Traceroute -n de cliente-carga e sonda ate 172.20.10.20 e loja.cafeplanalto.lab: hops 172.20.20.1 -> 10.0.0.1 -> destino | ⚠️ PARCIAL | [evidencias/T03.txt](evidencias/T03.txt) |
| T04 | I1 | Todas as rotas vem do arquivo de topologia (grep); nenhum passo manual de rota em Makefile e scripts | ✅ PASSOU | [evidencias/T04.txt](evidencias/T04.txt) |
| T05 | I2 | DNS: dig completo de loja; dig +short dos 25 nomes da zona a partir de cliente-carga e prometheus; ping web/grafana resolvem 172.20.x; sem 172.30 em /etc/hosts | ✅ PASSOU | [evidencias/T05.txt](evidencias/T05.txt) |
| T06 | I1 (regra de coleta) | Regra de coleta: ip route get de zabbix-server, prometheus e sonda para alvos em outras LANs e na WAN sai por dev eth1 | ✅ PASSOU | [evidencias/T06.txt](evidencias/T06.txt) |
| T07 | I1 | Matriz de ping entre web, ns-db, prometheus, cliente-carga e IPs dos roteadores | ✅ PASSOU | [evidencias/T07.txt](evidencias/T07.txt) |
| T08 | SNMP v2c | SNMP v2c a partir de prometheus: walk ifDescr do r-matriz (172.20.99.1) e sysName do r-filial (10.0.0.2) | ✅ PASSOU | [evidencias/T08.txt](evidencias/T08.txt) |
| T09 | Bonus SNMPv3 | SNMPv3 authPriv (SHA/AES, usuario zabbix) nos dois roteadores; negativos: senha de auth errada, senha de priv errada e noAuthNoPriv | ✅ PASSOU | [evidencias/T09.txt](evidencias/T09.txt) |
| T10 | Bonus nftables | Firewall do r-matriz: SSH e SNMP aceitos so da gerencia; bloqueados de web e cliente-carga; contadores antes/depois; forwarding entre LANs preservado | ✅ PASSOU | [evidencias/T10.txt](evidencias/T10.txt) |
| T11 | Falha 1 | r-filial eth1 down (5 s): cliente-carga->172.20.10.20 e prometheus->172.20.20.30 falham; eth1 up (5 s): rotas do r-filial voltam e conectividade OK | ✅ PASSOU | [evidencias/T11.txt](evidencias/T11.txt) |
| T12 | Falha 2 | r-matriz ip route del 172.20.20.0/24 (15 s): rota continua ausente; eth1 UP nos dois; r-matriz->172.20.20.20 Network unreachable; prometheus->172.20.20.30 falha; restaura | ✅ PASSOU | [evidencias/T12.txt](evidencias/T12.txt) |
| T13 | Falha 1 seguida de Falha 2 | r-filial eth1 down/up com espera de 15 s; depois ip route del no r-matriz com espera de 15 s: rota deve continuar ausente; restaura | ✅ PASSOU | [evidencias/T13.txt](evidencias/T13.txt) |
| T14 | Falha 3 | netem delay 300ms loss 5% na eth1 do r-filial; ping -c 50 de prometheus a 172.20.20.30 (RTT >= 300 ms); remove a qdisc e confirma RTT normal | ✅ PASSOU | [evidencias/T14.txt](evidencias/T14.txt) |
| T15 | Falha 7 | docker stop clab-cafeplanalto-dns: dig loja falha; ping 172.20.10.10 continua; docker start: dig volta em ate 10 s; eth1 e rotas mantidas; /etc/hosts sem 172.30; resolv.conf correto | ✅ PASSOU | [evidencias/T15.txt](evidencias/T15.txt) |
| T15b | Falhas 7 e 4 (repeticao) | Repeticao de ciclos docker stop/start: 5 do dns e 3 do db; em cada ciclo, comportamento durante a parada, IP eth1, /etc/hosts e resolv.conf | ✅ PASSOU | [evidencias/T15b.txt](evidencias/T15b.txt) |
| T16 | Falha 4 (rede) | docker stop clab-cafeplanalto-db: ping 172.20.10.22 continua OK; docker start: db com 172.20.10.22, /etc/hosts limpo, resolv.conf correto | ✅ PASSOU | [evidencias/T16.txt](evidencias/T16.txt) |
| T17 | I3 | Reprodutibilidade: make down && make up pela segunda vez (com cache); confirma T01, T03 e T05 de novo | ✅ PASSOU | [evidencias/T17.txt](evidencias/T17.txt) |
| T18 | README | README: pre-requisitos, instalacao do containerlab, make up/down/status/test-rede, explicacao ns-*; comandos citados existem; make test-rede executado | ✅ PASSOU | [evidencias/T18.txt](evidencias/T18.txt) |

## Detalhes

### T00 — Build a frio: make down, remocao das imagens cafeplanalto/*, make up cronometrado (PASSOU)

- **Requisito:** I3
- **Esperado:** make up sem erro e sem passos manuais; 17 nos running, incluindo ns-dns e ns-db
- **Obtido:** make down: 0 conteineres clab-cafeplanalto-* e 0 bridges sw-* restantes. Imagens cafeplanalto/* removidas (0 restantes). make up exit 0 em 9 s, sem erro no log. 17 nos Up, incluindo ns-dns e ns-db. Ressalva: o build reaproveitou 12 passos do cache do BuildKit; o build sem cache esta em T00b.
- **Quando:** 2026-11-18T21:07:20-03:00

Entrada:

```bash
make down; docker image rm cafeplanalto/*; make up (cronometrado); docker ps / containerlab inspect
```

### T00b — Build totalmente frio: docker build --no-cache das 3 imagens e make up (PASSOU)

- **Requisito:** I3
- **Esperado:** Builds sem cache sem erro; make up sem erro; 17 nos running
- **Obtido:** docker build --no-cache exit 0 em 208 s (dns, host, roteador). Unico 'CACHED' no build sem cache: FROM alpine:3.20 (imagem base local, nao reconstruida). make up exit 0 em 9 s. 17 nos Up, incluindo ns-dns e ns-db.
- **Quando:** 2026-11-18T21:07:46-03:00

Entrada:

```bash
make down; docker image rm cafeplanalto/*; docker build --no-cache (dns, host, roteador); make up (cronometrado)
```

### T01 — Rotas e ip_forward de r-matriz e r-filial vs contrato; sem rota default (PASSOU)

- **Requisito:** I1
- **Esperado:** 8 rotas do contrato com proximos saltos corretos; ip_forward=1; 0 rotas default
- **Obtido:** 8/8 rotas presentes nos dois roteadores com proximos saltos corretos. ip_forward=1 em r-matriz e r-filial. Rotas default: 0 em ambos. Unica rota extra: 172.30.0.0/24 dev eth0 (gerencia, criada pelo kernel). ip route get 8.8.8.8 em r-matriz: Network unreachable.
- **Quando:** 2026-11-18T21:12:10-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-<r-matriz|r-filial> ip route / cat /proc/sys/net/ipv4/ip_forward
```

### T02 — IP da eth1 e rotas 172.20.0.0/16 e 10.0.0.0/30 via gateway em todos os hosts com netns proprio; dns e db com IP compartilhado do ns-* (PASSOU)

- **Requisito:** I1
- **Esperado:** 13/13 hosts com IP e 2 rotas corretas; dns e db com o mesmo ip -br addr de ns-dns e ns-db
- **Obtido:** 13/13 hosts com netns proprio com IP eth1 e as duas rotas corretas. dns e db: ip -br addr identico ao de ns-dns (172.20.10.10/24) e ns-db (172.20.10.22/24) (diff vazio). Ressalva: a primeira execucao deu FALHOU por erro de comparacao do validador (iproute2 imprime espaco final); corrigida com trim. Evidencia da execucao 1 em evidencias/T02-exec1-comparacao-sem-trim.txt.
- **Quando:** 2026-11-18T21:12:47-03:00

Entrada:

```bash
for cada host: ip -4 -o addr show dev eth1; ip route show 172.20.0.0/16; ip route show 10.0.0.0/30; ip -br addr em dns/db vs ns-dns/ns-db
```

### T03 — Traceroute -n de cliente-carga e sonda ate 172.20.10.20 e loja.cafeplanalto.lab: hops 172.20.20.1 -> 10.0.0.1 -> destino (PARCIAL)

- **Requisito:** I1
- **Esperado:** Hops 172.20.20.1, 10.0.0.1 e 172.20.10.20 em todas as execucoes
- **Obtido:** O caminho e correto em todas as respostas recebidas (172.20.20.1 -> 10.0.0.1 -> 172.20.10.20). Execucao padrao: 4/4 OK. Repeticoes com 1 s de intervalo: 20/20 OK. Em rajada sem intervalo (-q 1 -w 2, 20 execucoes): 12 OK e 8 sem resposta do ultimo salto (* * *), quase todas para loja.cafeplanalto.lab. O contador IcmpOutRateLimitHost do web subiu de 579 para 606 durante a rajada: o salto final foi perdido por limitacao de taxa ICMP do destino (icmp_ratelimit=1000 ms, padrao do kernel), nao por falha de roteamento. Classificado PARCIAL porque a rajada mostrou perda de resposta, ainda que o caminho seja sempre o correto.
- **Quando:** 2026-11-18T21:15:43-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-<cliente-carga|sonda> traceroute -n <172.20.10.20|loja.cafeplanalto.lab>
```

### T04 — Todas as rotas vem do arquivo de topologia (grep); nenhum passo manual de rota em Makefile e scripts (PASSOU)

- **Requisito:** I1
- **Esperado:** Rotas somente no yml (exec:); Makefile e scripts sem comandos de rota
- **Obtido:** 29 'ip route add' e 2 'ip route del default' no yml (linhas 40 a 296). Nenhum comando de rota no Makefile, scripts/ ou .env.example. Em docs/README ha apenas mencao textual (explicacao das falhas). Unico codigo fora do yml: images/roteador/rotas-keeper.sh, daemon iniciado pelo entrypoint do roteador; ele reinstala com 'ip route replace' somente as rotas do snapshot apos a transicao down->up de eth1, e nao cria rotas novas.
- **Quando:** 2026-11-18T21:12:18-03:00

Entrada:

```bash
grep -c 'ip route add' topology/cafeplanalto.clab.yml; grep -rn 'ip route|route add|route replace' Makefile scripts docs images README.md .env.example
```

### T05 — DNS: dig completo de loja; dig +short dos 25 nomes da zona a partir de cliente-carga e prometheus; ping web/grafana resolvem 172.20.x; sem 172.30 em /etc/hosts (PASSOU)

- **Requisito:** I2
- **Esperado:** dig loja com SERVER 172.20.10.10 e resposta 172.20.10.20; 25/25 nomes corretos em cada origem; ping web -> 172.20.10.20 e grafana -> 172.20.99.22; 0 linhas 172.30 em /etc/hosts
- **Obtido:** dig loja: ANSWER 172.20.10.20, SERVER 172.20.10.10#53. 25/25 nomes OK a partir de cliente-carga e 25/25 a partir de prometheus. ping web -> 172.20.10.20 e grafana -> 172.20.99.22. grep 172.30 em /etc/hosts: 0 linhas nos 17 nos.
- **Quando:** 2026-11-18T21:15:18-03:00

Entrada:

```bash
docker exec cliente-carga dig loja.cafeplanalto.lab; dig +short <nome> para cada registro A de images/dns/db.cafeplanalto.lab (origens cliente-carga e prometheus); ping -c1 web|grafana; grep 172.30 /etc/hosts em todos os nos
```

### T06 — Regra de coleta: ip route get de zabbix-server, prometheus e sonda para alvos em outras LANs e na WAN sai por dev eth1 (PASSOU)

- **Requisito:** I1 (regra de coleta)
- **Esperado:** Todas as 12 consultas por dev eth1 e nenhuma por dev eth0
- **Obtido:** 12/12 consultas por dev eth1, nenhuma por eth0. Referencia: prometheus -> 8.8.8.8 sai por eth0 (internet via gerencia fora de banda, fora da coleta).
- **Quando:** 2026-11-18T21:17:44-03:00

Entrada:

```bash
docker exec <zabbix-server|prometheus|sonda> ip route get <172.20.20.30|172.20.20.20|10.0.0.2|172.20.10.21|172.20.99.20>
```

### T07 — Matriz de ping entre web, ns-db, prometheus, cliente-carga e IPs dos roteadores (PASSOU)

- **Requisito:** I1
- **Esperado:** 36/36 pings com 0% de perda (sem auto-ping)
- **Obtido:** 36/36 pings com 0% de perda. RTT entre 0,028 e 0,18 ms.
- **Quando:** 2026-11-18T21:17:45-03:00

Entrada:

```bash
docker exec <web|ns-db|prometheus|cliente-carga> ping -c1 -W2 <9 destinos: 4 hosts e 5 IPs de roteadores>
```

### T08 — SNMP v2c a partir de prometheus: walk ifDescr do r-matriz (172.20.99.1) e sysName do r-filial (10.0.0.2) (PASSOU)

- **Requisito:** SNMP v2c
- **Esperado:** ifDescr do r-matriz listado; sysName.0 do r-filial = r-filial; comunidade errada sem resposta
- **Obtido:** ifDescr do r-matriz: lo, eth0, eth1, eth2, eth3. sysName.0 do r-filial = r-filial. Comunidade errada: Timeout (exit 1). As ferramentas foram removidas no fim da T10 (apk del).
- **Quando:** 2026-11-18T21:17:47-03:00

Entrada:

```bash
apk add net-snmp-tools (temporario); snmpwalk -v2c -c cafeplanalto -On 172.20.99.1 1.3.6.1.2.1.2.2.1.2; snmpget -v2c -c cafeplanalto -On 10.0.0.2 1.3.6.1.2.1.1.5.0; negativo com comunidade errada
```

### T09 — SNMPv3 authPriv (SHA/AES, usuario zabbix) nos dois roteadores; negativos: senha de auth errada, senha de priv errada e noAuthNoPriv (PASSOU)

- **Requisito:** Bonus SNMPv3
- **Esperado:** Positivos com sysName; negativos com falha
- **Obtido:** Positivos OK nos dois roteadores (r-matriz e r-filial). Negativos nos dois roteadores: senha de auth errada -> Authentication failure (exit 1); senha de priv errada -> Timeout (exit 1); noAuthNoPriv -> authorizationError (exit 2).
- **Quando:** 2026-11-18T21:18:35-03:00

Entrada:

```bash
snmpget -v3 -l authPriv -u zabbix -a SHA -A <senha> -x AES -X <senha> <IP> 1.3.6.1.2.1.1.5.0 (positivos e negativos)
```

### T10 — Firewall do r-matriz: SSH e SNMP aceitos so da gerencia; bloqueados de web e cliente-carga; contadores antes/depois; forwarding entre LANs preservado (PASSOU)

- **Requisito:** Bonus nftables
- **Esperado:** SSH e SNMP de prometheus aceitos; SSH e UDP 161 de web e cliente-carga descartados (contadores sobem); ping cliente-carga->web e web->cliente-carga OK
- **Obtido:** SSH de prometheus: open. SSH de web e cliente-carga (4 tentativas): timeout. SNMP de prometheus: r-matriz. Contadores: tcp dport 22 drop 8 -> 16 (+8, 2 SYN por tentativa); udp dport 161 drop 2 -> 4 (+2, um datagrama de cada). Forwarding cliente-carga<->web: 0% de perda. Ressalva: na primeira execucao a leitura de contadores por grep veio vazia (nao reproduzido); evidencia em evidencias/T10-exec1-contadores-vazios.txt; reexecutado com leitura por awk.
- **Quando:** 2026-11-18T21:19:35-03:00

Entrada:

```bash
nft list ruleset no r-matriz; nc -zv 172.20.99.1 22 (de prometheus, web, cliente-carga); snmpget de prometheus; nc -u 172.20.99.1 161 (de web e cliente-carga); contadores antes/depois; ping entre LANs
```

### T11 — r-filial eth1 down (5 s): cliente-carga->172.20.10.20 e prometheus->172.20.20.30 falham; eth1 up (5 s): rotas do r-filial voltam e conectividade OK (PASSOU)

- **Requisito:** Falha 1
- **Esperado:** Falha com enlace down; rotas 172.20.10.0/24 e 172.20.99.0/24 de volta via 10.0.0.1 apos up; ping OK
- **Obtido:** Com eth1 DOWN: cliente-carga -> 172.20.10.20: Destination Net Unreachable (100% perda); prometheus -> 172.20.20.30: 100% perda; as rotas 172.20.10.0/24 e 172.20.99.0/24 sumiram do r-filial. Apos eth1 UP e 5 s: rotas de volta via 10.0.0.1 e ping OK (0% perda) nos dois casos.
- **Quando:** 2026-11-18T21:20:36-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-r-filial ip link set eth1 down; sleep 5; ... ip link set eth1 up; sleep 5
```

### T12 — r-matriz ip route del 172.20.20.0/24 (15 s): rota continua ausente; eth1 UP nos dois; r-matriz->172.20.20.20 Network unreachable; prometheus->172.20.20.30 falha; restaura (PASSOU)

- **Requisito:** Falha 2
- **Esperado:** Rota ausente apos 15 s; eth1 UP; 'Network unreachable' no r-matriz; falha de prometheus; restauracao manual funciona
- **Obtido:** Rota ausente apos 15 s (rotas-keeper nao reinstalou). eth1 UP nos dois roteadores. r-matriz -> 172.20.20.20: connect: Network unreachable (exit 2). prometheus -> 172.20.20.30: 100% perda. Restaurada com ip route add; ping 0% perda.
- **Quando:** 2026-11-18T21:20:54-03:00

Entrada:

```bash
docker exec clab-cafeplanalto-r-matriz ip route del 172.20.20.0/24; sleep 15; ping; ip route add 172.20.20.0/24 via 10.0.0.2
```

### T13 — r-filial eth1 down/up com espera de 15 s; depois ip route del no r-matriz com espera de 15 s: rota deve continuar ausente; restaura (PASSOU)

- **Requisito:** Falha 1 seguida de Falha 2
- **Esperado:** Rotas do r-filial de volta apos a falha 1; rota removida no r-matriz continua ausente depois de 15 s e de mais 15 s
- **Obtido:** Apos a falha 1 (down/up): rotas do r-filial de volta e ping OK. Apos ip route del no r-matriz: ausente apos 15 s e tambem apos 30 s. prometheus -> 172.20.20.30 falha (100% perda). Restaurada com ip route add; ping OK.
- **Quando:** 2026-11-18T21:21:15-03:00

Entrada:

```bash
ip link set eth1 down/up no r-filial; sleep 15; ip route del 172.20.20.0/24 no r-matriz; sleep 15; verificacao
```

### T14 — netem delay 300ms loss 5% na eth1 do r-filial; ping -c 50 de prometheus a 172.20.20.30 (RTT >= 300 ms); remove a qdisc e confirma RTT normal (PASSOU)

- **Requisito:** Falha 3
- **Esperado:** RTT minimo >= 300 ms com netem; RTT normal apos remover a qdisc
- **Obtido:** Com netem: 48/50 recebidos (4% de perda). RTT min 300,190 ms, avg 300,521 ms, max 300,740 ms. Apos a remocao: 0% perda, RTT entre 0,128 e 0,199 ms.
- **Quando:** 2026-11-18T21:22:12-03:00

Entrada:

```bash
tc qdisc add dev eth1 root netem delay 300ms loss 5% (r-filial); ping -c 50 172.20.20.30 (prometheus); tc qdisc del dev eth1 root; ping -c 10 -i 0.2
```

### T15 — docker stop clab-cafeplanalto-dns: dig loja falha; ping 172.20.10.10 continua; docker start: dig volta em ate 10 s; eth1 e rotas mantidas; /etc/hosts sem 172.30; resolv.conf correto (PASSOU)

- **Requisito:** Falha 7
- **Esperado:** dig falha com dns parado; ping 172.20.10.10 OK; dig volta em <= 10 s; dns com 172.20.10.10/24 em eth1 e rotas; 0 linhas 172.30; resolv.conf com 172.20.10.10
- **Obtido:** Com dns parado: dig falhou (no servers could be reached, exit 9); ping 172.20.10.10 OK (ns-dns vivo, 0% perda). Apos docker start: dig voltou em 0,4 s; eth1 = 172.20.10.10/24 com as rotas 172.20.0.0/16 e 10.0.0.0/30 via 172.20.10.1; /etc/hosts sem 172.30; resolv.conf = nameserver 172.20.10.10.
- **Quando:** 2026-11-18T21:23:29-03:00

Entrada:

```bash
docker stop clab-cafeplanalto-dns; dig loja (cliente-carga); ping 172.20.10.10; docker start clab-cafeplanalto-dns; medicao do retorno do dig; ip -br addr, ip route, /etc/hosts e resolv.conf do dns
```

### T15b — Repeticao de ciclos docker stop/start: 5 do dns e 3 do db; em cada ciclo, comportamento durante a parada, IP eth1, /etc/hosts e resolv.conf (PASSOU)

- **Requisito:** Falhas 7 e 4 (repeticao)
- **Esperado:** Em todos os ciclos: dig falha na parada e volta em <= 10 s (dns); ping para o db OK na parada (db); IP eth1 de volta; /etc/hosts sem 172.30; resolv.conf correto
- **Obtido:** DNS 5/5 ciclos: dig falhou durante a parada; retorno em 0,4 s em todos; eth1 172.20.10.10/24; 0 linhas 172.30; resolv.conf correto. DB 3/3 ciclos: ping 172.20.10.22 OK durante a parada; eth1 172.20.10.22/24; 0 linhas 172.30; resolv.conf correto.
- **Quando:** 2026-11-18T21:24:11-03:00

Entrada:

```bash
for i in 1..5: docker stop/start clab-cafeplanalto-dns + dig/ip/hosts/resolv; for i in 1..3: docker stop/start clab-cafeplanalto-db + ping/ip/hosts/resolv
```

### T16 — docker stop clab-cafeplanalto-db: ping 172.20.10.22 continua OK; docker start: db com 172.20.10.22, /etc/hosts limpo, resolv.conf correto (PASSOU)

- **Requisito:** Falha 4 (rede)
- **Esperado:** Ping OK com db parado; db volta com 172.20.10.22/24, rotas, /etc/hosts limpo e resolv.conf correto
- **Obtido:** Com db parado: ping 172.20.10.22 OK de cliente-carga e de web (0% perda). Apos docker start: eth1 172.20.10.22/24, rotas corretas, 0 linhas 172.30 em /etc/hosts, resolv.conf = nameserver 172.20.10.10; ping OK.
- **Quando:** 2026-11-18T21:23:34-03:00

Entrada:

```bash
docker stop clab-cafeplanalto-db; ping 172.20.10.22 (cliente-carga e web); docker start clab-cafeplanalto-db; ip -br addr, ip route, /etc/hosts, resolv.conf
```

### T17 — Reprodutibilidade: make down && make up pela segunda vez (com cache); confirma T01, T03 e T05 de novo (PASSOU)

- **Requisito:** I3
- **Esperado:** Down limpo; make up sem erro com 17 nos; T01, T03 e T05 com o mesmo resultado
- **Obtido:** make down: 0 conteineres e 0 bridges. make up exit 0 em 7 s; 17 nos Up. T01: 8/8 rotas, ip_forward=1 e 0 defaults. Hosts: 13/13. T03: 8/8 traceroutes corretos. T05: 25/25 nos dois pontos de origem; ping web/grafana corretos; total de linhas 172.30 = 0.
- **Quando:** 2026-11-18T21:25:28-03:00

Entrada:

```bash
make down; make up (cronometrado); verificacoes resumidas de rotas, hosts, traceroute e DNS
```

### T18 — README: pre-requisitos, instalacao do containerlab, make up/down/status/test-rede, explicacao ns-*; comandos citados existem; make test-rede executado (PASSOU)

- **Requisito:** README
- **Esperado:** Secoes e comandos do README existem e batem com o Makefile e a topologia; make test-rede sem falhas
- **Obtido:** Pre-requisitos verificados: containerlab 0.83.0 (README pede 0.83 ou superior), docker 29.8.1, sudo sem senha OK, modulo sch_netem carregado. Comandos make citados (build, down, status, test-rede, up) existem no Makefile. Conteineres e arquivos citados existem. make test-rede: 7/7 OK, 'Todos os testes passaram.', exit 0.
- **Quando:** 2026-11-18T21:26:31-03:00

Entrada:

```bash
grep de secoes e comandos do README; comparacao com alvos do Makefile; containerlab version; docker version; sudo -n true; lsmod sch_netem; make status; make test-rede
```

## Observações

- Falha da rodada 1 nao reproduzida: na rodada 1, o T14 (dns) registrou FALHOU porque, apos docker start, o dns perdeu eth1/172.20.10.10 e as rotas, e a recuperacao foi feita com make down && make up. Nesta rodada, o mesmo procedimento passou em 6 ciclos do dns (T15 e T15b) e em 4 ciclos do db (T16 e T15b), sem intervencao no lab entre os ciclos. A causa da falha da rodada 1 nao foi identificada e nao foi corrigida (instrucao da validacao). Recomenda-se repetir o ciclo dns em uma rodada posterior antes de concluir que o defeito foi resolvido.
- PARCIAL do T03 (traceroute): o caminho e sempre o correto quando ha resposta. A perda do ultimo salto ocorreu somente em rajadas de traceroute -q 1 sem intervalo (8 de 20). O contador IcmpOutRateLimitHost do web subiu durante a rajada (579 para 606), o que indica limitacao de taxa ICMP do destino (icmp_ratelimit=1000 ms, padrao do kernel). Com 1 s de intervalo, ou com as opcoes padrao (-q 3), o resultado foi 100% correto (20/20 e 4/4). Isto e um efeito de medicao, nao de roteamento, mas e relevante para o relatorio.
- Falsos negativos do validador corrigidos e documentados (nenhum e falha do laboratorio): T02 execucao 1 deu FALHOU por comparacao sem trim do espaco final que o iproute2 imprime; a evidencia da execucao 1 foi mantida em evidencias/T02-exec1-comparacao-sem-trim.txt. T10 execucao 1: a leitura de contadores por grep veio vazia (nao reproduzido); mantida em evidencias/T10-exec1-contadores-vazios.txt e reexecutada com leitura por awk.
- Build frio: T00 (imagens removidas e make up) usou o cache de camadas do BuildKit (12 passos CACHED) e levou 9 s; T00b (docker build --no-cache) levou 208 s, e o unico CACHED nele e a imagem base alpine:3.20, que continua local. A imagem alpine:3.20 nao foi removida.
- Ferramentas SNMP temporarias: net-snmp-tools foi instalado no prometheus para T08, T09 e T10 (apk add) e removido no fim da T10 (apk del, verificado sem snmpget/snmpwalk). Nenhum outro pacote foi instalado nos nos.
- Versoes: containerlab 0.83.0 e docker 29.8.1 (README: containerlab 0.83 ou superior; Docker 29). Modulo sch_netem carregado no host.
- T04: nao ha comando de rota fora do arquivo de topologia. O rotas-keeper.sh e um daemon do roteador que apenas reinstala rotas do snapshot apos a volta de eth1 (T11 e T13); ele nao reinstala rota apagada manualmente com o enlace no ar (T12 e T13).
- Evidencias extras nesta rodada: evidencias/FINAL-make-status.txt (estado final do lab), T02-exec1-comparacao-sem-trim.txt e T10-exec1-contadores-vazios.txt (execucoes descartadas, mantidas por transparencia), e T15b.txt (repeticoes dos ciclos de parada). Os scripts de execucao ficaram em validacao/etapa1/tmp/, que foi apagado ao fim.
- Evidencias da rodada 1 nao foram reutilizadas: todos os testes foram reexecutados nesta rodada. Os dados coletados por esta rodada estao em evidencias/ e report.json.
- Resultados da rodada 1 nao reproduzidos: o T05 (PARCIAL na rodada 1) passou integralmente nesta rodada (25/25 nomes nos dois pontos de origem, dig loja com SERVER 172.20.10.10, ping web/grafana corretos). A causa da PARCIAL da rodada 1 nao foi investigada nesta rodada.

## Revisão do orquestrador

- Segunda validação (orquestrador, 2026-11-18): conferi report.json e evidências e reexecutei pontos-chave no lab vivo: docker stop/start do dns (dig falha e volta), tabela do r-matriz sem default, traceroute -n 172.20.20.1 → 10.0.0.1 → 172.20.10.20, nomes curtos resolvendo para 172.20.x. Todos conferem.
- T03 PARCIAL aceito: é limitação de taxa ICMP do kernel no destino (icmp_ratelimit), não falha de roteamento; na apresentação usar `traceroute -n` sem rajadas.
- A falha da rodada 1 (dns sem eth1 após docker start) teve causa identificada (netns destruído com o contêiner; containerlab só aplica exec no deploy) e foi corrigida com os nós ns-dns/ns-db — não é 'causa não identificada' como o validador registrou.
- Rodada 1 arquivada em rodada1/ (14 PASSOU, 1 PARCIAL, 1 FALHOU) como histórico das correções.
