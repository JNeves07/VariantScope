"""Autenticação JWT para os endpoints administrativos e de usuários."""
from __future__ import annotations

import hashlib
import hmac
import os
from datetime import UTC, datetime, timedelta

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import Settings
from .config import settings as settings_global

try:
    import jwt
except ImportError as exc:  # pragma: no cover - dependência obrigatória
    raise RuntimeError("PyJWT não instalado. Execute pip install -r requirements.txt") from exc

portador = HTTPBearer(auto_error=False, description="Token Bearer obtido em POST /api/admin/token")

# Hash de senha com PBKDF2 nativo (sem dependência externa).
_SALT_BYTES = 16
_ITERACOES = 210_000


def hash_senha(senha: str) -> str:
    """Gera um hash salgado de senha no formato ``pbkdf2_sha256$...``."""
    if not isinstance(senha, str):
        raise ValueError("Senha inválida.")
    salt = os.urandom(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), salt, _ITERACOES)
    return f"pbkdf2_sha256${_ITERACOES}${salt.hex()}${digest.hex()}"


def verificar_senha(senha_plana: str, hash_armazenado: str) -> bool:
    """Confere uma senha contra o hash salgado, em tempo constante."""
    if not isinstance(senha_plana, str) or not isinstance(hash_armazenado, str):
        return False
    try:
        algoritmo, iteracoes_texto, salt_hex, digest_hex = hash_armazenado.split("$", 3)
        if algoritmo != "pbkdf2_sha256":
            return False
        iteracoes = int(iteracoes_texto)
        salt = bytes.fromhex(salt_hex)
        esperado = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False
    calculado = hashlib.pbkdf2_hmac("sha256", senha_plana.encode("utf-8"), salt, iteracoes)
    return hmac.compare_digest(calculado, esperado)


def criar_token(sub: str = "admin", minutos: int = 60, config: Settings | None = None) -> str:
    cfg = config or settings_global
    agora = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": sub,
            "iat": agora,
            "exp": agora + timedelta(minutes=minutos),
            "iss": "variantscope",
        },
        cfg.jwt_secret,
        algorithm="HS256",
    )


def validar_token(token: str, config: Settings | None = None) -> dict:
    cfg = config or settings_global
    try:
        dados = jwt.decode(token, cfg.jwt_secret, algorithms=["HS256"], issuer="variantscope")
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    return dados


def exigir_admin(
    credenciais: HTTPAuthorizationCredentials | None = Depends(portador),
    config: Settings | None = None,
) -> dict:
    if not credenciais:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Informe o token Bearer.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return validar_token(credenciais.credentials, config)


def exigir_usuario(
    credenciais: HTTPAuthorizationCredentials | None = Depends(portador),
) -> dict:
    """Dependência que exige um Bearer token válido de usuário."""
    if not credenciais:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Informe o token Bearer.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return validar_token(credenciais.credentials)


def usuario_opcional(
    credenciais: HTTPAuthorizationCredentials | None = Depends(portador),
) -> dict | None:
    """Autenticação opcional: mantém o brief público (demo) e aplica a quota
    somente quando um token válido é enviado pelo cliente."""
    if not credenciais:
        return None
    return validar_token(credenciais.credentials)
