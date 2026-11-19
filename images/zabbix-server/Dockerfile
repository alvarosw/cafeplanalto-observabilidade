# Zabbix Server 8.0 LTS (PostgreSQL). No: zabbix-server, 172.20.99.10 (LAN Gerencia).
FROM zabbix/zabbix-server-pgsql:alpine-8.0.0

# Root so o exec: da topologia configura a rede; o servico roda como zabbix (su-exec).
USER root
RUN apk add --no-cache iproute2 su-exec

COPY entrypoint.sh /usr/local/bin/entrypoint.sh
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["/usr/sbin/zabbix_server", "--foreground", "-c", "/etc/zabbix/zabbix_server.conf"]
