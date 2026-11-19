# Arquitetura e decisões de projeto — Café Planalto

Documento de referência de todas as etapas. Qualquer mudança aqui deve ser refletida na topologia, no DNS e no relatório.

## Plataforma

- Host Linux nativo (Debian 13, x86_64) com Docker Engine e Containerlab 0.83.
- Laboratório: `topology/cafeplanalto.clab.yml`, nome `cafeplanalto` → contêineres `clab-cafeplanalto-<nó>`.
- Sobe com `make up` e destrói com `make down` (a partir da raiz do repositório).

## Segmentos

| Segmento | Rede | Switch (bridge no host) |
|---|---|---|
| WAN matriz-filial | 10.0.0.0/30 | enlace ponto a ponto (veth) r-matriz:eth1 ↔ r-filial:eth1 |
| LAN Serviços (matriz) | 172.20.10.0/24 | `sw-servicos` |
| LAN Gerência (matriz) | 172.20.99.0/24 | `sw-gerencia` |
| LAN Filial | 172.20.20.0/24 | `sw-filial` |
| Gerência fora de banda | 172.30.0.0/24 | `clab-mgmt` (eth0 de todos os nós; só administração e internet) |

## Endereçamento (eth1 de cada host, gateway .1 da LAN)

| Host | IP | LAN | Observação |
|---|---|---|---|
| r-matriz | 10.0.0.1 (eth1), 172.20.10.1 (eth2), 172.20.99.1 (eth3) | WAN/Serviços/Gerência | Alpine + net-snmp + nftables + sshd + rotas-keeper |
| r-filial | 10.0.0.2 (eth1), 172.20.20.1 (eth2) | WAN/Filial | Alpine + net-snmp + sshd + rotas-keeper |
| ns-dns | 172.20.10.10 | Serviços | **Dono do netns de rede do DNS** (ver seção abaixo) |
| dns | 172.20.10.10 (compartilhado com ns-dns) | Serviços | CoreDNS, zona `cafeplanalto.lab`; `network-mode: container:ns-dns` |
| web | 172.20.10.20 | Serviços | Nginx (`loja.cafeplanalto.lab`) |
| api | 172.20.10.21 | Serviços | FastAPI |
| ns-db | 172.20.10.22 | Serviços | **Dono do netns de rede do banco** (ver seção abaixo) |
| db | 172.20.10.22 (compartilhado com ns-db) | Serviços | PostgreSQL; `network-mode: container:ns-db` |
| node-dns, node-web, node-api, node-db | 172.20.10.10, .20, .21, .22 (mesmo netns do serviço) | Serviços | node_exporter em sidecar (etapa 4), `network-mode: container:<dono>` |
| postgres-exporter | 172.20.10.30 | Serviços | postgres_exporter com o papel `zbx_monitor` (etapa 4) |
| nginx-exporter | 172.20.10.31 | Serviços | nginx-prometheus-exporter lendo `/nginx_status` (etapa 4) |
| zabbix-server | 172.20.99.10 | Gerência | |
| zabbix-web | 172.20.99.11 | Gerência | |
| zabbix-db | 172.20.99.12 | Gerência | |
| prometheus | 172.20.99.20 | Gerência | métricas e regras; host 9091 (9090 é do mcp-hub-proxy), retenção 7 d (etapa 4) |
| alertmanager | 172.20.99.21 | Gerência | alertas por e-mail; host 9093 (etapa 4) |
| grafana | 172.20.99.22 | Gerência | dashboards provisionados; host 3000 (etapa 4) |
| loki | 172.20.99.23 | Gerência | logs, porta 3100, retenção 7 d (etapa 5) |
| tempo | 172.20.99.24 | Gerência | traces: OTLP gRPC 4317 e HTTP 4318, API 3200 (etapa 5) |
| alloy | 172.20.99.25 | Gerência | coletor de logs de api, web e db pelo socket do Docker, porta 12345 (etapa 5) |
| cadvisor | 172.20.99.26 | Gerência | métricas por contêiner, porta 8080 (etapa 4) |
| cliente-carga | 172.20.20.20 | Filial | k6 |
| sonda | 172.20.20.30 | Filial | blackbox exporter da filial: sondas HTTP, DNS e ICMP (etapa 4) |
| node-r-matriz, node-r-filial | 172.20.99.1 e 172.20.20.1 (netns dos roteadores) | Gerência e Filial | node_exporter em sidecar, para o painel USE de rede (etapa 4) |
| zabbix-proxy | 172.20.20.40 | Filial | bônus (etapa 3) |

