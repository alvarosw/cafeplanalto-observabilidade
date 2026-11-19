# Café Planalto - Laboratório de Redes

Laboratório de redes com Containerlab: duas unidades (matriz e filial) ligadas por
enlace WAN, com roteamento estático, firewall, DNS interno e monitoramento.
O contrato de endereços, nomes e convenções está em [docs/arquitetura.md](docs/arquitetura.md).

**Status:** Etapa 1 (topologia de rede, roteamento, DNS e imagens base).
Zabbix, Prometheus e demais serviços entram nas próximas etapas.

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
images/host/                     imagem placeholder dos hosts (troca nas próximas etapas)
scripts/test-rede.sh             checagem rápida (make test-rede)
docs/arquitetura.md              contrato do projeto
```

## Em construção

- Zabbix (servidor, web, banco e proxy): próximas etapas.
- Prometheus, Alertmanager, Grafana, Loki, Tempo, Alloy e exporters: próximas etapas.
- Zabbix Agent 2 e node_exporter em `ns-dns` e `ns-db`: próximas etapas.
