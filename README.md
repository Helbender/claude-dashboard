# claude-dashboard

Dashboard local para acompanhar o Claude Code a trabalhar: atividade ao vivo, skills, comandos, agentes e plugins (os que existem e os que estão a ser usados), estatísticas e um terminal com o `claude`. Cada sessão tem a sua página, com tudo no mesmo ecrã.

**Uso pessoal, só em `127.0.0.1`.** O terminal dá acesso à máquina: nunca publiques isto nem o exponhas na rede.

## Instalar

Precisa de Docker (para o Postgres), uv, pnpm e do `claude` no PATH. No Windows, também do Git Bash.

```bash
make setup      # .env, dependências, Postgres e migrações
make hooks      # liga o Claude Code ao dashboard
```

`make hooks` acrescenta os hooks a `~/.claude/settings.json`, sem mexer nos teus, e guarda a versão anterior em `settings.json.dashboard-backup`. Aplicam-se às sessões do Claude que abrires a seguir. `make hooks-remove` retira-os. Se atualizares o dashboard, corre `make hooks` outra vez: os comandos podem ter mudado.

## Usar

Em dois terminais:

```bash
make serve      # API em http://localhost:5000
make web        # dashboard em http://localhost:5173
```

A API e o frontend correm no host, não em Docker (`make dev`), para verem `~/.claude`, os projetos e o `claude`. Se as portas estiverem ocupadas pela stack Docker, para-a com `make dev-down`.

`make api` é a versão com recarregamento, para desenvolver. Reinicia a cada alteração em `backend/` e isso fecha os terminais abertos, por isso no dia a dia usa `make serve`.

### Configuração (`.env`)

| Variável | Para quê |
|---|---|
| `TERMINAL_DIRS` | Pastas onde o terminal pode abrir, em JSON: `["C:/Users/eu/projetos/app"]`. Por omissão, só este repositório |
| `CLAUDE_COMMAND` | Caminho do `claude`, se não estiver no PATH |
| `RETENTION_DAYS` | Dias sem atividade até uma sessão ser apagada (30) |
| `ALLOWED_ORIGINS` | Endereços do dashboard, em JSON, se mudares a porta do frontend |

## Como funciona

```
claude --hooks (curl)--> FastAPI --> PostgreSQL
                          |   ^
               WebSocket  |   | lê ~/.claude, .claude/ e plugins
                          v   |
                    React + Chakra + xterm.js
```

- **Hooks:** cada evento corre um `curl` em segundo plano, por isso o Claude não espera pelo dashboard. Só `SessionEnd` e `Interrupt` esperam, no máximo 1 s. São hooks `command` e não `http` porque o `SessionStart` não aceita `http` e porque, no Windows, uma ligação recusada demora cerca de 2 s.
- **O que fica guardado:** o tipo de evento, a ferramenta e uma linha de resumo (comando, ficheiro ou prompt, até 300 caracteres) com os segredos reconhecidos ocultados. O conteúdo dos ficheiros, o resultado das ferramentas e os argumentos de ferramentas MCP nunca são guardados. A ocultação é feita por padrões: um segredo sem formato reconhecível pode passar.
- **Tokens, contexto e custo:** lidos da transcrição da sessão no fim de cada resposta. O custo é o que o Claude Code regista ao fechar a sessão; até lá aparece "Ao fechar". Uma sessão duplicada (fork) conta também as mensagens que herdou.
- **Terminal:** um `claude` por sessão, e podes ter várias na mesma pasta. Sair da página ou recarregá-la não o termina; "Fechar processo" ou parar a API, sim. Uma sessão terminada continua com "Retomar aqui".
- **Precisa de autorização:** aparece quando o Claude pede autorização ou faz uma pergunta. O Claude Code não avisa quando aprovas, por isso um comando demorado fica assim até terminar.
- **Avisos:** o título do separador conta as sessões à espera de ti. "Ativar avisos" liga as notificações do browser, que só aparecem com o dashboard aberto num separador e outra janela à frente.
- **Começar com uma tarefa:** a primeira mensagem vai na linha de comandos do `claude`. No Windows isso pede o `claude.exe`: com um `.cmd`, só passam letras, números e pontuação simples.
- **Alterações:** o `git diff` da pasta desde o último commit, mesmo que não tenha sido a sessão a mudar os ficheiros. Nada disto é guardado.
- **Sessões abertas noutra janela:** aparecem ao vivo, mas sem terminal, porque não é possível ligar a um terminal alheio.
- **`/clear` no terminal:** o Claude Code pode passar para outra sessão. A página segue-o: o processo leva o id do terminal em `CLAUDE_DASHBOARD_TERMINAL` e os hooks devolvem-no.

### Segurança

- A receção de eventos exige um token, criado em `~/.claude-dashboard/hook-header`.
- A API só aceita pedidos com `Host` local, e os WebSockets só com `Origin` do dashboard.
- O terminal exige ainda uma ligação da própria máquina, um bilhete de uso único válido por 30 s e uma pasta de `TERMINAL_DIRS`.
- Isto protege de outros sites e de outras máquinas. Não protege de outros programas a correr com o teu utilizador, que já têm o mesmo acesso.

## Ferramentas na máquina (uma vez)

```bash
winget install astral-sh.uv          # ou: curl -LsSf https://astral.sh/uv/install.sh | sh
winget install ezwinports.make        # Windows, a correr no Git Bash; Linux/macOS já têm make
npm install -g pnpm                   # ou: corepack enable pnpm
npm install -g @playwright/cli@latest
uv tool install graphifyy
pip install pre-commit                # opcional; depois: pre-commit install
```

Criado a partir de [web-starter-chakra](https://github.com/helbender/web-starter-chakra).

## Stack

| | |
|---|---|
| Frontend | pnpm, React 19, Vite, TypeScript, TanStack Router + Query, Chakra UI v3, react-icons, oxlint, Prettier |
| Backend | Python 3.13, FastAPI, Pydantic, SQLAlchemy 2 (async), Alembic, PostgreSQL, uv, ruff, mypy, pytest |
| Tipos | `pnpm gen:api` gera tipos TS a partir do OpenAPI do backend |
| CI | lint, types, testes, migrações vs modelos, build e smoke test da imagem Docker, gitleaks, pip-audit, pnpm audit |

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
