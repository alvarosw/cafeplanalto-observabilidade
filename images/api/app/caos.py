"""Modo caos: atraso artificial e erros 500 injetados nas rotas de negocio.

Estado em memoria do processo (reinicia com o contêiner). Afeta apenas /produtos e /pedidos;
/health, /metrics e /admin nao passam por aqui.
"""
import asyncio
import random
import threading

from fastapi import HTTPException

_trava = threading.Lock()
_estado = {"latencia_ms": 0, "taxa_erro": 0.0}


def estado():
    with _trava:
        return dict(_estado)


def definir(latencia_ms=None, taxa_erro=None):
    """Campos omitidos (None) mantem o valor atual. Zero desliga."""
    with _trava:
        if latencia_ms is not None:
            _estado["latencia_ms"] = int(latencia_ms)
        if taxa_erro is not None:
            _estado["taxa_erro"] = float(taxa_erro)
        return dict(_estado)


async def aplicar():
    """Dependencia FastAPI: aplica latencia e, com a taxa configurada, responde 500."""
    atual = estado()
    if atual["latencia_ms"] > 0:
        await asyncio.sleep(atual["latencia_ms"] / 1000)
    if atual["taxa_erro"] > 0 and random.random() < atual["taxa_erro"]:
        raise HTTPException(status_code=500, detail="erro injetado pelo modo caos")
