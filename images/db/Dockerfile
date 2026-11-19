# Banco da loja Cafe Planalto (PostgreSQL 16). No: db, com network-mode: container:ns-db.
# Credenciais de LABORATORIO vem do env da topologia (POSTGRES_USER/PASSWORD/DB).
FROM postgres:16-alpine

# iproute2: o exec: da topologia usa o comando ip
RUN apk add --no-cache iproute2

# Scripts executados na primeira inicializacao do volume (ordem alfabetica)
COPY init/ /docker-entrypoint-initdb.d/
RUN chmod 0755 /docker-entrypoint-initdb.d/*.sh

# pg_stat_statements: estatistica de consultas para o monitoramento (opcional, etapa 3/4)
CMD ["postgres", "-c", "shared_preload_libraries=pg_stat_statements"]
