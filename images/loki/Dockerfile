# Loki do Cafe Planalto (172.20.99.23, etapa 5). A imagem oficial 3.7.9 nao tem shell (so o binario
# estatico), entao o binario e copiado para uma base Alpine fixada, que traz o comando ip (exec: da
# topologia) e o su-exec. O entrypoint roda como root so ate o exec: configurar a rede; o Loki segue
# como uid 10001 (usuario da imagem oficial).
FROM grafana/loki:3.7.9 AS oficial

FROM alpine:3.23.7

RUN apk add --no-cache iproute2 su-exec \
 && addgroup -S -g 10001 loki \
 && adduser -S -D -H -u 10001 -G loki -h /loki loki \
 && mkdir -p /loki /etc/loki \
 && chown -R 10001:10001 /loki

COPY --from=oficial /usr/bin/loki /usr/bin/loki
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["-config.file=/etc/loki/loki.yml"]
