# Alloy do Cafe Planalto (172.20.99.25, etapa 5). O binario glibc da imagem oficial (grafana/alloy:v1.21.3,
# Ubuntu) e copiado para uma base Debian fixada, que traz o comando ip (exec: da topologia). O Ubuntu nao
# e usado como base porque o mirror de apt do Ubuntu nao responde neste host (Debian responde).
# O entrypoint roda como root so ate o exec: configurar a rede; o Alloy segue como uid 473 (alloy).
FROM grafana/alloy:v1.21.3 AS oficial

FROM debian:trixie-20261020-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends iproute2 \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd -g 473 alloy \
 && useradd -u 473 -g 473 -d /var/lib/alloy -M -s /usr/sbin/nologin alloy \
 && mkdir -p /var/lib/alloy/data /etc/alloy \
 && chown -R 473:473 /var/lib/alloy

COPY --from=oficial /bin/alloy /bin/alloy
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["run", "--server.http.listen-addr=0.0.0.0:12345", "--storage.path=/var/lib/alloy/data", "/etc/alloy/config.alloy"]
