#!/usr/bin/env python3
"""Provisionamento do Zabbix do Cafe Planalto (apenas biblioteca padrao, JSON-RPC).

Modos:
  provisionar  (padrao) aplica a configuracao versionada em zabbix/config/<etapa>/
  exportar     exporta templates, hosts, grupos e mapa para zabbix/export/

Ordem por etapa (cada passo e idempotente):
  1. proxies.json                  (API: proxy.create se faltar)
  2. *.yaml (exceto mapa-*.yaml)   (configuration.import: grupos, templates, hosts)
  3. vincular-proxy.json, desativar-hosts.json (API)
  4. extras.json                   (API: cenario web, itens e triggers de host; espera itens LLD)
  5. dependencias.json             (API: dependencias entre triggers)
  6. mapa-*.yaml                   (configuration.import: mapas, dependem das triggers)
  7. notificacao.json              (API: midia de e-mail, usuario, acao; so com variaveis de ambiente)
  8. dashboard.json                (API: dashboard global, por nome)

Por que API para (4), (5), (7), (8): o YAML de import desta versao nao aceita triggers
de host (fora de item), nao define dependencias de triggers herdadas de template, nao
cria midias, acoes nem dashboards globais. Tudo o que o YAML faz continua no YAML.

Garantias:
  - configuration.import e enviado UMA vez, com timeout longo. Nunca e reenviado: se o cliente
    desistir (sem resposta), o provisionador aguarda a importacao concluir (objetos presentes e
    contagens estaveis). Reenviar cria hosts duplicados (nao ha indice unico em hosts.host).
  - Antes de cada importacao, aborta se houver hosts duplicados pelo nome tecnico.
  - Objetos criados por descoberta LLD (cp.if.*) sao aguardados com limite claro (LIMITE_LLD_S).
  - Falha em qualquer passo: rc 1 e mensagem com a etapa e o passo que falhou.

Uso (dentro do contêiner descartavel, ver Makefile):
  python3 -I /zabbix/provisionar.py --url http://172.30.0.200:8080 --modo provisionar
"""
import argparse
import glob
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__))

PRIORIDADE = {"NOT_CLASSIFIED": 0, "INFORMATION": 1, "WARNING": 2,
              "AVERAGE": 3, "HIGH": 4, "DISASTER": 5}
TIPO_ITEM = {"AGENT": 0, "INTERNAL": 5}
TIPO_VALOR = {"UNSIGNED": 3, "FLOAT": 0, "TEXT": 4}
SEGURANCA = {"NONE": 0, "STARTTLS": 1, "SSL": 2}
TIPO_CAMPO = {"int": 0, "str": 1, "grupo": 2, "host": 3, "item": 4, "mapa": 8}

# Tempo maximo de UMA chamada configuration.import (import grande, servidor frio). Sem reenvio.
TIMEOUT_IMPORT_S = 900
# Tempo maximo para um item criado por descoberta LLD (cp.if.*) aparecer, e para uma importacao
# cujo retorno se perdeu concluir (verificada por poll).
LIMITE_LLD_S = 600


class ErroApi(Exception):
    pass


class ErroTransporte(ErroApi):
    """Sem resposta valida (tempo esgotado, conexao, HTML de erro do proxy).

    O servidor PODE ter processado a chamada: nao reenviar operacoes nao idempotentes.
    """


def nomes_esperados(fonte):
    """Nomes de hosts e templates declarados num YAML de import (para conferir a importacao)."""
    hosts = re.findall(r"^\s+- host: (\S+)\s*$", fonte, re.M)
    templates = [t.strip("'\"") for t in re.findall(r"^\s+template: (.+?)\s*$", fonte, re.M)]
    return sorted(set(hosts)), sorted(set(templates))


