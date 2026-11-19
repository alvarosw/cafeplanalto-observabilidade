#!/usr/bin/env python3
"""Ensaio de falhas do catalogo (Etapa 6). Injeta, mede, restaura e registra. Stdlib apenas.

Uso:  GF_PASS=... python3 -I validacao/etapa6/ensaio.py <TESTE> injetar|restaurar|limpo
  injetar   : espera linha de base limpa -> injeta -> mede Zabbix/Prometheus (poll a cada 5 s, max 5 min)
              -> medidas do pico -> capturas de tela.
  restaurar : restaura -> mede recuperacao no Zabbix e no Prometheus -> medidas pos-restauracao.
  limpo     : espera a linha de base limpa (Zabbix sem problemas, Prometheus sem alertas, 24/24 up)
              e roda make test-rede (ao fim de falhas de rede).
Saidas: evidencias/<TESTE>.txt (bruto, legivel) e evidencias/brutos/<TESTE>-*.json (estruturado).
Nao altera codigo, configuracao nem topologia; a unica escrita no lab e a injecao/restauracao do catalogo.
"""
import base64
import json
import os
import re
import statistics
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = "/home/albus/development/ifba/redes"
ETAPA = os.path.join(ROOT, "validacao", "etapa6")
EV = os.path.join(ETAPA, "evidencias")
BR = os.path.join(EV, "brutos")
ZAPI = os.path.join(ROOT, "validacao", "etapa3", "zapi.py")
PROM = "http://localhost:9091"
GRAF = "http://localhost:3000"
GF_AUTH = "admin:" + os.environ.get("GF_PASS", "")
POLL = 5
DET_MAX = 300
REC_MAX = 300
DET_EXTRA = 45
N_ALVOS = 24
ALVO_TICKET = re.compile(r"^SLO.*Ticket")
SEV = {0: "Nao classificado", 1: "Informacao", 2: "Atencao", 3: "Media", 4: "Alta", 5: "Desastre"}
DC = "docker exec clab-cafeplanalto-"
CAOS_ON = (DC + "node-api wget -qO- --header='Content-Type: application/json' "
           "--post-data='{\"latencia_ms\": 800}' http://localhost:8000/admin/caos")
CAOS_ERRO = (DC + "node-api wget -qO- --header='Content-Type: application/json' "
             "--post-data='{\"taxa_erro\": 0.2}' http://localhost:8000/admin/caos")
CAOS_OFF = (DC + "node-api wget -qO- --header='Content-Type: application/json' "
            "--post-data='{\"latencia_ms\": 0, \"taxa_erro\": 0}' http://localhost:8000/admin/caos")
CAOS_GET = DC + "node-api wget -qO- http://localhost:8000/admin/caos"
MAPA = "Café Planalto - Topologia"

AMOSTRAS = [
    'loja:latencia_p95:1m{rota="total"}',
    'loja:http_erros:ratio_rate1m{rota="total"}',
    'probe_success{job="blackbox-http"}',
    'probe_duration_seconds{job="blackbox-http"}',
    'probe_duration_seconds{job="blackbox-icmp"}',
    'probe_success{job="blackbox-dns"}',
    'up{job=~"blackbox.*"}',
    "pg_up",
    "slo:disponibilidade:orcamento_restante_ratio",
]

