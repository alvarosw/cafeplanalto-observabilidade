# postgres_exporter do Cafe Planalto (172.20.10.30). DSN em DATA_SOURCE_NAME (topologia).
# O exec: precisa de root; o exporter roda como nobody (setuidgid).
FROM prometheuscommunity/postgres-exporter:v0.20.1

USER root
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