class Zabbix:
    def __init__(self, url, usuario, senha):
        self.endpoint = url.rstrip("/") + "/api_jsonrpc.php"
        self.usuario = usuario
        self.senha = senha
        self.token = None
        self._id = 0

    def chamar(self, metodo, params, autenticar=True, timeout=30):
        self._id += 1
        corpo = json.dumps({"jsonrpc": "2.0", "method": metodo,
                            "params": params, "id": self._id}).encode()
        cabecalhos = {"Content-Type": "application/json-rpc"}
        if autenticar and self.token:
            cabecalhos["Authorization"] = "Bearer " + self.token
        req = urllib.request.Request(self.endpoint, data=corpo, headers=cabecalhos)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                resposta = json.loads(resp.read().decode())
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise ErroTransporte(f"{metodo}: falha de transporte: {e}")
        if "error" in resposta:
            e = resposta["error"]
            raise ErroApi(f"{metodo}: {e.get('message')} {e.get('data', '')}")
        return resposta["result"]

    def aguardar(self, limite_s):
        """Espera a API responder e aceitar o login (ate limite_s segundos)."""
        inicio = time.time()
        ultimo = ""
        while time.time() - inicio < limite_s:
            try:
                self.chamar("apiinfo.version", [], autenticar=False)
                self.token = self.chamar("user.login",
                                         {"username": self.usuario, "password": self.senha},
                                         autenticar=False)
                return
            except ErroApi as e:
                ultimo = str(e)
                time.sleep(5)
        raise SystemExit(f"API do Zabbix nao ficou pronta em {limite_s} s: {ultimo}")

    def verificar_duplicatas(self):
        """Aborta se houver hosts com o mesmo nome tecnico (nao ha correcao automatica)."""
        hosts = self.chamar("host.get", {"output": ["hostid", "host"]})
        por_nome = {}
        for h in hosts:
            por_nome.setdefault(h["host"], []).append(h["hostid"])
        dup = {n: ids for n, ids in por_nome.items() if len(ids) > 1}
        if dup:
            linhas = [f"   {n}: hostids {', '.join(sorted(ids))}" for n, ids in sorted(dup.items())]
            raise ErroApi("hosts duplicados pelo nome tecnico; abortado antes de importar:\n"
                          + "\n".join(linhas)
                          + "\n   Correcao: make down && make up (recria o laboratorio do zero)."
                          " O provisionador nao escolhe qual copia manter.")

    def _ocorrencias(self, nome, tipo):
        if tipo == "host":
            r = self.chamar("host.get", {"output": ["hostid"], "filter": {"host": [nome]}})
        else:
            r = self.chamar("template.get", {"output": ["templateid"], "filter": {"host": [nome]}})
        return len(r)

    def aguardar_importacao(self, arq, hosts, templates, limite_s=LIMITE_LLD_S):
        """Verifica (sem reenviar) que uma importacao concluiu: objetos esperados existem uma
        unica vez e as contagens totais ficam estaveis em duas leituras seguidas."""
        inicio = time.time()
        anterior = None
        estaveis = 0
        ultimo = "nenhuma leitura feita"
        while time.time() - inicio < limite_s:
            try:
                pendentes = []
                for tipo, nomes in (("host", hosts), ("template", templates)):
                    for n in nomes:
                        c = self._ocorrencias(n, tipo)
                        if c > 1:
                            raise ErroApi(f"importacao de {arq} criou {c} copias de {tipo} {n}")
                        if c == 0:
                            pendentes.append(f"{tipo} {n}")
                assinatura = (self.chamar("host.get", {"countOutput": True}),
                              self.chamar("template.get", {"countOutput": True}),
                              self.chamar("trigger.get", {"countOutput": True}))
            except ErroTransporte as e:
                ultimo = str(e)
                estaveis, anterior = 0, None
                time.sleep(10)
                continue
            if pendentes:
                estaveis, anterior = 0, None
                ultimo = f"faltam {len(pendentes)} objeto(s), ex.: {pendentes[0]}"
            elif assinatura == anterior:
                estaveis += 1
                if estaveis >= 2:
                    print(f"   importacao {arq} confirmada por verificacao (objetos presentes, contagens estaveis)")
                    return
            else:
                estaveis, anterior = 0, assinatura
            time.sleep(10)
        raise ErroApi(f"importacao de {arq} sem conclusao confirmada em {limite_s} s: {ultimo}")

    def importar(self, caminho):
        """configuration.import em UMA chamada. Sem reenvio: ver aguardar_importacao."""
        with open(caminho, encoding="utf-8") as f:
            fonte = f.read()
        self.verificar_duplicatas()
        esperados_hosts, esperados_templates = nomes_esperados(fonte)
        regras_cria_atualiza = {"createMissing": True, "updateExisting": True}
        regras = {
            "template_groups": regras_cria_atualiza,
            "host_groups": regras_cria_atualiza,
            "templates": regras_cria_atualiza,
            "templateDashboards": regras_cria_atualiza,
            # A 8.0 aceita so createMissing para os vinculos template -> host
            "templateLinkage": {"createMissing": True},
            "items": regras_cria_atualiza,
            "discoveryRules": regras_cria_atualiza,
            "triggers": regras_cria_atualiza,
            "graphs": regras_cria_atualiza,
            "valueMaps": regras_cria_atualiza,
            "hosts": regras_cria_atualiza,
            "maps": regras_cria_atualiza,
            # So cria imagens ausentes: os icones padrao do Zabbix nunca sao sobrescritos
            "images": {"createMissing": True},
        }
        try:
            self.chamar("configuration.import", {"format": "yaml", "source": fonte, "rules": regras},
                        timeout=TIMEOUT_IMPORT_S)
        except ErroTransporte as e:
            # NAO reenviar: o servidor pode ainda estar processando esta mesma importacao, e
            # uma segunda chamada concorrente cria hosts duplicados.
            print(f"   sem resposta do servidor ({e})")
            print("   NAO reenviando; aguardando a importacao concluir (verificacao por consulta)")
            self.aguardar_importacao(os.path.basename(caminho), esperados_hosts, esperados_templates)

    def vincular_proxy(self, host, proxy):
        proxies = self.chamar("proxy.get", {"output": ["proxyid"], "filter": {"name": [proxy]}})
        hosts = self.chamar("host.get", {"output": ["hostid", "proxyid"], "filter": {"host": [host]}})
        if not proxies or not hosts:
            raise ErroApi(f"vincular {host} -> {proxy}: host ou proxy inexistente")
        if len(hosts) > 1:
            raise ErroApi(f"vincular {host}: ha {len(hosts)} hosts com esse nome (ambiguo)")
        pid = proxies[0]["proxyid"]
        for h in hosts:
            if h["proxyid"] != pid:
                self.chamar("host.update", {"hostid": h["hostid"], "monitored_by": 1, "proxyid": pid})
                print(f"   host {host}: monitorado pelo proxy {proxy}")

    def desativar_host(self, nome):
        hosts = self.chamar("host.get", {"output": ["hostid", "status"],
                                         "filter": {"host": [nome]}})
        # Remove o host padrao em vez de so desativar: desativado, ele deixava aberto o problema
        # "Zabbix agent is not available" gerado antes da desativacao.
        for h in hosts:
            self.chamar("host.delete", [h["hostid"]])
            print(f"   host {nome}: removido")

    def proxy_garantir(self, nome, modo_ativo=True):
        existentes = self.chamar("proxy.get", {"output": ["proxyid", "name"],
                                               "filter": {"name": [nome]}})
        if existentes:
            return "existente"
        self.chamar("proxy.create", {"name": nome,
                                     "operating_mode": 0 if modo_ativo else 1})
        return "criado"


