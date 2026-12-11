"""Autenticação de usuários: cadastro, login e perfil."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status, Depends

from .. import db
from ..config import settings
from ..schemas import CadastroIn, LoginIn, TokenOut, MeOut
from ..security import criar_token, hash_senha, verificar_senha, exigir_usuario

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/cadastro", response_model=TokenOut, status_code=201)
def cadastro(body: CadastroIn):
    """Cadastra um novo usuário no plano gratuito."""
    existente = db.q(
        "SELECT id FROM usuarios WHERE email = %s", (body.email,), one=True
    )
    if existente:
        raise HTTPException(status_code=409, detail="E-mail já cadastrado.")

    nova = db.q(
        """
        INSERT INTO usuarios (email, senha_hash, nome, papel, plano)
        VALUES (%s, %s, %s, 'pesquisador', 'gratuito')
        RETURNING id, email, plano
        """,
        (body.email, hash_senha(body.senha), body.nome),
        one=True,
        write=True,
    )
    return TokenOut(
        access_token=criar_token(nova["id"], body.email),
        usuario_id=nova["id"],
        email=nova["email"],
        plano=nova["plano"],
    )


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn):
    """Autentica usuário e retorna token de acesso."""
    usuario = db.q(
        "SELECT id, email, senha_hash, plano FROM usuarios WHERE email = %s",
        (body.email,),
        one=True,
    )
    if not usuario or not verificar_senha(body.senha, usuario["senha_hash"]):
        raise HTTPException(status_code=401, detail="Credenciais inválidas.")
    return TokenOut(
        access_token=criar_token(usuario["id"], usuario["email"]),
        usuario_id=usuario["id"],
        email=usuario["email"],
        plano=usuario["plano"],
    )


@router.get("/me", response_model=MeOut)
def me(usuario: dict = Depends(exigir_usuario)):
    """Retorna o perfil do usuário autenticado com quotas restantes."""
    usuario_id = int(usuario.get("sub", "0"))
    u = db.q(
        "SELECT id, email, nome, plano FROM usuarios WHERE id = %s",
        (usuario_id,),
        one=True,
    )
    if not u:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")

    total_briefs = db.q(
        """
        SELECT COUNT(*) AS n
        FROM pasta_brief pb
        JOIN pastas p ON pb.pasta_id = p.id
        WHERE p.usuario_id = %s
        """,
        (usuario_id,),
        one=True,
    ) or {"n": 0}

    total_alertas = db.q(
        "SELECT COUNT(*) AS n FROM alertas WHERE usuario_id = %s AND ativo = true",
        (usuario_id,),
        one=True,
    ) or {"n": 0}

    return MeOut(
        id=u["id"],
        email=u["email"],
        nome=u["nome"],
        plano=u["plano"],
        briefs_restantes=max(0, settings.plano_gratuito_limite_briefs - int(total_briefs["n"])),
        alertas_restantes=max(0, settings.plano_gratuito_limite_alertas - int(total_alertas["n"])),
    )
