# Banco do Zabbix (PostgreSQL 16). No: zabbix-db, 172.20.99.12 (LAN Gerencia).
# Credenciais de LABORATORIO vem do env da topologia (POSTGRES_USER/PASSWORD/DB).
FROM postgres:16-alpine

# iproute2: o exec: da topologia usa o comando ip
RUN apk add --no-cache iproute2

# Scripts da primeira inicializacao (ordem alfabetica): restringe o pg_hba
COPY init/ /docker-entrypoint-initdb.d/
RUN chmod 0755 /docker-entrypoint-initdb.d/*.sh
