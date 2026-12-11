-- =====================================================================
-- VariantScope: Schema de produção (Sprint 1 - Fundação & Paywall)
-- SQLite em dev, PostgreSQL em produção
-- =====================================================================

-- ---------------------------------------------------------------------
-- Usuários e planos
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS usuarios (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    email           TEXT NOT NULL UNIQUE,
    senha_hash      TEXT NOT NULL,
    nome            TEXT NOT NULL,
    papel           TEXT NOT NULL DEFAULT 'pesquisador',
    plano           TEXT NOT NULL DEFAULT 'gratuito',
    cliente_stripe  TEXT,
    criado_em       TEXT NOT NULL DEFAULT (datetime('now')),
    atualizado_em   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_usuarios_email ON usuarios(email);

-- ---------------------------------------------------------------------
-- Assinaturas (Stripe)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS assinaturas (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id      INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    plano           TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'ativo',
    stripe_sub_id   TEXT UNIQUE,
    criado_em       TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_assinaturas_usuario ON assinaturas(usuario_id);
CREATE INDEX IF NOT EXISTS idx_assinaturas_stripe ON assinaturas(stripe_sub_id);

-- ---------------------------------------------------------------------
-- Briefs salvos (cache de respostas geradas)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS briefs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    chave_consulta  TEXT NOT NULL UNIQUE,
    variante        TEXT NOT NULL,
    gene            TEXT,
    mudança         TEXT,
    rsid            TEXT,
    payload_json    TEXT NOT NULL,
    criado_em       TEXT NOT NULL DEFAULT (datetime('now')),
    atualizado_em   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_briefs_chave ON briefs(chave_consulta);

-- ---------------------------------------------------------------------
-- Pastas do usuário
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pastas (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    nome      TEXT NOT NULL,
    pai_id    INTEGER REFERENCES pastas(id) ON DELETE CASCADE,
    criada_em TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (usuario_id, pai_id, nome)
);

CREATE INDEX IF NOT EXISTS idx_pastas_usuario ON pastas(usuario_id);

CREATE TABLE IF NOT EXISTS pasta_brief (
    pasta_id   INTEGER NOT NULL REFERENCES pastas(id) ON DELETE CASCADE,
    brief_id   INTEGER NOT NULL REFERENCES briefs(id) ON DELETE CASCADE,
    adicionado_em TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (pasta_id, brief_id)
);

-- ---------------------------------------------------------------------
-- Pastas compartilhadas (link público expiravel)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pastas_compartilhadas (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    pasta_id       INTEGER NOT NULL REFERENCES pastas(id) ON DELETE CASCADE,
    token_acesso   TEXT NOT NULL UNIQUE,
    expira_em      TEXT NOT NULL,
    criado_em      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_pastas_compartilhadas_token ON pastas_compartilhadas(token_acesso);

-- ---------------------------------------------------------------------
-- Alertas de nova evidência
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS alertas (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id       INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    consulta         TEXT NOT NULL,
    canal            TEXT NOT NULL DEFAULT 'email',
    contato          TEXT NOT NULL,
    ativo            INTEGER NOT NULL DEFAULT 1,
    ultima_execucao  TEXT,
    criado_em        TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_alertas_usuario ON alertas(usuario_id);