# ---------------------------------------------------------------- etapa 3b (API)

def _host_id(z, nome):
    r = z.chamar("host.get", {"output": ["hostid"], "filter": {"host": [nome]}})
    if not r:
        raise ErroApi(f"host inexistente: {nome}")
    if len(r) > 1:
        raise ErroApi(f"host ambiguo: {nome} tem {len(r)} copias (hostids {', '.join(x['hostid'] for x in r)})")
    return r[0]["hostid"]


def _trigger(z, host, descricao):
    """Trigger de um host pelo nome (inclui triggers herdadas de template)."""
    # expandExpression: a expressao volta na forma legivel (/host/chave), comparavel com o JSON
    r = z.chamar("trigger.get", {"output": ["triggerid", "priority", "expression"],
                                 "expandExpression": True,
                                 "hostids": [_host_id(z, host)],
                                 "filter": {"description": [descricao]}})
    if len(r) > 1:
        raise ErroApi(f"trigger duplicada em {host}: {descricao}")
    return r[0] if r else None


def _trigger_obrigatoria(z, host, descricao):
    t = _trigger(z, host, descricao)
    if not t:
        raise ErroApi(f"trigger inexistente: {host}: {descricao}")
    return t


def _interface_agente(z, hostid):
    r = z.chamar("hostinterface.get", {"output": ["interfaceid"],
                                       "hostids": [hostid], "filter": {"type": "1"}})
    if not r:
        raise ErroApi(f"host {hostid} sem interface de agente")
    return r[0]["interfaceid"]