# ---------------------------------------------------------------- definicao dos testes
TESTES = {
    "F1": dict(
        requisito="Falha 1 - Queda do enlace WAN",
        descricao="Queda do enlace WAN (eth1 do r-filial)",
        inj=[DC + "r-filial ip link set eth1 down"],
        rest=[DC + "r-filial ip link set eth1 up"],
        zbx=[("Enlace WAN fora", "r-matriz"),
             ("SNMP do roteador da filial sem resposta", "r-filial"),
             ("Interface eth1: link down", "r-filial"),
             ("CP ICMP: host inacessivel por ICMP", "r-filial"),
             ("CP filial: loja inacessivel a partir da filial", "filial-local"),
             ("Proxy da filial sem comunicação", "zabbix-server")],
        prom=["SondaFilialInacessivel"],
        pico_cmds=[DC + "r-matriz ping -c 2 -W 2 10.0.0.2"],
        pico_pq=['up{job=~"blackbox.*"}', "count(up==1)"],
        pico_zitem=[("r-matriz", "cp.if.oper[eth1]"), ("r-filial", "cp.if.oper[eth1]")],
        capturas=[("zabbix", "F1-zabbix-mapa-queda.png", "map"),
                  ("grafana", "F1-grafana-cp-use-queda.png", "cp-use")],
        pos_hist=True,
    ),
    "F2": dict(
        requisito="Falha 2 - Rota estatica removida",
        descricao="Rota 172.20.20.0/24 removida do r-matriz (enlace fisico continua up)",
        inj=[DC + "r-matriz ip route del 172.20.20.0/24"],
        rest=[DC + "r-matriz ip route add 172.20.20.0/24 via 10.0.0.2"],
        zbx=[("Filial inacessível com enlace WAN ativo", "r-matriz"),
             ("CP ICMP: host inacessivel por ICMP", "cliente-carga")],
        prom=["SondaFilialInacessivel"],
        pico_cmds=[DC + "r-matriz ip route",
                   DC + "r-matriz ip route get 172.20.20.20",
                   DC + "node-web ping -c 2 -W 2 172.20.20.20",
                   DC + "r-matriz ping -c 2 -W 2 10.0.0.2",
                   DC + "sonda ping -c 2 -W 2 172.20.10.20",
                   DC + "cliente-carga curl -sS --max-time 5 -o /dev/null -w 'http=%{http_code}\\n' http://172.20.10.20/"],
        pico_pq=['up{job=~"blackbox.*"}'],
        pico_zitem=[("r-matriz", "cp.if.oper[eth1]")],
        capturas=[("zabbix", "F2-zabbix-problemas-rota.png", "problem"),
                  ("grafana", "F2-grafana-cp-use-rota.png", "cp-use")],
        pos_hist=False,
    ),
    "F3": dict(
        requisito="Falha 3 - Latencia e perda na WAN",
        descricao="netem 300 ms de atraso e 5% de perda na eth1 do r-filial",
        inj=[DC + "r-filial tc qdisc add dev eth1 root netem delay 300ms loss 5%"],
        rest=[DC + "r-filial tc qdisc del dev eth1 root"],
        zbx=[("Latência alta no enlace WAN", "r-filial"),
             ("Perda de pacotes no enlace WAN", "r-filial"),
             ("CP ICMP: latencia acima de 200 ms", "r-filial"),
             ("CP ICMP: perda de pacotes acima de 20%", "r-filial"),
             ("CP ICMP: latencia acima de 200 ms", "cliente-carga")],
        prom=["LatenciaWanAlta"],
        pico_cmds=[DC + "r-filial tc qdisc show dev eth1",
                   DC + "r-matriz ping -c 10 -W 3 10.0.0.2",
                   DC + "sonda ping -c 10 -W 3 10.0.0.1"],
        pico_pq=['probe_duration_seconds{job="blackbox-icmp"}', 'probe_duration_seconds{job="blackbox-http"}',
                 'probe_success{job="blackbox-http"}'],
        pico_zitem=[("r-filial", "icmppingsec"), ("r-filial", "icmppingloss"), ("r-filial", "icmpping"),
                    ("cliente-carga", "icmppingsec")],
        capturas=[("zabbix", "F3-zabbix-mapa-latencia.png", "map"),
                  ("grafana", "F3-grafana-cp-combinado-latencia.png", "cp-combinado")],
        pos_hist=False,
    ),
    "F4": dict(
        requisito="Falha 4 - Banco parado",
        descricao="docker stop do contêiner db (PostgreSQL)",
        inj=["docker stop clab-cafeplanalto-db"],
        rest=["docker start clab-cafeplanalto-db"],
        zbx=[("PostgreSQL: Service is down", "db"),
             ("Loja fora: cenario web falhou", "web")],
        prom=["PostgresForaDoAr", "TaxaErrosAlta"],
        pico_cmds=[DC + "node-web curl -s -o /dev/null -w 'health_matriz=%{http_code}\\n' http://172.20.10.21:8000/health",
                   DC + "node-web curl -s -o /dev/null -w 'loja_produtos_matriz=%{http_code}\\n' http://localhost/api/produtos",
                   DC + "cliente-carga curl -s -o /dev/null -w 'loja_produtos_filial=%{http_code}\\n' --max-time 8 http://loja.cafeplanalto.lab/api/produtos"],
        pico_pq=["pg_up", 'loja:http_erros:ratio_rate1m{rota="total"}', "sum(loja:http_requests:rate1m)"],
        pico_zitem=[],
        loki=['{servico="api", nivel="error"}', '{servico="db"}'],
        capturas=[("zabbix", "F4-zabbix-problemas-banco.png", "problem"),
                  ("grafana", "F4-grafana-cp-red-banco.png", "cp-red")],
        pos_hist=False,
    ),
    "F5": dict(
        requisito="Falha 5 - API lenta",
        descricao="Caos latencia_ms=800 na API",
        inj=[CAOS_ON],
        rest=[CAOS_OFF],
        zbx=[("Loja lenta: tempo de resposta acima de 0,5 s", "web")],
        prom=["LojaLenta"],
        pico_cmds=[CAOS_GET],
        pico_pq=['loja:latencia_p95:1m{rota="total"}', 'loja:latencia_p50:1m{rota="total"}',
                 'loja:latencia_p99:1m{rota="total"}'],
        pico_zitem=[("web", "web.test.time[Loja,Catalogo,resp]")],
        capturas=[("zabbix", "F5-zabbix-problemas-lenta.png", "problem"),
                  ("grafana", "F5-grafana-cp-red-latencia.png", "cp-red")],
        pos_hist=False,
    ),
    "F6": dict(
        requisito="Falha 6 - Erros na API",
        descricao="Caos taxa_erro=0.2 na API (20% das rotas de negocio respondem 500)",
        inj=[CAOS_ERRO],
        rest=[CAOS_OFF],
        zbx=[("Loja fora: cenario web falhou", "web")],
        prom=["TaxaErrosAlta"],
        pico_cmds=[CAOS_GET],
        pico_pq=['loja:http_erros:ratio_rate1m{rota="total"}', "slo:disponibilidade:burn_rate_5m",
                 "slo:disponibilidade:burn_rate_1h", "slo:disponibilidade:orcamento_restante_ratio",
                 "slo:latencia:orcamento_restante_ratio"],
        pico_zitem=[],
        loki=['{servico="api"} |= "\\"status\\": 500"'],
        capturas=[("grafana", "F6-grafana-cp-red-erros.png", "cp-red"),
                  ("grafana", "F6-grafana-cp-slo-erros.png", "cp-slo")],
        pos_hist=False,
    ),
    "F7": dict(
        requisito="Falha 7 - DNS fora",
        descricao="docker stop do contêiner dns (CoreDNS)",
        inj=["docker stop clab-cafeplanalto-dns"],
        rest=["docker start clab-cafeplanalto-dns"],
        zbx=[("CP DNS: loja.cafeplanalto.lab nao resolve", "api")],
        prom=["DnsFalhando"],
        pico_cmds=[DC + "cliente-carga dig +short +time=2 +tries=1 loja.cafeplanalto.lab",
                   DC + "cliente-carga curl -sS --max-time 8 -o /dev/null -w 'por_nome=%{http_code}\\n' http://loja.cafeplanalto.lab/",
                   DC + "cliente-carga curl -sS --max-time 8 -o /dev/null -w 'por_ip=%{http_code}\\n' http://172.20.10.20/"],
        pico_pq=['probe_success{job="blackbox-dns"}'],
        pico_zitem=[("api", "net.dns[172.20.10.10,loja.cafeplanalto.lab,A,2,1]")],
        capturas=[("grafana", "F7-grafana-cp-use-dns.png", "cp-use"),
                  ("zabbix", "F7-zabbix-problemas-dns.png", "problem")],
        pos_hist=False,
    ),
    "C1": dict(
        requisito="Combinacao 1 - Rota removida + banco parado",
        descricao="Falha 2 e falha 4 ao mesmo tempo: causa e sintoma",
        inj=["docker stop clab-cafeplanalto-db", DC + "r-matriz ip route del 172.20.20.0/24"],
        rest=[DC + "r-matriz ip route add 172.20.20.0/24 via 10.0.0.2", "docker start clab-cafeplanalto-db"],
        zbx=[("PostgreSQL: Service is down", "db"),
             ("Filial inacessível com enlace WAN ativo", "r-matriz"),
             ("Loja fora: cenario web falhou", "web"),
             ("CP ICMP: host inacessivel por ICMP", "cliente-carga")],
        prom=["PostgresForaDoAr", "SondaFilialInacessivel", "TaxaErrosAlta"],
        pico_cmds=[DC + "node-web curl -s -o /dev/null -w 'loja_produtos_matriz=%{http_code}\\n' http://localhost/api/produtos",
                   DC + "node-web curl -s -o /dev/null -w 'health_matriz=%{http_code}\\n' http://172.20.10.21:8000/health",
                   DC + "node-web ping -c 2 -W 2 172.20.20.20",
                   DC + "cliente-carga curl -sS --max-time 5 -o /dev/null -w 'filial_por_ip=%{http_code}\\n' http://172.20.10.20/"],
        pico_pq=["pg_up", 'up{job=~"blackbox.*"}', 'loja:http_erros:ratio_rate1m{rota="total"}'],
        pico_zitem=[],
        loki=['{servico="api", nivel="error"}'],
        capturas=[("grafana", "C1-grafana-cp-combinado.png", "cp-combinado"),
                  ("zabbix", "C1-zabbix-problemas.png", "problem")],
        pos_hist=False,
    ),
    "C2": dict(
        requisito="Combinacao 2 - WAN fora + API lenta",
        descricao="Falha 1 e falha 5 ao mesmo tempo: o que cada ferramenta ve",
        inj=[DC + "r-filial ip link set eth1 down", CAOS_ON],
        rest=[DC + "r-filial ip link set eth1 up", CAOS_OFF],
        zbx=[("Enlace WAN fora", "r-matriz"),
             ("Loja lenta: tempo de resposta acima de 0,5 s", "web"),
             ("Proxy da filial sem comunicação", "zabbix-server")],
        prom=["SondaFilialInacessivel", "LojaLenta"],
        pico_cmds=[CAOS_GET,
                   DC + "node-web curl -s -o /dev/null -w 'loja_matriz_s=%{time_total} http=%{http_code}\\n' http://localhost/api/produtos"],
        pico_pq=['up{job=~"blackbox.*"}', 'loja:latencia_p95:1m{rota="total"}'],
        pico_zitem=[("web", "web.test.time[Loja,Catalogo,resp]")],
        capturas=[("zabbix", "C2-zabbix-problemas.png", "problem"),
                  ("grafana", "C2-grafana-cp-combinado.png", "cp-combinado")],
        pos_hist=False,
    ),
}
# Mapa do Zabbix e a tela de problemas
ZBX_CAMINHO = {"map": "zabbix.php?action=map.view&sysmapid={id}", "problem": "zabbix.php?action=problem.view"}