## Namespace de rede dos serviços (dns e db)

Os IPs 172.20.10.10 (DNS) e 172.20.10.22 (banco) pertencem a um **nó "dono do namespace"**, `ns-dns` e `ns-db`. O contêiner de serviço (`dns`, `db`) roda com `network-mode: container:ns-*`, ou seja, compartilha o netns desse dono.

**Por quê:** o netns (e com ele a veth, o IP e as rotas) morre junto com o último processo do contêiner. Se o serviço fosse o próprio dono do netns, um `docker stop` apagaria a interface, e o containerlab só aplica `exec:` no deploy, então um `docker start` não recuperaria o IP nem as rotas. Com o dono separado:

- `docker stop clab-cafeplanalto-dns` derruba o **serviço** (DNS deixa de responder), mas o host 172.20.10.10 continua existindo (o `ns-dns` está vivo).
- `docker start clab-cafeplanalto-dns` reconecta o serviço ao mesmo netns, com o mesmo IP e as mesmas rotas, sem reaplicar nada.
- `ping 172.20.10.22` continua respondendo com o `db` parado: o host está vivo, o serviço é que caiu. Esse é o comportamento desejado.

Desde a etapa 3a, `ns-dns` e `ns-db` rodam o Zabbix Agent 2 (imagem `cafeplanalto/zabbix-agent`), que precisa de IP estável independente do serviço. O node_exporter (etapa 4) usa o mesmo padrão de sidecar. Os nós `dns` e `db` não têm links nem `exec:` de rede; só `exec:` de `/etc/hosts` e `resolv.conf`, que são por contêiner.

**Sidecars de node_exporter (etapa 4):** `node-dns`, `node-web`, `node-api`, `node-db`, `node-r-matriz` e
`node-r-filial` usam `network-mode: container:<dono>` (o mesmo padrão dos agentes Zabbix). Compartilham o IP do serviço e
expõem a porta 9100 nele. Em contêiner, o node_exporter lê o kernel compartilhado do host: CPU e memória são do host, e a
rede é do netns do serviço. O detalhe por contêiner vem do cAdvisor. Não têm `exec:`: o netns já é configurado pelo dono.

**Agentes sidecar (etapa 3a):** `zbx-agent-web` e `zbx-agent-api` usam `network-mode: container:web` e `container:api`. Compartilham o IP 172.20.10.20/.21 e alcançam o nginx e a API por `localhost`. Os agentes têm `ZBX_SERVER_HOST=172.20.99.10` e `ZBX_ENABLEPERSISTENTBUFFER=1` (exigido pela imagem oficial 8.0).

**Imagens finas de logs e traces (etapa 5):** `images/loki` e `images/tempo` usam como base Alpine fixada e copiam o binário estático da imagem oficial (que não tem shell). `images/alloy` usa base Debian fixada e copia o binário glibc da imagem oficial (o Ubuntu oficial não é usado como base porque o mirror de apt dele não responde neste host). Todos seguem o mesmo entrypoint: esperam o IP de `CP_ESPERA_IP` em eth1 e trocam de usuário (`su-exec` para Loki e Tempo; `setpriv` para o Alloy, que mantém o grupo do socket do Docker).