def _esperar_item(z, host, chave, limite_s=LIMITE_LLD_S):
    """Espera o item (criado por descoberta LLD) existir. Falha com mensagem clara ao estourar."""
    inicio = time.time()
    while True:
        hid = _host_id(z, host)
        achados = z.chamar("item.get", {"output": ["itemid"], "hostids": [hid],
                                        "filter": {"key_": [chave]}})
        if len(achados) > 1:
            raise ErroApi(f"item {chave} de {host} duplicado ({len(achados)} copias)")
        if achados:
            return
        if time.time() - inicio > limite_s:
            raise ErroApi(f"item {chave} de {host} nao apareceu em {limite_s} s: a regra de descoberta "
                          f"LLD do template nao criou o item (verifique SNMP/credenciais de {host})")
        print(f"   aguardando descoberta LLD: {host} {chave}")
        time.sleep(15)


def aplicar_extras(z, cfg):
    # 1) cenario web (cria os itens web.test.* automaticamente)
    for t in cfg.get("httptests", []):
        hid = _host_id(z, t["host"])
        passos = []
        for s in t["steps"]:
            p = {"no": s["no"], "name": s["name"], "url": s["url"],
                 "status_codes": s.get("status_codes", ""), "required": s.get("required", ""),
                 "timeout": s.get("timeout", "15s")}
            if "posts" in s:
                p["posts"] = s["posts"]  # corpo cru (string); a 8.0 nao aceita post_type
            if "headers" in s:
                p["headers"] = s["headers"]
            passos.append(p)
        corpo = {"name": t["name"], "delay": t["delay"], "retries": t["retries"],
                 "agent": t["agent"], "status": "0", "steps": passos}
        existente = z.chamar("httptest.get", {"output": ["httptestid", "delay", "retries", "agent"],
                                              "selectSteps": ["no", "name", "url", "posts",
                                                              "required", "status_codes", "timeout"],
                                              "hostids": [hid], "filter": {"name": [t["name"]]}})
        if existente:
            ex = existente[0]
            # Atualizar o cenario recria os itens web.test.* e apaga as triggers que dependem deles,
            # por isso so atualiza quando algo mudou de fato.
            def assinatura(passos):
                return sorted((str(p["no"]), p["name"], p["url"], p.get("posts", ""),
                               p.get("required", ""), p.get("status_codes", ""),
                               p.get("timeout", "")) for p in passos)
            atual = assinatura(ex["steps"])
            desejado = assinatura([{**p, "no": str(p["no"]), "posts": p.get("posts", ""),
                                    "required": p.get("required", ""),
                                    "status_codes": p.get("status_codes", ""),
                                    "timeout": p.get("timeout", "15s")} for p in passos])
            mudou = (atual != desejado or ex["delay"] != t["delay"]
                     or str(ex["retries"]) != str(t["retries"]))
            if mudou:
                corpo["httptestid"] = ex["httptestid"]
                z.chamar("httptest.update", corpo)
                print(f"   cenario {t['name']} ({t['host']}): atualizado (havia diferencas)")
            else:
                print(f"   cenario {t['name']} ({t['host']}): sem mudancas")
        else:
            corpo["hostid"] = hid
            z.chamar("httptest.create", corpo)
            print(f"   cenario {t['name']} ({t['host']}): criado")

    # 2) itens de host
    for it in cfg.get("items", []):
        hid = _host_id(z, it["host"])
        corpo = {"name": it["name"], "delay": it["delay"],
                 "value_type": TIPO_VALOR[it["value_type"]]}
        existente = z.chamar("item.get", {"output": ["itemid"], "hostids": [hid],
                                          "filter": {"key_": [it["key"]]}})
        if existente:
            corpo["itemid"] = existente[0]["itemid"]
            z.chamar("item.update", corpo)
            print(f"   item {it['host']}: {it['key']} (atualizado)")
        else:
            corpo.update({"hostid": hid, "key_": it["key"], "type": TIPO_ITEM[it["type"]]})
            if it["type"] == "AGENT":
                corpo["interfaceid"] = _interface_agente(z, hid)
            z.chamar("item.create", corpo)
            print(f"   item {it['host']}: {it['key']} (criado)")

    # 3) triggers de host (identificadas por host + descricao; expressao gravada na criacao)
    # Itens LLD (cp.if.*) so existem depois da primeira descoberta (1 min): num lab recem-criado,
    # espera-os aparecer antes de criar a trigger que os usa.
    for t in cfg.get("triggers", []):
        for host, chave in re.findall(r"/([\w\-]+)/(cp\.if\.[^\s,)]+)", t["expression"]):
            _esperar_item(z, host, chave)
        _host_id(z, t["host"])
        pri = str(PRIORIDADE[t["priority"]])
        atual = _trigger(z, t["host"], t["description"])
        if atual:
            # Severidade e expressao sao sincronizadas (mudar a expressao no JSON atualiza a trigger
            # existente, sem criar outra). Dependencias e id da trigger sao preservados.
            # Expressao com macro ({$...}) nao e comparada: expandExpression resolve a macro e o texto
            # nunca bate com o JSON; essas expressoes so sao gravadas na criacao.
            ajustes = {}
            if atual["priority"] != pri:
                ajustes["priority"] = pri
            if "{$" not in t["expression"] and atual["expression"] != t["expression"]:
                ajustes["expression"] = t["expression"]
            if ajustes:
                z.chamar("trigger.update", {"triggerid": atual["triggerid"], **ajustes})
                print(f"   trigger {t['host']}: {t['description']} ({', '.join(sorted(ajustes))} ajustado)")
        else:
            z.chamar("trigger.create", {"description": t["description"],
                                        "expression": t["expression"], "priority": pri,
                                        "status": "0"})
            print(f"   trigger {t['host']}: {t['description']} (criada)")


