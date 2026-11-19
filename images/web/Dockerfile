# Web da loja Cafe Planalto: nginx com modulo OpenTelemetry e njs (log em ms). No: web, 172.20.10.20.
FROM nginx:1.31.9-trixie-otel

# iproute2: o exec: da topologia usa o comando ip
RUN apt-get update \
 && apt-get install -y --no-install-recommends iproute2 iputils-ping curl \
 && rm -rf /var/lib/apt/lists/* \
 && rm -f /etc/nginx/conf.d/default.conf

COPY nginx.conf /etc/nginx/nginx.conf
COPY js/ /etc/nginx/js/
COPY loja/ /usr/share/nginx/html/

# Valida a configuracao no build (o nginx so sobe no contêiner)
RUN nginx -t

EXPOSE 80
