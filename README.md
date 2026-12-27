# web-starter-chakra

Template para websites e webapps com **Chakra UI v3** (a variante com Tailwind + shadcn/ui é o [web-starter](https://github.com/helbender/web-starter)): React + TypeScript no frontend, FastAPI no backend, e as mesmas regras, skills e agents de IA em todos os projetos.

## Novo projeto

No GitHub: **Use this template → Create a new repository**. Depois:

```bash
git clone https://github.com/helbender/<novo-repo>
cd <novo-repo>
cp .env.example .env
make dev        # Postgres + API + frontend em Docker, com hot reload → http://localhost:5173
```

Ou no host (precisa de uv e pnpm): `make setup` uma vez, e depois `make api` e `make web` (ou pelo painel de preview do Claude, via `.claude/launch.json`). `make` lista todos os comandos.

Ao abrir o Claude no projeto pela primeira vez, aceita instalar os plugins `ponytail` e `web-kit`.

### Só website (sem backend)

Apaga `backend/`, `Dockerfile`, `docker-compose.yml`, `.github/workflows/release.yml` e os jobs `backend` e `docker` do CI. O `frontend/dist` faz deploy em qualquer host estático (Cloudflare Pages, Netlify).

## Ferramentas na máquina (uma vez)

```bash
winget install astral-sh.uv          # ou: curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows: corre os comandos make no WSL (o Makefile usa sh, grep, awk); Linux/macOS já têm make
npm install -g pnpm                   # ou: corepack enable pnpm
npm install -g @playwright/cli@latest
uv tool install graphifyy
pip install pre-commit                # opcional; depois: pre-commit install
```

## Stack

| | |
|---|---|
| Frontend | pnpm, React 19, Vite, TypeScript, TanStack Router + Query, Chakra UI v3, react-icons, oxlint, Prettier |
| Backend | Python 3.13, FastAPI, Pydantic, SQLAlchemy 2 (async), Alembic, PostgreSQL, uv, ruff, mypy, pytest |
| Tipos | `pnpm gen:api` gera tipos TS a partir do OpenAPI do backend |
| CI | lint, types, testes, migrações vs modelos, build e smoke test da imagem Docker, gitleaks, pip-audit, pnpm audit |
| Deploy | tag `v1.2.3` → CI → imagem em `ghcr.io/helbender/<repo>` → `docker compose up -d` |

## IA

| Onde | O quê |
|---|---|
| `CLAUDE.md` (raiz, `frontend/`, `backend/`) | Regras do projeto |
| `.claude/skills/` | impeccable, design-taste-frontend, vercel-react-best-practices, web-design-guidelines, playwright-cli. Versões fixas em `skills-lock.json`; atualizar com `npx skills update -p` |
| `.claude/settings.json` | Plugins (ponytail, web-kit, web-kit-extras), permissões, hooks |
| `.claude/hooks/` | `guard.mjs` bloqueia `.env` e migrations commitadas; `format.mjs` formata após cada edição; `check.mjs` corre `make check` nas camadas alteradas antes de o Claude terminar |
| `/feature` + `.claude/agents/review-*` | Feature de ponta a ponta: plano, testes primeiro, implementação e ciclo de revisão (legibilidade, performance, boas práticas). Guia: [docs/feature-workflow.md](docs/feature-workflow.md) |
| `.mcp.json` | context7 (docs), chakra-ui (props e exemplos), postgres |
| Plugin [claude-web-kit](https://github.com/helbender/claude-web-kit) | Agents e skills de workflow |
| Global (conta/máquina) | ponytail, skills de marketing, graphify, connectors |