**Imagens finas (etapa 4):** o `exec:` roda como o usuário da imagem, e `ip addr`/`ip route` exigem root. As imagens
oficiais de Prometheus, Alertmanager, postgres-exporter e Grafana rodam como `nobody`/472 e o nginx-exporter oficial não tem
shell; por isso há imagens finas em `images/prometheus`, `images/alertmanager`, `images/postgres-exporter`,
`images/grafana`, `images/nginx-exporter` e `images/cadvisor` (este último só porque o driver de armazenamento do Docker
exige a versão 0.57 do cAdvisor). Cada entrypoint troca de usuário antes de iniciar o serviço (`setuidgid` ou `su-exec`).
O blackbox e o node_exporter usam a imagem oficial: o blackbox roda como root (ICMP com socket raw), e o node_exporter não tem `exec:`.

**Imagens Zabbix como root (etapa 3a):** o `exec:` precisa de root (`ip addr`). Cada `images/zabbix-*/entrypoint.sh` espera o IP da topologia (`CP_ESPERA_IP`) e então chama o entrypoint oficial via `su-exec zabbix`, para o serviço rodar sem root. O entrypoint oficial 8.0 só reconhece o papel do contêiner se o binário for `argv[1]`, por isso o `su-exec` envolve o entrypoint e não o binário.

## Rotas estáticas

| Equipamento | Destino | Próximo salto |
|---|---|---|
| r-matriz | 172.20.20.0/24 | 10.0.0.2 |
| r-filial | 172.20.10.0/24 | 10.0.0.1 |
| r-filial | 172.20.99.0/24 | 10.0.0.1 |
| hosts de cada LAN (inclusive ns-*, dns, db) | 172.20.0.0/16 e 10.0.0.0/30 | gateway .1 da própria LAN |

Os roteadores **não têm rota padrão**: o `exec:` executa `ip route del default`, para que o tráfego sem rota falhe localmente (`Network unreachable`) e não vaze para a gerência 172.30.0.1.

A rota padrão dos hosts continua pela eth0 (gerência fora de banda) apenas para acesso à internet. Toda coleta de monitoramento usa endereços 172.20.x.x/10.0.0.x, portanto passa pela eth1 e pelos roteadores.

**Reinstalação de rotas após queda de enlace (roteadores):** o Linux remove as rotas estáticas cujo próximo salto está num enlace que cai e não as reinstala na volta. O processo `rotas-keeper.sh` reinstala as rotas somente na transição down→up do enlace, a partir de um snapshot que só é atualizado com todas as interfaces de dados no ar. Assim uma rota apagada à mão (falha 2 do catálogo) permanece ausente até alguém recolocá-la. Detalhes no cabeçalho do script.

## Convenções

- Todas as rotas, IPs e `ip_forward` são aplicados por `exec:` no arquivo de topologia (nunca à mão).
- Todo nó (roteadores, ns-*, dns, db e hosts) usa o DNS interno: `/etc/resolv.conf` → `nameserver 172.20.10.10`, `search cafeplanalto.lab` (gravado por `exec:`).
- **`/etc/hosts` sem a gerência:** o Containerlab insere em cada contêiner linhas `172.30.0.x <nome-do-nó>`. Elas fariam `ping web` sair pela eth0, violando a regra de coleta. Todo nó remove essas linhas por `exec:` (âncora `limpa_hosts`), mantendo `localhost` e as linhas IPv6 padrão. O arquivo é por contêiner e foi verificado após `docker stop`/`docker start` de dns e db.
- Imagens próprias ficam em `images/<nome>/Dockerfile` e recebem a tag `cafeplanalto/<nome>:latest`; `make build` constrói todas e `make up` chama `make build`.
- Toda imagem própria inclui `iproute2` (comando `ip`) para que o `exec:` da topologia funcione.
- SNMP (lab): v2c community `cafeplanalto` somente leitura, aceita apenas de 172.20.0.0/16; v3 usuário `zabbix`, authPriv SHA/AES, somente leitura. As senhas de laboratório estão em `images/roteador/Dockerfile` (linha `createUser`, gravada em `/var/lib/net-snmp/snmpd.conf`, que o snmpd converte no usuário na primeira inicialização). O `images/roteador/snmpd.conf` só contém `rouser zabbix priv` (nível de acesso), sem senhas.
- Segredos reais (SMTP etc.) ficam em `.env` (fora do Git, e `.env.*` também é ignorado); `.env.example` documenta as variáveis. Sem `.env`, `make up` funciona e só pula o e-mail do Zabbix.
- Alertmanager e Grafana leem o `.env` por `env-files:` da topologia, com `${CP_ENV_FILE:-../.env.example}`. O Makefile
  passa `CP_ENV_FILE` ao `containerlab` na linha de comando do `sudo` (o `sudo` não repassa variáveis de ambiente por padrão).

