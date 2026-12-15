"""Pastas pessoais, salvamento de briefs e compartilhamento público."""
from __future__ import annotations

from fastapi import Depends, APIRouter, HTTPException

from .. import db
from ..schemas import Nome
from ..security import exigir_usuario

router = APIRouter(prefix="/api/pastas", tags=["pastas"])


@router.get("")
def listar_pastas(usuario: dict = Depends(exigir_usuario)):
    """Lista as pastas do usuário autenticado."""
    usuario_id = int(usuario.get("sub", "0"))
    return db.q(
        "SELECT id, nome, pai_id FROM pastas WHERE usuario_id = %s ORDER BY nome",
        (usuario_id,),
    )


@router.post("", status_code=201)
def criar_pasta(body: Nome, usuario: dict = Depends(exigir_usuario)):
    """Cria uma nova pasta para o usuário autenticado."""
    usuario_id = int(usuario.get("sub", "0"))
    return db.q(
        """
        INSERT INTO pastas (usuario_id, nome, pai_id)
        VALUES (%s, %s, %s)
        RETURNING id, nome, pai_id
        """,
        (usuario_id, body.nome, body.pai_id),
        one=True,
        write=True,
    )


@router.post("/{pasta_id}/briefs/{brief_id}")
def salvar_brief(pasta_id: int, brief_id: str, usuario: dict = Depends(exigir_usuario)):
    """Vincula um brief a uma pasta do usuário."""
    usuario_id = int(usuario.get("sub", "0"))
    pertence = db.q(
        "SELECT id FROM pastas WHERE id = %s AND usuario_id = %s",
        (pasta_id, usuario_id),
        one=True,
    )
    if not pertence:
        raise HTTPException(status_code=404, detail="Pasta não encontrada.")
    db.q(
        """
        INSERT INTO pasta_brief (pasta_id, brief_id)
        VALUES (%s, %s)
        ON CONFLICT DO NOTHING
        """,
        (pasta_id, brief_id),
        write=True,
    )
    return {"ok": True}


@router.post("/{pasta_id}/compartilhar")
def compartilhar_pasta(pasta_id: int, usuario: dict = Depends(exigir_usuario)):
    """Gera um token de acesso público e expirável para a pasta."""
    usuario_id = int(usuario.get("sub", "0"))
    pertence = db.q(
        "SELECT id FROM pastas WHERE id = %s AND usuario_id = %s",
        (pasta_id, usuario_id),
        one=True,
    )
    if not pertence:
        raise HTTPException(status_code=404, detail="Pasta não encontrada.")
    import secrets
    token = secrets.token_urlsafe(32)
    db.q(
        """
        INSERT INTO pastas_compartilhadas (pasta_id, token_acesso, expira_em)
        VALUES (%s, %s, now() + interval '7 days')
        ON CONFLICT (pasta_id) DO UPDATE
        SET token_acesso = EXCLUDED.token_acesso,
            expira_em = EXCLUDED.expira_em
        """,
        (pasta_id, token),
        write=True,
    )
    return {"token": token, "url": f"/publico/{token}"}
