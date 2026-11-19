"""API da loja Cafe Planalto (FastAPI). Contrato em docs/arquitetura.md e README (secao Loja)."""
from contextlib import asynccontextmanager
from typing import Optional

import psycopg
import uvicorn
from fastapi import Depends, FastAPI, Query
from fastapi.responses import JSONResponse, Response
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.psycopg import PsycopgInstrumentor
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, Field

from . import banco, caos, telemetria
from .telemetria import PEDIDOS_CRIADOS, PEDIDOS_VALOR, logger

telemetria.configurar_logs()
telemetria.configurar_traces()


@asynccontextmanager
async def ciclo_de_vida(app):
    banco.pool.open(wait=False)  # nao bloqueia a subida se o banco ainda nao existe
    yield
    banco.pool.close()


app = FastAPI(
    title="Cafe Planalto - Loja API",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=ciclo_de_vida,
)
app.add_middleware(telemetria.RegistroRequisicao, rotas=app.router.routes)
FastAPIInstrumentor.instrument_app(app, excluded_urls="health,metrics")
PsycopgInstrumentor().instrument()


class PedidoEntrada(BaseModel):
    produto_id: int
    quantidade: int = Field(gt=0)


class CaosEntrada(BaseModel):
    latencia_ms: Optional[int] = Field(default=None, ge=0)
    taxa_erro: Optional[float] = Field(default=None, ge=0, le=1)


def _falha_banco(rota, exc):
    causa = banco.causa_recente()
    detalhe = f"{exc}" + (f"; erro de conexao: {causa}" if causa else "")
    logger.error(f"falha de banco em {rota}: {detalhe}", extra={"campos": {"rota": rota}})
    return JSONResponse({"detail": "banco de dados indisponivel"}, status_code=503)


@app.get("/produtos")
def listar_produtos(_: None = Depends(caos.aplicar)):
    try:
        return banco.listar_produtos()
    except banco.ERROS_BANCO as exc:
        return _falha_banco("/produtos", exc)


@app.post("/pedidos", status_code=201)
def criar_pedido(pedido: PedidoEntrada, _: None = Depends(caos.aplicar)):
    try:
        criado = banco.criar_pedido(pedido.produto_id, pedido.quantidade)
    except banco.ERROS_BANCO as exc:
        return _falha_banco("/pedidos", exc)
    if criado is None:
        return JSONResponse({"detail": "produto nao encontrado"}, status_code=404)
    PEDIDOS_CRIADOS.inc()
    PEDIDOS_VALOR.inc(criado["valor_reais"])
    return criado


@app.get("/health")
def health():
    ok, erro = banco.ping()
    if ok:
        return {"status": "ok", "db": "ok"}
    logger.error(f"healthcheck: banco indisponivel: {erro}")
    return JSONResponse({"status": "erro", "db": "erro"}, status_code=503)


@app.get("/metrics")
def metricas():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/admin/caos")
def ver_caos():
    return caos.estado()


@app.post("/admin/caos")
def definir_caos(
    corpo: Optional[CaosEntrada] = None,
    latencia_ms: Optional[int] = Query(default=None, ge=0),
    taxa_erro: Optional[float] = Query(default=None, ge=0, le=1),
):
    """Aceita JSON no corpo ou query string. Campos omitidos mantem o valor atual."""
    if corpo is not None:
        if corpo.latencia_ms is not None:
            latencia_ms = corpo.latencia_ms
        if corpo.taxa_erro is not None:
            taxa_erro = corpo.taxa_erro
    estado = caos.definir(latencia_ms=latencia_ms, taxa_erro=taxa_erro)
    logger.info(f"modo caos atualizado: {estado}")
    return estado


if __name__ == "__main__":
    # Log de acesso do uvicorn desligado: o acesso ja sai no formato JSON do middleware
    uvicorn.run(app, host="0.0.0.0", port=8000, access_log=False, log_config=None)
