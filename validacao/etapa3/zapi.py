#!/usr/bin/env python3
"""Chamada JSON-RPC a API do Zabbix (validacao etapa 3). Stdlib apenas.

Uso: python3 -I validacao/etapa3/zapi.py <metodo> '<params json>' [--raw]
Faz user.login (Admin, usuario padrao do laboratorio) e imprime a resposta completa.
Variavel ZBX_API sobrescreve o endpoint (padrao: http://localhost:8081/api_jsonrpc.php).
"""
import json
import os
import sys
import urllib.request

URL = os.environ.get("ZBX_API", "http://localhost:8081/api_jsonrpc.php")


def chamar(metodo, params, token=None):
    corpo = json.dumps({"jsonrpc": "2.0", "method": metodo, "params": params, "id": 1}).encode()
    cab = {"Content-Type": "application/json-rpc"}
    if token:
        cab["Authorization"] = "Bearer " + token
    req = urllib.request.Request(URL, data=corpo, headers=cab)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def login():
    r = chamar("user.login", {"username": "Admin", "password": "zabbix"})
    return r["result"]


if __name__ == "__main__":
    metodo = sys.argv[1]
    params = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    tok = login()
    resp = chamar(metodo, params, tok)
    print(json.dumps(resp, ensure_ascii=False, indent=1))