# ---------------------------------------------------------------- utilitarios
def agora():
    return time.time()


def iso(t=None):
    return datetime.fromtimestamp(t or time.time(), timezone.utc).isoformat()


def parse_ts(s):
    m = re.match(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(\.\d+)?", s)
    base = datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    return base + (float("0" + m.group(2)) if m.group(2) else 0.0)


class Log:
    def __init__(self, teste, modo):
        self.path = os.path.join(EV, teste + ".txt")
        self.w(f"===== {teste} {modo} =====")

    def w(self, msg):
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(f"[{iso()}] {msg}\n")

    def bloco(self, titulo, texto):
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(f"[{iso()}] {titulo}\n{texto}\n")


def sh(cmd, log=None, timeout=120):
    try:
        p = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=timeout)
        rc, out = p.returncode, (p.stdout + p.stderr).strip()
    except subprocess.TimeoutExpired:
        rc, out = 124, "TIMEOUT"
    if log:
        log.bloco(f"$ {cmd}\n[exit={rc}]", out[-1500:])
    return {"cmd": cmd, "rc": rc, "out": out[-1500:]}


def zapi(metodo, params):
    p = subprocess.run(["python3", "-I", ZAPI, metodo, json.dumps(params)],
                       capture_output=True, text=True, timeout=120)
    r = json.loads(p.stdout)
    if "error" in r:
        raise RuntimeError("zabbix %s: %s" % (metodo, r["error"].get("data") or r["error"].get("message")))
    return r["result"]


