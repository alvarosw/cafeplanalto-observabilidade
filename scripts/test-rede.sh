#!/bin/sh
# Checagem rapida do laboratorio Cafe Planalto (Etapa 1).
# Requer o lab no ar (make up). Nao altera nada.
C="docker exec clab-cafeplanalto"
FALHAS=0

check() { # $1 = descricao, resto = comando
    desc="$1"; shift
    if "$@" >/dev/null 2>&1; then echo "[ OK ] $desc"; else echo "[FALHA] $desc"; FALHAS=$((FALHAS+1)); fi
}

# Conectividade entre LANs (ping)
check "servicos -> filial (web -> cliente-carga)"   $C-web ping -c1 -W2 172.20.20.20
check "gerencia -> servicos (prometheus -> web)"    $C-prometheus ping -c1 -W2 172.20.10.20
check "filial -> gerencia (cliente-carga -> grafana)" $C-cliente-carga ping -c1 -W2 172.20.99.22
check "WAN (cliente-carga -> r-matriz 10.0.0.1)"    $C-cliente-carga ping -c1 -W2 10.0.0.1

# DNS interno
check "DNS loja.cafeplanalto.lab -> 172.20.10.20"   sh -c "docker exec clab-cafeplanalto-cliente-carga dig +short loja.cafeplanalto.lab | grep -qx 172.20.10.20"
check "DNS prometheus.cafeplanalto.lab"             sh -c "docker exec clab-cafeplanalto-cliente-carga dig +short prometheus.cafeplanalto.lab | grep -qx 172.20.99.20"

# Roteamento
check "traceroute filial -> web passa por 10.0.0.1" sh -c "docker exec clab-cafeplanalto-cliente-carga traceroute -n -w 2 -q 1 172.20.10.20 | grep -q 10.0.0.1"

echo
if [ "$FALHAS" -eq 0 ]; then echo "Todos os testes passaram."; else echo "$FALHAS teste(s) falharam."; exit 1; fi