def aplicar_dependencias(z, cfg):
    for d in cfg["dependencias"]:
        filho = _trigger_obrigatoria(z, *d["filho"])
        pais = [_trigger_obrigatoria(z, *p)["triggerid"] for p in d["pais"]]
        atual = z.chamar("trigger.get", {"output": ["triggerid"],
                                         "selectDependencies": ["triggerid"],
                                         "triggerids": [filho["triggerid"]]})[0]
        atuais = sorted(x["triggerid"] for x in atual["dependencies"])
        if atuais != sorted(pais):
            z.chamar("trigger.update", {"triggerid": filho["triggerid"],
                                        "dependencies": [{"triggerid": p} for p in pais]})
            print(f"   dependencia: {d['filho'][0]}: {d['filho'][1]} -> {len(pais)} pai(s)")


def _midia_email(z, cfg):
    """Cria/atualiza a midia de e-mail SMTP com as variaveis do .env. Retorna mediatypeid."""
    env = os.environ
    servidor = env.get("ZBX_SMTP_SERVER", "").strip()
    destino = env.get("ALERTA_EMAIL_PARA", "").strip()
    if not servidor or not destino:
        return None
    seg_nome = (env.get("ZBX_SMTP_SECURITY", "") or "STARTTLS").strip().upper()
    if seg_nome not in SEGURANCA:
        raise SystemExit(f"ZBX_SMTP_SECURITY invalido: {seg_nome} (use STARTTLS, SSL ou NONE)")
    seg = SEGURANCA[seg_nome]
    usuario = env.get("ZBX_SMTP_USER", "").strip()
    senha = env.get("ZBX_SMTP_PASSWORD", "")
    de = env.get("ZBX_SMTP_FROM", "").strip() or usuario or "zabbix@cafeplanalto.lab"
    porta = env.get("ZBX_SMTP_PORT", "").strip() or {0: "25", 1: "587", 2: "465"}[seg]
    helo = de.split("@")[-1] if "@" in de else "cafeplanalto.lab"
    corpo = {"name": cfg["midia"], "type": 0, "smtp_server": servidor, "smtp_port": porta,
             "smtp_helo": helo, "smtp_email": de, "smtp_security": str(seg),
             "smtp_verify_peer": "1" if seg else "0", "smtp_verify_host": "1" if seg else "0",
             "smtp_authentication": "1" if usuario else "0", "username": usuario,
             "passwd": senha, "status": "0", "message_format": "0",
             # Novas tentativas de envio (DNS interno fora: "Could not resolve host"). Limites da API: 1-100 e 0-1h.
             "maxattempts": str(cfg["maxattempts"]), "attempt_interval": cfg["attempt_interval"]}
    existente = z.chamar("mediatype.get", {"output": ["mediatypeid"],
                                           "filter": {"name": [cfg["midia"]]}})
    if existente:
        corpo["mediatypeid"] = existente[0]["mediatypeid"]
        z.chamar("mediatype.update", corpo)
        return existente[0]["mediatypeid"]
    return z.chamar("mediatype.create", corpo)["mediatypeids"][0]