def jget(url, auth=None):
    req = urllib.request.Request(url)
    if auth:
        req.add_header("Authorization", "Basic " + base64.b64encode(auth.encode()).decode())
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def pq(expr):
    d = jget(PROM + "/api/v1/query?" + urllib.parse.urlencode({"query": expr}))
    return [{"labels": s["metric"], "valor": float(s["value"][1])} for s in d["data"]["result"]]


def palertas():
    d = jget(PROM + "/api/v1/alerts")
    out = []
    for a in d["data"]["alerts"]:
        L = a["labels"]
        out.append({"alertname": L.get("alertname"), "state": a["state"],
                    "activeAt": parse_ts(a["activeAt"]) if a.get("activeAt") else None,
                    "valor": a.get("value"),
                    "labels": {k: v for k, v in L.items() if k in ("job", "instance", "alvo", "site", "rota", "sonda")}})
    return out


def zsnap():
    probs = zapi("problem.get", {"output": ["eventid", "objectid", "name", "severity", "clock", "r_clock", "suppressed"],
                                 "sortfield": "eventid", "sortorder": "ASC"})
    if not probs:
        return []
    tids = sorted({p["objectid"] for p in probs})
    trig = zapi("trigger.get", {"triggerids": tids, "output": ["triggerid", "value"], "selectHosts": ["host"],
                                "selectDependencies": ["triggerid", "description", "value"]})
    tmap = {t["triggerid"]: t for t in trig}
    out = []
    for p in probs:
        t = tmap.get(p["objectid"], {})
        ativas = [d["description"] for d in t.get("dependencies", []) if str(d.get("value")) == "1"]
        sev = int(p["severity"])
        out.append({"eventid": p["eventid"], "name": p["name"], "severity": sev, "sev_nome": SEV.get(sev, str(sev)),
                    "hosts": [h["host"] for h in t.get("hosts", [])], "clock": int(p["clock"]),
                    "r_clock": int(p["r_clock"]), "suprimido_api": str(p.get("suppressed")) == "1",
                    "dependencias_ativas": ativas, "suprimido_por_dependencia": bool(ativas)})
    return out


def zitem(host, key):
    return [{"host": host, "key": key, "name": i["name"], "lastvalue": i["lastvalue"], "lastclock": int(i["lastclock"]),
             "itemid": i["itemid"], "value_type": i["value_type"]}
            for i in zapi("item.get", {"host": host, "filter": {"key_": key}, "webitems": True,
                                       "output": ["itemid", "name", "key_", "lastvalue", "lastclock", "value_type"]})]


