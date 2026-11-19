# nginx-prometheus-exporter do Cafe Planalto (172.20.10.31). Le o stub_status da loja.
# A imagem oficial nao tem shell (nao serve ao exec:), entao o binario estatico e copiado para
# uma base Alpine com iproute2. Roda como uid 1001 (usuario da imagem oficial).
FROM nginx/nginx-prometheus-exporter:1.5.3 AS oficial
FROM alpine:3.20

RUN apk add --no-cache iproute2 su-exec
COPY --from=oficial /usr/bin/nginx-prometheus-exporter /usr/bin/nginx-prometheus-exporter
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["-nginx.scrape-uri=http://172.20.10.20/nginx_status"]
