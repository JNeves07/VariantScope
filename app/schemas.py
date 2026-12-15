"""Modelos de request/response da API."""
from __future__ import annotations

from pydantic import BaseModel, Field


class TokenRequest(BaseModel):
    password: str = Field(min_length=1, max_length=200)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class CompareRequest(BaseModel):
    """Duas variantes com os mesmos filtros opcionais (mesmos limites de /api/brief)."""

    q1: str = Field(min_length=1, max_length=60)
    q2: str = Field(min_length=1, max_length=60)
    condition: str | None = Field(default=None, max_length=80)
    country: str | None = Field(default=None, max_length=60)


# --- Autenticação de usuários (Sprint 1: paywall) ---

class CadastroIn(BaseModel):
    """Cadastro de novo usuário."""

    email: str = Field(min_length=1, max_length=254)
    senha: str = Field(min_length=6, max_length=128)
    nome: str = Field(min_length=1, max_length=200)


class LoginIn(BaseModel):
    """Login de usuário."""

    email: str = Field(min_length=1, max_length=254)
    senha: str = Field(min_length=1, max_length=128)


class TokenOut(BaseModel):
    """Token de acesso retornado após login/cadastro."""

    access_token: str
    token_type: str = "bearer"
    usuario_id: int
    email: str
    plano: str


class MeOut(BaseModel):
    """Perfil do usuário autenticado com quotas restantes."""

    id: int
    email: str
    nome: str
    plano: str
    briefs_restantes: int
    alertas_restantes: int


# --- Pagamento (Stripe) ---

class Nome(BaseModel):
    """Nome de pasta, com pai opcional."""

    nome: str = Field(min_length=1, max_length=200)
    pai_id: int | None = Field(default=None, ge=1)


class CheckoutIn(BaseModel):
    """Solicitação de checkout no Stripe."""

    plano: str = Field(min_length=1, max_length=50)


class CheckoutOut(BaseModel):
    """URL de checkout do Stripe."""

    url: str
