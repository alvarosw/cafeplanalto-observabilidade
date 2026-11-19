# Prometheus do Cafe Planalto (172.20.99.20). Base oficial fixada; o entrypoint so troca de usuario.
# O exec: da topologia precisa de root (ip addr/route); o servico roda como nobody (setuidgid).
FROM prom/prometheus:v3.15.1

USER root
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["--config.file=/etc/prometheus/prometheus.yml", "--storage.tsdb.path=/prometheus", "--storage.tsdb.retention.time=30d", "--web.enable-lifecycle", "--web.external-url=http://localhost:9091"]
