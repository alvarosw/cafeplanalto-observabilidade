# Tempo do Cafe Planalto (172.20.99.24, etapa 5). Mesmo padrao do Loki: o binario estatico da imagem
# oficial 2.10.10 e copiado para uma base Alpine fixada (ip para o exec: e su-exec). Roda como uid 10001.
FROM grafana/tempo:2.10.10 AS oficial

FROM alpine:3.23.7

RUN apk add --no-cache iproute2 su-exec \
 && addgroup -S -g 10001 tempo \
 && adduser -S -D -H -u 10001 -G tempo -h /var/tempo tempo \
 && mkdir -p /var/tempo /etc/tempo \
 && chown -R 10001:10001 /var/tempo

COPY --from=oficial /tempo /usr/bin/tempo
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["-config.file=/etc/tempo/tempo.yaml"]
