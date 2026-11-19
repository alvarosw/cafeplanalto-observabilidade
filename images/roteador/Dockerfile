# Roteador do Café Planalto (usado por r-matriz e r-filial).
# Alpine com versão fixa. O comando `ip` (iproute2) é exigido pelo exec: da topologia.
FROM alpine:3.20

RUN apk add --no-cache \
      iproute2 iproute2-tc \
      net-snmp net-snmp-tools \
      nftables \
      openssh-server \
      iputils traceroute tcpdump bind-tools curl

# ATENCAO: senha root de LABORATORIO para SSH. Nao usar fora do lab.
RUN echo 'root:CafePlanalto2026' | chpasswd \
 && printf '\nPermitRootLogin yes\nPasswordAuthentication yes\n' >> /etc/ssh/sshd_config

# Usuario SNMPv3 "zabbix" (authPriv SHA/AES). Em /var/lib/net-snmp/snmpd.conf,
# o snmpd cria o usuario na primeira inicializacao e reescreve a linha.
RUN mkdir -p /var/lib/net-snmp \
 && echo 'createUser zabbix SHA CafePlanaltoAuth2026 AES CafePlanaltoPriv2026' > /var/lib/net-snmp/snmpd.conf

COPY snmpd.conf /etc/snmp/snmpd.conf.tpl
COPY nftables-r-matriz.conf /etc/nftables.conf
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
COPY rotas-keeper.sh /usr/local/bin/rotas-keeper.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh /usr/local/bin/rotas-keeper.sh

EXPOSE 22/tcp 161/udp
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