def aplicar_notificacao(z, cfg):
    env = os.environ
    if not env.get("ZBX_SMTP_SERVER", "").strip() or not env.get("ALERTA_EMAIL_PARA", "").strip():
        print("[aviso] e-mail nao configurado (ZBX_SMTP_SERVER ou ALERTA_EMAIL_PARA ausente no .env):"
              " notificacao por e-mail PULADA; o restante do provisionamento segue normal")
        return
    mid = _midia_email(z, cfg)
    print(f"   midia {cfg['midia']}: configurada (SMTP {env['ZBX_SMTP_SERVER']})")

    usuario = z.chamar("user.get", {"output": ["userid"],
                                    "selectMedias": ["mediatypeid", "sendto", "active", "severity", "period"],
                                    "filter": {"username": [cfg["usuario"]]}})[0]
    uid = usuario["userid"]
    destino = env["ALERTA_EMAIL_PARA"].strip()
    medias = [{"mediatypeid": m["mediatypeid"], "sendto": m["sendto"], "active": m["active"],
               "severity": m["severity"], "period": m["period"]}
              for m in usuario["medias"] if m["mediatypeid"] != mid]
    medias.append({"mediatypeid": mid, "sendto": [destino], "active": "0",
                   "severity": "63", "period": "1-7,00:00-24:00"})
    z.chamar("user.update", {"userid": uid, "medias": medias})
    print(f"   usuario {cfg['usuario']}: midia de e-mail para {destino}")

    url = env.get("ZBX_URL_PUBLICA", "http://localhost:8081").strip().rstrip("/")

    def msg(bloco, com_midia=True):
        m = {"subject": bloco["assunto"].replace("{URL_PUBLICA}", url),
             "message": bloco["corpo"].replace("{URL_PUBLICA}", url),
             "default_msg": "0"}
        if com_midia:  # a operacao de recuperacao usa a midia do usuario (sem mediatypeid)
            m["mediatypeid"] = mid
        return m

    operacoes = [
        {"operationtype": "0", "esc_step_from": "1", "esc_step_to": "1", "esc_period": "0",
         "opmessage": msg(cfg["problema"]), "opmessage_usr": [{"userid": uid}]},
        {"operationtype": "0", "esc_step_from": "2", "esc_step_to": "3",
         "esc_period": cfg["esc_period"],
         "opmessage": msg(cfg["escalonamento"]), "opmessage_usr": [{"userid": uid}]},
    ]
    recuperacao = [
        # 11 = notificar todos os envolvidos: a recuperacao vai a quem recebeu o problema
        {"operationtype": "11", "opmessage": msg(cfg["recuperacao"], com_midia=False)},
    ]
    corpo = {"name": cfg["acao"], "eventsource": "0", "status": "0",
             "esc_period": cfg["esc_period"],
             "filter": {"evaltype": "0", "conditions": [
                 {"conditiontype": "4", "operator": "5",
                  "value": str(PRIORIDADE[cfg["gravidade_minima"]])}]},
             "operations": operacoes, "recovery_operations": recuperacao}
    existente = z.chamar("action.get", {"output": ["actionid"],
                                        "filter": {"name": [cfg["acao"]]}})
    if existente:
        corpo["actionid"] = existente[0]["actionid"]
        z.chamar("action.update", corpo)
        print(f"   acao {cfg['acao']}: atualizada")
    else:
        z.chamar("action.create", corpo)
        print(f"   acao {cfg['acao']}: criada")


def _resolver_campo(z, c):
    tipo = c["tipo"]
    if tipo == "host":
        return {"type": TIPO_CAMPO[tipo], "name": c["nome"], "value": _host_id(z, c["valor"])}
    if tipo == "grupo":
        g = z.chamar("hostgroup.get", {"output": ["groupid"], "filter": {"name": [c["valor"]]}})
        if not g:
            raise ErroApi(f"grupo de host inexistente: {c['valor']}")
        return {"type": TIPO_CAMPO[tipo], "name": c["nome"], "value": g[0]["groupid"]}
    if tipo == "mapa":
        m = z.chamar("map.get", {"output": ["sysmapid"], "filter": {"name": [c["valor"]]}})
        if not m:
            raise ErroApi(f"mapa inexistente: {c['valor']}")
        return {"type": TIPO_CAMPO[tipo], "name": c["nome"], "value": m[0]["sysmapid"]}
    return {"type": TIPO_CAMPO[tipo], "name": c["nome"], "value": str(c["valor"])}


