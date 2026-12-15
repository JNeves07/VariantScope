"""Camada de acesso a dados do VariantScope.

Usa apenas SQLite da biblioteca padrão, sem banco externo e sem dependências
novas. A migration ``migrations/001_initial.sql`` é aplicada automaticamente
na inicialização. Os roteadores escrevem SQL com placeholders ``%s``
(herdado do PostgreSQL); aqui eles são convertidos para ``?`` do sqlite3.
"""
from __future__ import annotations

import logging
import os
import re
import sqlite3
import threading
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .config import settings

log = logging.getLogger(__name__)

Params = Mapping[str, Any] | Sequence[Any] | None
RAIZ = Path(__file__).resolve().parents[1]
_caminho_padrao = RAIZ / "data" / "variantscope.sqlite3"

_conexao: sqlite3.Connection | None = None
_trava = threading.RLock()


def _caminho_banco() -> str:
    """Em serverless usa memória; localmente grava em data/variantscope.sqlite3."""
    if os.getenv("VERCEL"):
        return ":memory:"
    configurado = os.getenv("VTS_DB_PATH")
    return configurado if configurado else str(_caminho_padrao)


def _adaptar_sql(sql: str) -> str:
    """Converte o SQL dos roteadores para o dialeto do SQLite."""
    sql = sql.replace("%s", "?")
    # Casts e funções do PostgreSQL que o sqlite3 não entende.
    sql = re.sub(r"::jsonb\b", "", sql, flags=re.IGNORECASE)
    sql = re.sub(r"::vector\b", "", sql, flags=re.IGNORECASE)
    sql = sql.replace("now()", "datetime('now')")
    return sql


def abrir() -> None:
    """Abre o banco e cria o schema. Seguro para ser chamado várias vezes."""
    global _conexao
    with _trava:
        if _conexao is not None:
            return
        caminho = _caminho_banco()
        if caminho != ":memory:":
            Path(caminho).parent.mkdir(parents=True, exist_ok=True)
        _conexao = sqlite3.connect(caminho, check_same_thread=False, isolation_level=None)
        _conexao.row_factory = sqlite3.Row
        _conexao.execute("PRAGMA foreign_keys = ON")
        migration = RAIZ / "migrations" / "001_initial.sql"
        if migration.is_file():
            _conexao.executescript(migration.read_text(encoding="utf-8"))
        log.info("Banco SQLite pronto em %s", caminho)


def fechar() -> None:
    """Fecha a conexão, se houver."""
    global _conexao
    with _trava:
        if _conexao is not None:
            _conexao.close()
            _conexao = None


def q(
    sql: str,
    params: Params = None,
    one: bool = False,
    write: bool = False,
) -> Any:
    """Executa SQL parametrizado.

    Leitura devolve lista de dicionários (ou um dicionário com ``one=True``).
    Escrita com RETURNING devolve linhas; escrita sem RETURNING devolve None.
    """
    if _conexao is None:
        abrir()
    adaptada = _adaptar_sql(sql)
    valores = tuple(params) if isinstance(params, Sequence) and not isinstance(params, str) else ()
    with _trava:
        cursor = _conexao.execute(adaptada, valores)
        if cursor.description is None:
            return None
        linhas = [dict(linha) for linha in cursor.fetchall()]
    return linhas[0] if linhas and one else (None if one else linhas)


def jsonb(valor: Any) -> str:
    """Valor JSON no formato aceito pelo SQLite."""
    import json

    return json.dumps(valor, ensure_ascii=False, default=str)
