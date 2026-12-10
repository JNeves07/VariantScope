# VariantScope

> Da variante genômica ao panorama de ensaios clínicos — com fontes rastreáveis, sem "achados" inventados por IA.

**Aplicação pública:** <https://variant-scope.vercel.app> · documentação em `/api/docs`.

**VariantScope** é uma aplicação full-stack que recebe um rsID (`rs113488022`) ou uma alteração proteica
(`BRAF V600E`, `BRAF p.Val600Glu`) e devolve um **brief de pesquisa**: resolução da variante, significado
ClinVar, literatura PubMed graduada por nível de evidência e o cenário de ensaios do ClinicalTrials.gov —
com status, fase, país, ano de início e *link para o registro original*.

Cada afirmação é rastreável a um PMID, NCT ou rsID. O projeto não escreve conclusões médicas automáticas:
a presença de uma variante em um ensaio **não** implica elegibilidade nem eficácia.

---

## Funcionalidades

- **Entrada flexível**: `rs113488022`, `113488022`, `BRAF V600E`, `braf p.Val600Glu`, `BRAF:p.V600E`, `KRAS G12C`, `EGFR p.(Leu858Arg)`.
- **Resolução via dbSNP/ClinVar** com avisos de rsID mesclado, isoforms alternativas e variantes não codificantes.
- **Busca no PubMed** com strings explícitas, artigos retractados sinalizados e níveis de evidência
  (revisão › ensaio clínico randomizado › estudo clínico › relato de caso › outro).
- **Ranking de ensaios por relevância**:
  - variante exata › mesmo códon › apenas gene › apenas condição;
  - menção em **critério de exclusão** ou como *wild-type/negative* nunca conta como match e vira alerta;
  - status separados (`Recruiting` ≠ `Not yet recruiting`), fase, país e ano de início.
- **Degradação graciosa**: se uma fonte falha, as outras continuam e a interface mostra o status de cada uma.
- **Enriquecimento opcional do ClinVar**: status de revisão e data da última avaliação via E-utilities `esummary`
  para o rsID resolvido, sem exigir chave de API; falhas viram aviso, nunca uma página vazia.
- **Comparação de variantes** (`POST /api/compare` e seção na interface): ensaios comuns, exclusivos, níveis de
  correspondência e divergências em pt-BR, reaproveitando o mesmo orquestrador e cache do brief.
- **Cache TTL** em SQLite (Docker/local) ou memória (Vercel), com chave SHA-256 **sem o texto da consulta**; o
  payload cacheado contém apenas rótulos e termos canônicos, nunca o termo digitado ou filtros em claro.
- **Modo demo offline** (`VTS_DEMO=1`): dados sintéticos, banner visível e links externos desabilitados.
- **API documentada** (OpenAPI/Swagger), healthcheck, JWT para endpoints administrativos, CORS opcional,
  rate limit por IP (com poda do mapa de IPs), CSP e cabeçalhos de segurança.
