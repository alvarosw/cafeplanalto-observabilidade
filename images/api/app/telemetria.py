"""Telemetria da API: logs JSON em stdout, metricas Prometheus e middleware por requisicao.

- Logs: uma linha JSON por requisicao (campos fixos) e linhas de erro para falhas de banco.
- Metricas: nomes e labels conforme docs/arquitetura.md / README (secao Loja).
- Traces: SDK OpenTelemetry com exportador OTLP gRPC em lote. Se o endpoint nao existir
  (Tempo so vem na etapa 5), as exportacoes falham em silencio e a API nao e afetada.
"""
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone

from opentelemetry import trace
from prometheus_client import Counter, Gauge, Histogram
from starlette.routing import Match

ROTA_DESCONHECIDA = "outra"
METODOS_CONHECIDOS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}
NIVEIS = {
    logging.DEBUG: "debug",
    logging.INFO: "info",
    logging.WARNING: "warning",
    logging.ERROR: "error",
    logging.CRITICAL: "critical",
}

# ---------------------------------------------------------------- metricas
HTTP_REQUESTS = Counter(
    "http_requests_total", "Requisicoes HTTP por rota, metodo e status", ["rota", "metodo", "status"]
)
HTTP_DURACAO = Histogram(
    "http_request_duration_seconds",
    "Duracao das requisicoes HTTP por rota",
    ["rota"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 0.8, 1, 2, 5, 10),
)
PEDIDOS_CRIADOS = Counter("pedidos_criados_total", "Pedidos criados")
PEDIDOS_VALOR = Counter("pedidos_valor_reais_total", "Soma do valor dos pedidos, em reais")
DB_POOL_EM_USO = Gauge("db_pool_conexoes_em_uso", "Conexoes do pool de banco em uso")

# ---------------------------------------------------------------- logs
logger = logging.getLogger("api")


class FormatoJSON(logging.Formatter):
    """Formata cada registro como um objeto JSON em uma linha."""

    def format(self, record):
        contexto = trace.get_current_span().get_span_context()
        dados = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "nivel": NIVEIS.get(record.levelno, "info"),
            "rota": None,
            "metodo": None,
            "status": None,
            "duracao_ms": None,
            "trace_id": format(contexto.trace_id, "032x") if contexto.is_valid else None,
            "mensagem": record.getMessage(),
        }
        dados.update(getattr(record, "campos", {}))
        if record.exc_info:
            dados["erro"] = self.formatException(record.exc_info)
        return json.dumps(dados, ensure_ascii=False, default=str)


def configurar_logs():
    manipulador = logging.StreamHandler(sys.stdout)
    manipulador.setFormatter(FormatoJSON())
    raiz = logging.getLogger()
    raiz.handlers = [manipulador]
    raiz.setLevel(logging.INFO)
    # Falhas do exportador OTLP (Tempo ainda inexistente) nao devem poluir os logs
    logging.getLogger("opentelemetry").setLevel(logging.CRITICAL)


# ---------------------------------------------------------------- traces
def configurar_traces():
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    provedor = TracerProvider(resource=Resource.create({"service.name": "api"}))
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip()
    if endpoint:
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

        host = endpoint.replace("http://", "").replace("https://", "").rstrip("/")
        # BatchSpanProcessor: exportacao em segundo plano; a requisicao nao espera
        provedor.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=host, insecure=True)))
    trace.set_tracer_provider(provedor)


# ---------------------------------------------------------------- middleware
def rota_template(rotas, scope):
    """Devolve o template da rota (ex.: /produtos), nunca o caminho com IDs."""
    for rota in rotas:
        casou, _ = rota.matches(scope)
        if casou != Match.NONE and hasattr(rota, "path"):
            return rota.path
    return ROTA_DESCONHECIDA


class RegistroRequisicao:
    """Middleware ASGI: conta metricas e escreve uma linha de log por requisicao."""

    def __init__(self, app, rotas):
        self.app = app
        self.rotas = rotas

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        inicio = time.perf_counter()
        status = {"codigo": 500}  # se a aplicacao quebrar sem resposta, vale 500

        async def enviar(mensagem):
            if mensagem["type"] == "http.response.start":
                status["codigo"] = mensagem["status"]
            await send(mensagem)

        try:
            await self.app(scope, receive, enviar)
        finally:
            self._registrar(scope, status["codigo"], time.perf_counter() - inicio)

    def _registrar(self, scope, codigo, duracao):
        rota = rota_template(self.rotas, scope)
        metodo = scope["method"] if scope["method"] in METODOS_CONHECIDOS else "OUTRO"
        if rota != "/metrics":  # o scrape do Prometheus nao entra nas metricas de negocio
            HTTP_REQUESTS.labels(rota, metodo, str(codigo)).inc()
            HTTP_DURACAO.labels(rota).observe(duracao)
        nivel = logging.ERROR if codigo >= 500 else logging.INFO
        logger.log(
            nivel,
            f"{metodo} {rota} -> {codigo}",
            extra={
                "campos": {
                    "rota": rota,
                    "metodo": metodo,
                    "status": codigo,
                    "duracao_ms": round(duracao * 1000, 2),
                }
            },
        )
