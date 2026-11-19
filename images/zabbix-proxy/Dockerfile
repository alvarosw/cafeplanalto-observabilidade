# Zabbix Proxy 8.0 LTS (SQLite, modo ativo). No: zabbix-proxy, 172.20.20.40 (LAN Filial).
FROM zabbix/zabbix-proxy-sqlite3:alpine-8.0.0

USER root
RUN apk add --no-cache iproute2 su-exec

COPY entrypoint.sh /usr/local/bin/entrypoint.sh
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["/usr/sbin/zabbix_proxy", "--foreground", "-c", "/etc/zabbix/zabbix_proxy.conf"]
