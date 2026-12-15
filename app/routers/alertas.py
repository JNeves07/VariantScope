"""Alertas de nova evidência para variantes salvos."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from .. import db
from ..security import exigir_usuario

router = APIRouter(prefix="/api/alertas", tags=["alertas"])


@router.get("")
def listar_alertas(usuario: dict = Depends(exigir_usuario)):
    """Lista os alertas ativos do usuário."""
    usuario_id = int(usuario.get("sub", "0"))
    return db.q(
        """
        SELECT id, consulta, canal, contato, ativo, ultima_execucao, criado_em
        FROM alertas WHERE usuario_id = %s ORDER BY criado_em DESC
        """,
        (usuario_id,),
    )


@router.post("", status_code=201)
def criar_alerta(
    consulta: str = Query(min_length=1, max_length=200),
    canal: str = Query("email", pattern="^(email|whatsapp)$"),
    contato: str = Query(min_length=1, max_length=200),
    usuario: dict = Depends(exigir_usuario),
):
    """Cria um alerta para ser notificado quando houver nova evidência."""
    usuario_id = int(usuario.get("sub", "0"))
    ja_tem = db.q(
        "SELECT COUNT(*) AS n FROM alertas WHERE usuario_id = %s AND ativo = true",
        (usuario_id,),
        one=True,
    ) or {"n": 0}
    if int(ja_tem["n"]) >= 3:  # placeholder; controle real vem do plano
        raise HTTPException(status_code=403, detail="Limite de alertas atingido.")
    return db.q(
        """
        INSERT INTO alertas (usuario_id, consulta, canal, contato)
        VALUES (%s, %s, %s, %s)
        RETURNING id, consulta, canal, contato, ativo, criado_em
        """,
        (usuario_id, consulta, canal, contato),
        one=True,
        write=True,
    )


@router.delete("/{alerta_id}")
def deletar_alerta(alerta_id: int, usuario: dict = Depends(exigir_usuario)):
    """Remove um alerta do usuário."""
    usuario_id = int(usuario.get("sub", "0"))
    db.q(
        "DELETE FROM alertas WHERE id = %s AND usuario_id = %s",
        (alerta_id, usuario_id),
        write=True,
    )
    return {"ok": True}