def loki(query, desde_ns, ate_ns, limite=30):
    url = GRAF + "/api/datasources/proxy/uid/loki/loki/api/v1/query_range?" + urllib.parse.urlencode(
        {"query": query, "start": str(desde_ns), "end": str(ate_ns), "limit": str(limite), "direction": "backward"})
    d = jget(url, auth=GF_AUTH)
    linhas = []
    for s in d["data"]["result"]:
        for ts, line in s["values"]:
            linhas.append({"ts": int(ts) / 1e9, "labels": {k: v for k, v in s["stream"].items() if k in ("servico", "nivel", "container")}, "linha": line[:400]})
    linhas.sort(key=lambda x: x["ts"])
    return linhas


RESIDUAL_PROM = re.compile(r"^SLO.*(Ticket|Queima)")
RESIDUAL_ZBX = {"PostgreSQL: Service has been restarted (uptime < 10m)"}


def caos_zero():
    r = sh(CAOS_GET, timeout=30)
    try:
        d = json.loads(r["out"].splitlines()[-1])
        return d.get("latencia_ms") == 0 and float(d.get("taxa_erro", 1)) == 0.0, d
    except Exception:
        return False, r["out"][-200:]


def limpo_agora():
    zs = zsnap()
    pa_all = palertas()
    pa = [a for a in pa_all if not RESIDUAL_PROM.match(a["alertname"] or "")]
    pa_res = [a for a in pa_all if RESIDUAL_PROM.match(a["alertname"] or "")]
    zs_dir = [p for p in zs if p["name"] not in RESIDUAL_ZBX]
    zs_res = [p for p in zs if p["name"] in RESIDUAL_ZBX]
    up0 = pq("up == 0")
    probe0 = pq("probe_success == 0")
    nup = pq("count(up==1)")
    total_up = int(nup[0]["valor"]) if nup else 0
    caos_ok, caos_val = caos_zero()
    ok = (not zs_dir) and (not pa) and (not up0) and (not probe0) and total_up == N_ALVOS and caos_ok
    return ok, {"zbx_abertos": [(p["name"], p["hosts"], p["sev_nome"]) for p in zs_dir],
                "prom_ativos": [(a["alertname"], a["state"]) for a in pa],
                "up_zero": [u["labels"] for u in up0],
                "probe_zero": [u["labels"] for u in probe0],
                "alvos_up": total_up, "caos": caos_val,
                "residuais": {"zbx": [(p["name"], p["hosts"]) for p in zs_res],
                              "prom": [(a["alertname"], a["state"]) for a in pa_res]}}


def esperar_limpo(log, timeout):
    t_ini = agora()
    ult = None
    while True:
        ok, estado = limpo_agora()
        if estado != ult:
            log.w(f"linha de base: ok={ok} {json.dumps(estado, ensure_ascii=False)}")
            ult = estado
        if ok or agora() - t_ini > timeout:
            return ok, estado, round(agora() - t_ini, 1)
        time.sleep(POLL)


def casa(p, pat):
    return pat[0] in p["name"] and (pat[1] is None or pat[1] in p["hosts"])


def capturar(teste, lista, log):
    feitas = []
    for tipo, arq, alvo in lista:
        if tipo == "grafana":
            cmd = ["docker", "run", "--rm", "--entrypoint", "node", "--network", "host", "--shm-size=1g",
                   "-e", "GF_PASS", "-e", "ALTURA=1400", "-v", ETAPA + ":/work", "mcp-hub-playwright:latest",
                   "/work/screenshot.js", GRAF, "/work/evidencias/" + arq,
                   "d/%s?orgId=1&from=now-30m&to=now&kiosk" % alvo, "15000"]
            nome = "grafana " + alvo
        else:
            mid = None
            if alvo == "map":
                m = zapi("map.get", {"output": ["sysmapid"], "filter": {"name": [MAPA]}})
                mid = m[0]["sysmapid"]
            caminho = ZBX_CAMINHO[alvo].format(id=mid)
            cmd = ["docker", "run", "--rm", "--entrypoint", "node", "--network", "host", "--shm-size=1g",
                   "-v", ETAPA + ":/work", "mcp-hub-playwright:latest", "/work/screenshot_zabbix.js",
                   "http://localhost:8081", "/work/evidencias/" + arq, caminho, "6000"]
            nome = "zabbix " + alvo
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
            rc, out = p.returncode, (p.stdout + p.stderr).strip()
        except subprocess.TimeoutExpired:
            rc, out = 124, "TIMEOUT"
        log.w(f"captura {nome} -> evidencias/{arq} rc={rc} {out[-300:]}")
        feitas.append({"arquivo": "evidencias/" + arq, "rc": rc, "ok": rc == 0 and "screenshot_ok" in out})
    sh("sudo -n chown -R albus:albus " + ETAPA, log)
    return feitas


