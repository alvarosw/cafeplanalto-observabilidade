# Zabbix Web 8.0 LTS (nginx + PHP, PostgreSQL). No: zabbix-web, 172.20.99.11 (LAN Gerencia).
# UI publicada no host pela topologia (ports: 8081 -> 8080).
FROM zabbix/zabbix-web-nginx-pgsql:alpine-8.0.0

USER root
RUN apk add --no-cache iproute2

COPY entrypoint.sh /usr/local/bin/entrypoint.sh
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
