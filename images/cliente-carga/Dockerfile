# Cliente de carga da filial (nó cliente-carga, 172.20.20.20). Gera trafego continuo para a loja pela WAN.
FROM grafana/k6:2.4.0

# Root: o exec: da topologia configura rede e /etc/resolv.conf (exige root e NET_ADMIN).
# iproute2: comando ip do exec. curl e bind-tools (dig) para testes manuais e make test-rede.
USER root
RUN apk add --no-cache iproute2 curl bind-tools

COPY carga.js /opt/carga/carga.js
COPY carga.sh /usr/local/bin/carga.sh
RUN chmod 0755 /usr/local/bin/carga.sh

ENV K6_NO_USAGE_REPORT=true \
    K6_NO_COLOR=true

ENTRYPOINT ["/bin/sh", "/usr/local/bin/carga.sh"]