def amostrar(n, fase, serie, log):
    for _ in range(n):
        ts = agora()
        for expr in AMOSTRAS:
            try:
                serie.append({"t": ts, "fase": fase, "expr": expr, "valores": pq(expr)})
            except Exception as e:  # registra e segue
                log.w(f"erro amostra {expr}: {e}")
        time.sleep(POLL)


def detectar(teste, cfg, log, t0, serie):
    zvistos, pvist, ult_z, ult_p = {}, {}, None, None
    ok_em = None
    fim = t0 + DET_MAX
    while True:
        ts = agora()
        try:
            zs = zsnap()
            for p in zs:
                if p["eventid"] not in zvistos:
                    zvistos[p["eventid"]] = dict(p, visto_em=ts)
                    log.w(f"ZBX novo problema: sev={p['sev_nome']} hosts={p['hosts']} nome={p['name']} "
                          f"clock={p['clock']} suprimido_dep={p['suprimido_por_dependencia']} deps_ativas={p['dependencias_ativas']}")
            atual = sorted(p["eventid"] for p in zs)
            if atual != ult_z:
                log.w(f"ZBX abertos agora={len(zs)}")
                ult_z = atual
        except Exception as e:
            log.w(f"erro zabbix: {e}")
        try:
            pa = palertas()
            for a in pa:
                d = pvist.setdefault(a["alertname"], {"labels": a["labels"]})
                if a["state"] not in d:
                    d[a["state"]] = ts
                if a["activeAt"] and "activeAt" not in d:
                    d["activeAt"] = a["activeAt"]
            est = sorted((a["alertname"], a["state"]) for a in pa)
            if est != ult_p:
                log.w("PROM alertas: " + "; ".join(f"{n}={s}" for n, s in est))
                ult_p = est
        except Exception as e:
            log.w(f"erro prom: {e}")
        for expr in AMOSTRAS:
            try:
                serie.append({"t": ts, "fase": "falha", "expr": expr, "valores": pq(expr)})
            except Exception as e:
                log.w(f"erro amostra {expr}: {e}")
        todos_z = all(any(casa(p, pat) for p in zvistos.values()) for pat in cfg["zbx"])
        todos_p = all("firing" in pvist.get(n, {}) for n in cfg["prom"])
        if todos_z and todos_p and ok_em is None:
            ok_em = ts
            log.w("todos os itens esperados observados; mais %ds de observacao" % DET_EXTRA)
        if ok_em is not None and ts - ok_em >= DET_EXTRA:
            break
        if ts >= fim:
            log.w("tempo maximo de deteccao atingido")
            break
        time.sleep(POLL)
    return zvistos, pvist


def resumo_det(t0, cfg, zvistos, pvist):
    z = {}
    for pat in cfg["zbx"]:
        ach = [p for p in zvistos.values() if casa(p, pat)]
        chave = f"{pat[0]} @ {pat[1] or '*'}"
        if ach:
            f = min(ach, key=lambda p: p["clock"])
            z[chave] = {"deteccao_s": f["clock"] - t0, "severidade": f["sev_nome"], "hosts": f["hosts"],
                        "suprimido_por_dependencia": f["suprimido_por_dependencia"],
                        "dependencias_ativas": f["dependencias_ativas"], "eventids": [p["eventid"] for p in ach]}
        else:
            z[chave] = {"deteccao_s": None}
    p = {}
    for n in cfg["prom"]:
        d = pvist.get(n, {})
        p[n] = {"pending_s": (d["activeAt"] - t0) if d.get("activeAt") else None,
                "pending_obs_s": (d["pending"] - t0) if "pending" in d else None,
                "firing_obs_s": (d["firing"] - t0) if "firing" in d else None,
                "activeAt_firing_s": (d["activeAt"] - t0) if ("firing" in d and d.get("activeAt")) else None}
    return z, p


def estatistica(vals):
    if not vals:
        return None
    v = sorted(vals)
    p95 = v[min(len(v) - 1, int(round(0.95 * (len(v) - 1))))]
    return {"n": len(v), "min": round(v[0], 4), "mediana": round(statistics.median(v), 4), "p95": round(p95, 4),
            "max": round(v[-1], 4)}


def serie_resumo(serie):
    out = {}
    for expr in AMOSTRAS:
        for fase in ("base", "falha"):
            vals = []
            for s in serie:
                if s["expr"] == expr and s["fase"] == fase:
                    vals += [v["valor"] for v in s["valores"]]
            if vals:
                out[f"{expr} [{fase}]"] = estatistica(vals)
    return out


