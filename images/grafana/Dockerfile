# Grafana do Cafe Planalto (172.20.99.22). Base oficial fixada; o exec: da topologia precisa de
# root (ip addr/route) e o servico roda como grafana (uid 472) via su-exec.
FROM grafana/grafana:12.4.13

USER root
RUN apk add --no-cache iproute2 su-exec

# Plugin Zabbix (etapa 5, bonus), versao fixa e instalada na imagem (sem download a cada inicio).
RUN grafana cli --pluginsDir /var/lib/grafana/plugins plugins install alexanderzobnin-zabbix-app 6.10.2 \
 && chown -R 472:0 /var/lib/grafana/plugins

COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