**Zabbix (etapa 3b):** o host `zabbix-server` (172.20.99.10, sem template) existe só para os itens internos do Zabbix, como `zabbix[proxy,proxy-filial,lastaccess]`, porque o server processa item interno só em host ativo. O host "Zabbix server" padrão é removido pelo provisionamento (desativado, ele mantinha aberto um problema de agente indisponível). A configuração da etapa está em `zabbix/config/3b/` (cenário web, triggers, dependências, mapa, notificação e dashboard).

## Monitoramento (etapa 4)

Contrato do Prometheus, Alertmanager e Grafana. Detalhes, alertas e dashboards estão no README (seção Prometheus, Alertmanager e Grafana).

- **Coleta só pela rede de dados.** Todos os alvos têm IP 172.20.x ou 10.0.0.x. A única coleta que atravessa a WAN é a da sonda
  da filial (172.20.20.30:9115), feita pelo Prometheus da matriz. A notificação por e-mail sai pela gerência (fora de banda).
- **Labels:** `job`, `instance` (nome do host ou do alvo) e `site` (`matriz` ou `filial`). Nas sondas, `alvo` nomeia o destino.
- **Regras** em `prometheus/rules/`: `alertas.yml` (severidade `critical` para sintoma e `warning` para causa, com `for:` curto)
  e `regras-gravacao.yml` (prefixos `loja:`, convenção `nivel:metrica:operacoes`).
- **Alertmanager:** o modelo `alertmanager/alertmanager.yml.tmpl` é preenchido na inicialização com as variáveis SMTP do `.env`.
  Sem SMTP, o receptor é nulo e há aviso no log.
- **Grafana:** datasource `prometheus` (uid fixo) e três dashboards em `grafana/dashboards/` (uids `cp-use`, `cp-red`,
  `cp-negocio`), na pasta "Café Planalto". Provisionados como código; a interface não grava de volta.

## Logs, SLOs e traces (etapa 5)

Contrato de Loki (172.20.99.23), Alloy (172.20.99.25), Tempo (172.20.99.24) e dos SLOs. Detalhes no README (seção "Etapa 5").

- **Logs:** o Alloy lê o socket do Docker (montado somente leitura) e coleta só os contêineres `clab-cafeplanalto-api`, `-web` e `-db`. Labels: `servico`, `container`, `stream` e `nivel` (baixa cardinalidade). O `trace_id` é **structured metadata**, nunca label.
- **Traces:** a API exporta OTLP gRPC para `tempo.cafeplanalto.lab:4317` e o nginx para `172.20.99.24:4317`. O contexto W3C vai do nginx para a API (`traceparent`), e o psycopg gera os spans de banco.
- **SLOs:** regras em `prometheus/rules/slo.yml`. Janela de 30 dias, portanto retenção do Prometheus de 30 dias (`images/prometheus/Dockerfile`).
- **Plugin Zabbix:** `alexanderzobnin-zabbix-app` 6.10.2, instalado na imagem do Grafana. O datasource usa a API do zabbix-web (172.20.99.11:8080) com o usuário de laboratório `Admin`.