def aplicar_dashboard(z, cfg):
    paginas = []
    for pg in cfg["paginas"]:
        widgets = []
        for i, w in enumerate(pg["widgets"]):
            campos = [_resolver_campo(z, c) for c in w["campos"]]
            campos.append({"type": 1, "name": "reference", "value": "A" * 4 + chr(65 + i)})
            widgets.append({"type": w["tipo"], "name": w["nome"], "x": w["x"], "y": w["y"],
                            "width": w["largura"], "height": w["altura"],
                            "view_mode": 0, "fields": campos})
        paginas.append({"name": pg["nome"], "display_period": "30", "widgets": widgets})
    existente = z.chamar("dashboard.get", {"output": ["dashboardid"],
                                           "filter": {"name": [cfg["nome"]]}})
    if existente:
        z.chamar("dashboard.update", {"dashboardid": existente[0]["dashboardid"],
                                      "pages": paginas})
        print(f"   dashboard {cfg['nome']}: atualizado")
    else:
        z.chamar("dashboard.create", {"name": cfg["nome"], "auto_start": "1", "pages": paginas})
        print(f"   dashboard {cfg['nome']}: criado")


def etapas(config):
    """Diretorios de etapa em ordem (3a, 3b, ...). Cada etapa tem arquivos numerados."""
    return sorted(d for d in glob.glob(os.path.join(config, "*")) if os.path.isdir(d))


