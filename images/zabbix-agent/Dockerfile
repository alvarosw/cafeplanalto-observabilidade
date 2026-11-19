# Zabbix Agent 2 8.0 LTS. Usado por ns-dns, ns-db (donos do netns) e pelos sidecars
# zbx-agent-web e zbx-agent-api (network-mode: container:web / container:api).
FROM zabbix/zabbix-agent2:alpine-8.0.0

USER root
RUN apk add --no-cache iproute2 su-exec

COPY entrypoint.sh /usr/local/bin/entrypoint.sh
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["/usr/sbin/zabbix_agent2", "--foreground", "-c", "/etc/zabbix/zabbix_agent2.conf"]
