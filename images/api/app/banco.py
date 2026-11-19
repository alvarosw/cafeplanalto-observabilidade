"""Acesso ao PostgreSQL: pool de conexoes e consultas da loja.

Config por variaveis de ambiente: DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD, DB_POOL_MAX.
O pool abre sem conexoes (open=False) e a aplicacao sobe mesmo com o banco fora do ar;
conexoes sao criadas sob demanda e descartadas quando quebram (check_connection).
"""
import os
import time
from decimal import Decimal

import psycopg
from psycopg.conninfo import make_conninfo
from psycopg_pool import ConnectionPool

from .telemetria import DB_POOL_EM_USO

# Erros que significam "banco indisponivel" para as rotas de negocio.
# PoolTimeout e PoolClosed tambem herdam de psycopg.Error.
ERROS_BANCO = (psycopg.Error,)

_ultimo_erro = {"mensagem": None, "quando": 0.0}


class ConexaoRastreada(psycopg.Connection):
    """Guarda a causa da ultima falha de conexao: o PoolTimeout nao traz o erro real."""

    @classmethod
    def connect(cls, *args, **kwargs):
        try:
            return super().connect(*args, **kwargs)
        except Exception as exc:
            _ultimo_erro.update(mensagem=str(exc), quando=time.time())
            raise


def causa_recente(janela=15):
    """Erro de conexao ocorrido nos ultimos `janela` segundos, ou None."""
    if _ultimo_erro["mensagem"] and time.time() - _ultimo_erro["quando"] <= janela:
        return _ultimo_erro["mensagem"]
    return None


def _conninfo(timeout_conexao):
    return make_conninfo(
        host=os.environ.get("DB_HOST", "db.cafeplanalto.lab"),
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ.get("DB_NAME", "loja"),
        user=os.environ.get("DB_USER", "loja"),
        password=os.environ.get("DB_PASSWORD", ""),
        connect_timeout=timeout_conexao,
    )


pool = ConnectionPool(
    conninfo=_conninfo(2),
    min_size=1,
    max_size=int(os.environ.get("DB_POOL_MAX", "10")),
    timeout=2.0,  # espera maxima por uma conexao livre (evita travar a requisicao)
    max_idle=120,
    check=ConnectionPool.check_connection,
    connection_class=ConexaoRastreada,
    open=False,
    name="loja",
)


def _conexoes_em_uso():
    try:
        estatisticas = pool.get_stats()
        return estatisticas.get("pool_size", 0) - estatisticas.get("pool_available", 0)
    except Exception:
        return 0


DB_POOL_EM_USO.set_function(_conexoes_em_uso)


def ping():
    """Conexao propria com timeout curto (nao usa o pool, para nao falhar sob carga)."""
    try:
        with psycopg.connect(_conninfo(1), options="-c statement_timeout=1000") as conexao:
            conexao.execute("SELECT 1").fetchone()
        return True, None
    except Exception as exc:
        return False, str(exc)


def listar_produtos():
    with pool.connection() as conexao:
        linhas = conexao.execute(
            "SELECT id, nome, descricao, preco_reais FROM produtos ORDER BY id"
        ).fetchall()
    return [
        {"id": i, "nome": n, "descricao": d, "preco_reais": float(p)} for (i, n, d, p) in linhas
    ]


def criar_pedido(produto_id, quantidade):
    """Grava o pedido. Devolve None se o produto nao existe."""
    with pool.connection() as conexao:
        produto = conexao.execute(
            "SELECT preco_reais FROM produtos WHERE id = %s", (produto_id,)
        ).fetchone()
        if produto is None:
            return None
        valor = (Decimal(produto[0]) * quantidade).quantize(Decimal("0.01"))
        pedido_id, criado_em = conexao.execute(
            "INSERT INTO pedidos (produto_id, quantidade, valor_reais) VALUES (%s, %s, %s) "
            "RETURNING id, criado_em",
            (produto_id, quantidade, valor),
        ).fetchone()
    return {
        "id": pedido_id,
        "produto_id": produto_id,
        "quantidade": quantidade,
        "valor_reais": float(valor),
        "criado_em": criado_em.isoformat(),
    }