def _json(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def _passo(rotulo, funcao, *args):
    """Executa um passo; em erro, acrescenta a etapa/passo ao texto do erro (rc 1 no main)."""
    try:
        return funcao(*args)
    except ErroApi as e:
        raise ErroApi(f"{rotulo}: {e}") from None


def provisionar(z, config, timeout):
    z.aguardar(timeout)
    print(f"[ok] API pronta; login como {z.usuario}")
    for etapa in etapas(config):
        nome_etapa = os.path.basename(etapa)
        print(f"== etapa {nome_etapa}")
        # 1) Proxies (nao importaveis pelo configuration.import nesta versao): antes dos hosts
        caminho_proxies = os.path.join(etapa, "proxies.json")
        if os.path.exists(caminho_proxies):
            for p in _json(caminho_proxies):
                estado = _passo(f"[{nome_etapa}] proxy {p['name']}", z.proxy_garantir,
                                p["name"], p.get("modo_ativo", True))
                print(f"   proxy {p['name']}: {estado}")
        # 2) YAML (grupos, templates, hosts). Mapas (mapa-*.yaml) sao importados no passo 6.
        yamls = sorted(glob.glob(os.path.join(etapa, "*.yaml")))
        for arq in yamls:
            if not os.path.basename(arq).startswith("mapa-"):
                rel = os.path.relpath(arq, RAIZ)
                seg = _passo(f"[{nome_etapa}] importacao de {rel}", _importar_medido, z, arq)
                print(f"   importado {rel} ({seg:.1f} s)")
        # 3) Vinculo de host ao proxy (monitorado pelo proxy) e hosts que nao devem ficar ativos
        caminho_vinculo = os.path.join(etapa, "vincular-proxy.json")
        if os.path.exists(caminho_vinculo):
            for v in _json(caminho_vinculo):
                _passo(f"[{nome_etapa}] vinculo {v['host']} -> {v['proxy']}",
                       z.vincular_proxy, v["host"], v["proxy"])
        caminho_desativar = os.path.join(etapa, "desativar-hosts.json")
        if os.path.exists(caminho_desativar):
            for nome in _json(caminho_desativar):
                _passo(f"[{nome_etapa}] desativar {nome}", z.desativar_host, nome)
        # 4) Cenario web, itens e triggers de host (API, idempotente; espera itens LLD)
        caminho = os.path.join(etapa, "extras.json")
        if os.path.exists(caminho):
            print("   -- cenario web, itens e triggers")
            _passo(f"[{nome_etapa}] cenario web, itens e triggers", aplicar_extras, z, _json(caminho))
        # 5) Dependencias entre triggers
        caminho = os.path.join(etapa, "dependencias.json")
        if os.path.exists(caminho):
            print("   -- dependencias")
            _passo(f"[{nome_etapa}] dependencias", aplicar_dependencias, z, _json(caminho))
        # 6) Mapas (usam linktriggers, por isso depois das triggers)
        for arq in yamls:
            if os.path.basename(arq).startswith("mapa-"):
                rel = os.path.relpath(arq, RAIZ)
                seg = _passo(f"[{nome_etapa}] importacao do mapa {rel}", _importar_medido, z, arq)
                print(f"   importado {rel} ({seg:.1f} s)")
        # 7) Notificacao por e-mail (credenciais do .env; sem variaveis, so avisa e pula)
        caminho = os.path.join(etapa, "notificacao.json")
        if os.path.exists(caminho):
            print("   -- notificacao")
            _passo(f"[{nome_etapa}] notificacao por e-mail", aplicar_notificacao, z, _json(caminho))
        # 8) Dashboard global
        caminho = os.path.join(etapa, "dashboard.json")
        if os.path.exists(caminho):
            print("   -- dashboard")
            _passo(f"[{nome_etapa}] dashboard", aplicar_dashboard, z, _json(caminho))
    print("[ok] provisionamento concluido")


def _importar_medido(z, arq):
    inicio = time.time()
    z.importar(arq)
    return time.time() - inicio


def exportar(z, destino, timeout):
    z.aguardar(timeout)
    os.makedirs(destino, exist_ok=True)
    templates = z.chamar("template.get", {"output": ["templateid", "name"],
                                          "filter": {"host": CP_TEMPLATES_DO_LAB}})
    if len(templates) != len(CP_TEMPLATES_DO_LAB):
        raise SystemExit("templates do laboratorio ausentes: rode antes make zabbix-provision")
    hosts = z.chamar("host.get", {"output": ["hostid", "host"],
                                  "filter": {"host": CP_HOSTS_DO_LAB}})
    grupos_t = z.chamar("templategroup.get", {"output": ["groupid", "name"],
                                              "filter": {"name": CP_GRUPOS_TEMPLATE}})
    grupos_h = z.chamar("hostgroup.get", {"output": ["groupid", "name"],
                                          "filter": {"name": CP_GRUPOS_HOST}})
    mapas = z.chamar("map.get", {"output": ["sysmapid", "name"], "filter": {"name": CP_MAPAS}})
    opcoes = {
        "templates": [t["templateid"] for t in templates],
        "hosts": [h["hostid"] for h in hosts],
        "template_groups": [g["groupid"] for g in grupos_t],
        "host_groups": [g["groupid"] for g in grupos_h],
        "maps": [m["sysmapid"] for m in mapas],
    }
    if not any(opcoes.values()):
        raise SystemExit("nada para exportar: nenhum template/host do laboratorio encontrado")
    conteudo = z.chamar("configuration.export", {"format": "yaml", "options": opcoes})
    with open(os.path.join(destino, "cafeplanalto.yaml"), "w", encoding="utf-8") as f:
        f.write(conteudo)
    print(f"[ok] exportado {len(templates)} template(s), {len(hosts)} host(s), "
          f"{len(mapas)} mapa(s) para {destino}")


# Nomes do laboratorio (filtro de exportacao). Mantidos aqui para o export nao puxar
# templates oficiais que nao sao do projeto.
CP_TEMPLATES_DO_LAB = ["CP ICMP Ping", "CP Interfaces SNMP", "CP Loja",
                       "CP PostgreSQL by Zabbix agent 2"]
CP_HOSTS_DO_LAB = ["dns", "web", "api", "db", "r-matriz", "r-filial",
                   "cliente-carga", "sonda", "filial-local", "zabbix-server"]
CP_GRUPOS_TEMPLATE = ["CP Templates"]
CP_GRUPOS_HOST = ["CP Servidores", "CP Roteadores", "CP Filial"]
CP_MAPAS = ["Café Planalto - Topologia"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True, help="URL base do zabbix-web (ex.: http://172.30.0.200:8080)")
    ap.add_argument("--usuario", default="Admin")
    ap.add_argument("--senha", default="zabbix")
    ap.add_argument("--modo", choices=["provisionar", "exportar"], default="provisionar")
    ap.add_argument("--config", default=os.path.join(RAIZ, "config"))
    ap.add_argument("--export", default=os.path.join(RAIZ, "export"))
    ap.add_argument("--timeout", type=int, default=300, help="segundos para a API ficar pronta")
    a = ap.parse_args()
    z = Zabbix(a.url, a.usuario, a.senha)
    try:
        if a.modo == "provisionar":
            provisionar(z, a.config, a.timeout)
        else:
            exportar(z, a.export, a.timeout)
    except ErroApi as e:
        print(f"[erro] {e}", file=sys.stderr)
        if a.modo == "provisionar":
            print("[erro] provisionamento INTERROMPIDO: os passos seguintes nao foram aplicados; "
                  "corrija a causa e rode make zabbix-provision de novo (idempotente)", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
