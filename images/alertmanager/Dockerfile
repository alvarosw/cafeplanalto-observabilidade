# Alertmanager do Cafe Planalto (172.20.99.21). Gera a configuracao na inicializacao a partir do
# modelo versionado (alertmanager/alertmanager.yml.tmpl) e as variaveis SMTP do .env.
FROM prom/alertmanager:v0.34.2

USER root
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["--config.file=/etc/alertmanager/alertmanager.yml", "--storage.path=/alertmanager", "--web.external-url=http://localhost:9093"]