def medir(lista_cmd, lista_pq, lista_zitem, log):
    return {"cmds": [sh(c, log, timeout=60) for c in lista_cmd],
            "pq": {e: pq(e) for e in lista_pq},
            "zitem": {f"{h}:{k}": zitem(h, k) for h, k in lista_zitem}}


def salvar(nome, obj):
    with open(os.path.join(BR, nome), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, default=str)


# ---------------------------------------------------------------- fases
def injetar(teste, cfg):
    log = Log(teste, "injetar")
    log.w(f"Requisito: {cfg['requisito']} | {cfg['descricao']}")
    ok, estado, espera = esperar_limpo(log, 480)
    log.w(f"linha de base antes da injecao: ok={ok} espera={espera}s")
    if not ok:
        log.w("ABORTADO: linha de base nao esta limpa")
        print("ABORT baseline", json.dumps(estado, ensure_ascii=False))
        return 2
    serie = []
    log.w("amostra da linha de base (6 polls, ~30 s)")
    amostrar(6, "base", serie, log)
    pre_pq = {e: pq(e) for e in AMOSTRAS}
    t0 = agora()
    log.w(f"INJECAO em t0={iso(t0)}")
    inj = [sh(c, log) for c in cfg["inj"]]
    try:
        return _pos_injecao(teste, cfg, log, t0, serie, inj, estado, espera, pre_pq)
    except BaseException as ex:
        log.w(f"ERRO apos injecao: {ex!r}; restauracao de emergencia")
        for c in cfg["rest"]:
            sh(c, log)
        raise


def _pos_injecao(teste, cfg, log, t0, serie, inj, estado, espera, pre_pq):
    zvistos, pvist = detectar(teste, cfg, log, t0, serie)
    z, p = resumo_det(t0, cfg, zvistos, pvist)
    pico = {"abertos": zsnap(), "prom_alertas": palertas()}
    pico["medidas"] = medir(cfg["pico_cmds"], cfg["pico_pq"], cfg["pico_zitem"], log)
    if cfg.get("loki"):
        fim_ns = int(agora() * 1e9)
        ini_ns = int((t0 - 60) * 1e9)
        pico["loki"] = {q: loki(q, ini_ns, fim_ns) for q in cfg["loki"]}
        for q, linhas in pico["loki"].items():
            log.w(f"LOKI {q}: {len(linhas)} linhas (mostrando ate 5)")
            for l in linhas[:5]:
                log.w(f"   {l['labels']} {l['linha']}")
    log.bloco("PICO - problemas abertos (Zabbix)", json.dumps(pico["abertos"], ensure_ascii=False, indent=1))
    log.bloco("PICO - alertas Prometheus", json.dumps(pico["prom_alertas"], ensure_ascii=False, indent=1))
    capt = capturar(teste, cfg["capturas"], log)
    salvar(f"{teste}-injetar.json", {
        "teste": teste, "t0": t0, "t0_iso": iso(t0), "inj": inj, "linha_base": estado, "espera_base_s": espera,
        "pre_pq": pre_pq, "zabbix_deteccao": z, "prom_tempos": p, "pico": pico, "capturas": capt,
        "serie_resumo": serie_resumo(serie),
        "zabbix_vistos": list(zvistos.values()),
    })
    log.w("FIM injetar")
    print("OK injetar", teste)
    return 0