- **Front-end responsivo e acessível** em HTML/CSS/JS puro: PT/EN, perfil *paciente*/*clínico*, filtros, tabela,
  exportação **CSV e JSON** do brief atual, tema claro/escuro persistente, atalho `/` para focar a busca,
  link de pulo para o conteúdo, foco preservado após re-renderizações, gráfico com barras focáveis e
  respeito a `prefers-reduced-motion`.
- **Leitura em linguagem simples**: no perfil paciente, um resumo automático traduz a classificação do ClinVar
  e conta os ensaios por situação, sempre com o aviso de que não é diagnóstico. A legenda "Como ler este
  relatório" explica os níveis de correspondência e de evidência sem exigir formação na área.

---

## Arquitetura

```mermaid
flowchart LR
  U[Usuário] --> F[Front-end estático\nfrontend/]
  F -->|GET /api/brief| A[FastAPI\napp/routers]
  F -->|POST /api/compare| A
  A --> Cmp[Comparação\napp/compare.py]
  A --> B[Orquestrador\napp/brief.py]
  B --> C[Normalização\napp/normalize.py]
  B --> D[Clientes HTTP\napp/sources.py + app/http.py]
  B --> E[Ranking\napp/ranking.py]
  B --> K[(Cache\nSQLite / memória)]
  D --> S1[(dbSNP / ClinVar)]
  D --> S2[(PubMed E-utilities)]
  D --> S3[(ClinicalTrials.gov v2)]
```

**Separação de responsabilidades**

| Camada | Diretório | Papel |
|---|---|---|
| Apresentação | `frontend/` | Interface estática, i18n, filtros e renderização |
| API | `app/routers/` | Rotas finas, validação de query, tradução de erros |
| Domínio | `app/brief.py`, `normalize.py`, `ranking.py`, `sources.py` | Regras clínicas e parsers |
| Infra | `app/http.py`, `cache.py`, `config.py`, `security.py` | HTTP com retry/rate limit, cache, segredos, JWT |
| Runtime | `api/index.py`, `Dockerfile`, `vercel.json`, `render.yaml` | Serverless, container e PaaS |

---

## Tecnologias

- **Python 3.11+** · FastAPI · Uvicorn · Pydantic · httpx · PyJWT · Mangum
- **SQLite** (cache persistente) · cache em memória no serverless
- **Front-end**: HTML5, CSS3, JavaScript ES6 (sem build, sem framework)
- **Infra**: Docker, Docker Compose, Vercel, Render, GitHub Actions, Dependabot, Ruff, pytest
- **APIs externas**: NCBI Variation Services, NCBI E-utilities, ClinicalTrials.gov API v2

---

## Instalação e execução

### 1. Local (desenvolvimento)

```bash
git clone https://github.com/JNeves07/VariantScope.git
cd VariantScope
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

Abra <http://localhost:8000>. A documentação interativa fica em <http://localhost:8000/api/docs>.

### 2. Modo offline (demo com dados sintéticos)

```bash
VTS_DEMO=1 uvicorn app.main:app --port 8000    # Linux/macOS
$env:VTS_DEMO=1; uvicorn app.main:app --port 8000   # Windows PowerShell
```

O banner de demo aparece na interface e os links externos ficam desabilitados.
No Windows, use o comando PowerShell acima: o alvo `make demo` usa sintaxe de atribuição Unix e depende de um
shell compatível (Git Bash/WSL), não apenas do GNU Make instalado no `cmd.exe`.

### 3. Docker

```bash
cp .env.example .env      # ajuste os segredos
docker compose up -d --build
docker compose logs -f api
```

API em <http://localhost:8000>, healthcheck em <http://localhost:8000/healthz>.
O banco de cache fica no volume `variantscope-data`.

> Requer Docker Compose v2.24+ (uso de `env_file.required`).

### 4. Vercel

Deploy em produção: <https://variant-scope.vercel.app> (espelho da equipe: <https://variant-scope-marcelejoao7-9881.vercel.app>).
Healthcheck: `/api/health`.

**Estado atual do deploy:** a instância pública está com `VTS_DEMO=1`. Os IDs exibidos são sintéticos
(`DEMO-*`, `9000*`) e o banner “MODO DEMO” aparece na interface. Para consultar registros reais, remova
`VTS_DEMO` nas variáveis da Vercel e faça um novo deploy; o repositório continua pronto para as APIs
públicas do NCBI e do ClinicalTrials.gov.

1. Importe o repositório no painel da Vercel (framework: *Other*, runtime Python 3.12).
2. O `vercel.json` usa `@vercel/python` com `api/index.py`; não há build de front-end.
3. Defina as variáveis de ambiente (especialmente `VTS_JWT_SECRET` e `VTS_ADMIN_PASSWORD`).
4. `VTS_CACHE_BACKEND=memory` é o padrão automático na Vercel (`VERCEL=1`), pois o filesystem é efêmero.

```bash
npm i -g vercel
vercel --prod
```

### 5. Render (alternativa)

O `render.yaml` já contém o serviço web. Basta criar o *Blueprint* no painel da Render.

---

## API

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/brief?q=BRAF%20V600E&condition=melanoma&country=Brazil` | Gera o brief (até 60 caracteres em `q`) |
| `POST` | `/api/compare` | Compara dois briefs com `{"q1": "...", "q2": "...", "condition": "...", "country": "..."}` |
| `GET` | `/api/health` | Status, versão, backend de cache e avisos de configuração |
| `GET` | `/healthz` | Healthcheck minimalista para orquestradores |
| `POST` | `/api/admin/token` | Emite JWT com `{"password": "..."}` |
| `GET` | `/api/admin/stats` | Estatísticas do cache (requer `Bearer`) |
| `DELETE` | `/api/admin/cache` | Limpa o cache (requer `Bearer`) |
| `GET` | `/api/docs`, `/api/redoc`, `/api/openapi.json` | Documentação OpenAPI |

Exemplo:

```bash
curl -s "http://localhost:8000/api/brief?q=rs113488022" | python -m json.tool
curl -s -X POST "http://localhost:8000/api/compare" -H "Content-Type: application/json" \
  -d '{"q1":"BRAF V600E","q2":"KRAS G12C"}' | python -m json.tool
```

Erros: `422` entrada inválida, `404` variante não encontrada, `502` fonte indisponível,
`429` limite de requisições excedido, `401` token ausente/inválido.

---

## Variáveis de ambiente

| Variável | Padrão | Finalidade |
|---|---|---|
| `VTS_DEMO` | `0` | Usa dados sintéticos, sem acesso à rede |
| `VTS_CACHE_BACKEND` | `sqlite` (`memory` na Vercel) | Backend do cache TTL |
| `VTS_DB_PATH` | `data/variantscope.sqlite3` | Arquivo SQLite |
| `VTS_CACHE_TTL` | `21600` | Validade do cache em segundos |
| `VTS_RATE_LIMIT` / `VTS_RATE_WINDOW` | `20` / `60` | Limite de buscas por IP |
| `VTS_JWT_SECRET` | valor de desenvolvimento | Segredo HMAC dos tokens |
| `VTS_ADMIN_PASSWORD` | `admin` | Senha para emitir token admin |
| `VTS_CORS_ORIGINS` | vazio | Origens permitidas (separadas por vírgula) |
| `NCBI_API_KEY` / `NCBI_EMAIL` | vazios | Aumentam o limite da API NCBI |

Nenhuma variável nova foi adicionada. O status de revisão do ClinVar usa as mesmas variáveis opcionais do NCBI e
não exige chave; com `VTS_DEMO=1` a resposta é sintética e nenhuma chamada é feita.

Copie `.env.example` para `.env` e **troque os segredos antes de publicar**.

---

## Testes e qualidade

```bash
make check          # Ruff + pytest
node --check frontend/app.js
node -e "require('./frontend/app.js'); globalThis.__VTS_TEST__.serializeCsv([['a','b']])"
docker compose config -q
```

- **62 testes offline**, sem rede e sem credenciais reais.
- Cobertura: normalização de entradas (limite de 60 caracteres), parsers, ranking com caracteres especiais,
  cache (SQLite e memória, inclusive varredura do `-wal` para garantir que o termo digitado não foi gravado),
  ClinVar esummary (sucesso e falha parcial), comparação de briefs, limite de requisições com `429`,
  JWT, healthcheck, cache hit, erros HTTP, CSP e arquivos estáticos.
- O resumo em linguagem simples é uma função pura executada pelo Node nos testes: cobre classificação
  patogênica, ausência de registro no ClinVar, nenhum ensaio e as duas línguas.
- O serializador CSV puro também é verificado no CI com `node -e`, sem dependências npm.
- CI no GitHub Actions roda Ruff, pytest, checagem do JS e do serializador CSV, validação de JSON/YAML,
  `docker compose config` e build da imagem em cada push/PR.
- Dependabot mantém pip, Docker e Actions atualizados.

---

## Privacidade e segurança

- Sem contas, sem cookies e sem analytics.
- A consulta digitada **nunca** é gravada em claro: a chave persistida é um SHA-256 dos parâmetros normalizados e o
  payload cacheado usa rótulo canônico (`BRAF p.V600E`) e termos de busca canônicos sem a condição livre. O cache
  HTTP interno de cada processo usa a URL e os parâmetros apenas em memória e é descartado quando o processo encerra.
- Consultas não são logadas; o `User-Agent` não contém dados do usuário.
- CSP restritiva, `X-Frame-Options: DENY`, `nosniff`, `no-referrer` e `Cache-Control: no-store` na API.
- Rate limit por IP em `/api/brief`, `/api/compare` e `/api/admin/token`, com poda periódica e limite de tamanho
  do mapa; endpoints administrativos exigem JWT HS256 com `iss` e `exp`.

---

## Limitações conhecidas

- Apenas variantes *missense/nonsense* com alteração proteica. Não suporta HGVS `c.`, indels,
  fusões, CNVs nem variantes intrônicas/sinônimas.
- Parsers das APIs públicas foram validados com fixtures; faça uma execução real com internet
  (`rs113488022`) antes de usar em produção.
- Matching por palavras-chave: **não** é inferência de elegibilidade clínica.
- ClinVar é majoritariamente germinativo; significado em tumor exige AMP/ASCO/CAP, OncoKB ou CIViC.
- A Vercel não mantém cache persistente entre invocações.

**Roadmap**: CIViC/OncoKB, bulas FDA/ANVISA, contato de centros de ensaio, briefs salvos,
resumo com verificação automática de citações e exportação PDF nativa (a impressão do navegador já salva em PDF).
O botão "Imprimir / salvar PDF" usa essa impressão do navegador; CSV e JSON são downloads diretos do brief atual.

> **Aviso:** ferramenta de pesquisa e informação — não é aconselhamento médico, diagnóstico nem
> recomendação de tratamento. Converse sempre com seu médico assistente.

---

## Estrutura

```
VariantScope/
├── api/index.py              # entry point serverless (Vercel)
├── app/
│   ├── main.py               # fábrica FastAPI, middleware e estáticos
│   ├── config.py             # variáveis de ambiente
│   ├── cache.py              # TTL em SQLite/memória
│   ├── security.py           # JWT
│   ├── schemas.py            # modelos Pydantic
│   ├── brief.py              # orquestração
│   ├── compare.py            # comparação de dois briefs
│   ├── normalize.py          # parser de entrada
│   ├── sources.py            # clientes dbSNP/ClinVar/PubMed/CTGov
│   ├── http.py               # retry, rate limit e cache HTTP
│   ├── ranking.py            # classificação de ensaios
│   ├── demo_data.py          # transporte offline
│   └── routers/              # health, brief/comparar, admin
├── frontend/                 # index.html, style.css, app.js, assets
├── tests/                    # 62 testes
├── .github/workflows/ci.yml
├── docker-compose.yml
├── Dockerfile
├── vercel.json
├── render.yaml
├── Makefile
└── README.md
```

## Licença

MIT — veja [LICENSE](LICENSE). Use com responsabilidade; dados de saúde exigem conferência profissional.