def restaurar(teste, cfg):
    log = Log(teste, "restaurar")
    dados = json.load(open(os.path.join(BR, f"{teste}-injetar.json"), encoding="utf-8"))
    t0 = dados["t0"]
    eventids = {e for v in dados["zabbix_deteccao"].values() for e in v.get("eventids", [])}
    t_r = agora()
    log.w(f"RESTAURACAO em t_r={iso(t_r)} (t_r - t0 = {t_r - t0:.1f}s)")
    rest = [sh(c, log) for c in cfg["rest"]]
    rec_z, rec_p, ult = {}, {}, None
    fechado_ts = {}
    fim = t_r + REC_MAX
    while True:
        ts = agora()
        zs = zsnap()
        abertos = {p["eventid"] for p in zs}
        fech = [e for e in eventids if e not in abertos and e not in fechado_ts]
        for e in fech:
            fechado_ts[e] = ts
        if fech:
            try:
                rr = zapi("problem.get", {"eventids": fech, "recent": True, "output": ["eventid", "r_clock", "name"]})
                for r in rr:
                    rec_z[r["eventid"]] = {"r_clock": int(r["r_clock"]), "name": r["name"]}
            except Exception as ex:
                log.w(f"erro r_clock: {ex}")
            log.w(f"ZBX resolvido(s): {fech}")
        pa = palertas()
        nomes_ativos = {a["alertname"] for a in pa}
        for n in cfg["prom"]:
            if n not in nomes_ativos and n not in rec_p:
                rec_p[n] = ts
                log.w(f"PROM {n} saiu de ativos")
        est = (len(zs), tuple(sorted(nomes_ativos)))
        if est != ult:
            log.w(f"estado: zbx_abertos={len(zs)} prom_ativos={sorted(nomes_ativos)}")
            ult = est
        if all(e in fechado_ts for e in eventids) and all(n in rec_p for n in cfg["prom"]):
            break
        if ts >= fim:
            log.w("tempo maximo de recuperacao atingido")
            break
        time.sleep(POLL)
    rec = {"zabbix": {}, "prom": {}}
    for e in eventids:
        info = rec_z.get(e, {})
        rc = info.get("r_clock")
        rec["zabbix"][e] = {"nome": info.get("name"), "recuperacao_s_r_clock": (rc - t_r) if rc else None,
                            "recuperacao_s_poll": (fechado_ts[e] - t_r) if e in fechado_ts else None}
    for n in cfg["prom"]:
        rec["prom"][n] = {"recuperacao_s_poll": (rec_p[n] - t_r) if n in rec_p else None}
    medidas_pos = {}
    if cfg.get("pos_hist"):
        medidas_pos["historico_filial_local"] = historico_filial_local(t0, t_r, log)
    medidas_pos["pq"] = {e: pq(e) for e in AMOSTRAS}
    salvar(f"{teste}-restaurar.json", {"teste": teste, "t_r": t_r, "t_r_iso": iso(t_r), "rest": rest,
                                       "recuperacao": rec, "pos": medidas_pos,
                                       "zabbix_abertos_apos_recuperacao": zsnap()})
    log.w("FIM restaurar")
    print("OK restaurar", teste)
    return 0


def historico_filial_local(t0, t_r, log):
    """Bonus proxy: item do filial-local coletado pelo proxy durante a queda, depois do catch-up."""
    it = zitem("filial-local", "icmpping[172.20.20.1]")
    if not it:
        return {"erro": "item nao encontrado"}
    it = it[0]
    limite = t_r + 240
    hist = []
    while True:
        hist = zapi("history.get", {"itemids": [it["itemid"]], "history": int(it["value_type"]),
                                    "time_from": int(t0 - 120), "time_till": int(t_r + 60),
                                    "output": ["clock", "value"], "sortfield": "clock", "sortorder": "ASC"})
        if hist and int(hist[-1]["clock"]) >= t_r - 30:
            break
        if agora() > limite:
            break
        log.w("aguardando catch-up do proxy (historico ainda nao chegou ate o fim da queda)")
        time.sleep(POLL)
    clocks = [int(h["clock"]) for h in hist]
    na_queda = [c for c in clocks if t0 <= c <= t_r]
    gaps = [b - a for a, b in zip(clocks, clocks[1:]) if t0 - 10 <= a and b <= t_r + 10]
    res = {"item": it["name"], "key": it["key"], "janela": [iso(t0 - 120), iso(t_r + 60)],
           "pontos_total": len(clocks), "pontos_na_queda": len(na_queda),
           "maior_intervalo_na_queda_s": max(gaps) if gaps else None,
           "primeiro_ponto_s_depois_t0": (clocks[0] - t0) if clocks else None,
           "ultimo_ponto_s_antes_t_r": (t_r - clocks[-1]) if clocks else None,
           "valores_na_queda": sorted({h["value"] for h in hist if t0 <= int(h["clock"]) <= t_r}),
           "amostras": [{"clock": int(h["clock"]), "iso": iso(int(h["clock"])), "value": h["value"]} for h in hist[:400]]}
    log.bloco("HISTORICO filial-local (proxy)", json.dumps({k: v for k, v in res.items() if k != "amostras"}, ensure_ascii=False, indent=1))
    return res


def limpo(teste, cfg):
    log = Log(teste, "limpo")
    ok, estado, espera = esperar_limpo(log, 480)
    rede = None
    if ok:
        r = sh("make -C " + ROOT + " test-rede", log, timeout=300)
        rede = {"rc": r["rc"], "tail": r["out"][-300:]}
    log.w(f"linha de base limpa={ok} espera={espera}s test-rede={rede}")
    salvar(f"{teste}-limpo.json", {"teste": teste, "ok": ok, "espera_s": espera, "estado": estado, "test_rede": rede})
    print("LIMPO" if ok else "NAO LIMPO", teste, espera)
    return 0 if ok else 3


if __name__ == "__main__":
    t = sys.argv[1]
    modo = sys.argv[2]
    if t not in TESTES:
        print("teste desconhecido", t)
        sys.exit(1)
    cfg = TESTES[t]
    if modo == "injetar":
        sys.exit(injetar(t, cfg))
    elif modo == "restaurar":
        sys.exit(restaurar(t, cfg))
    elif modo == "limpo":
        sys.exit(limpo(t, cfg))
    else:
        print("modo desconhecido")
        sys.exit(1)
