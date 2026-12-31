# plan.md: Dashboard para o Claude Code

Estado atual: **código das fases 0 a 9 feito; falta validar com sessões reais**

## Por validar
- [ ] Correr `make hooks` (altera `~/.claude/settings.json`) e abrir uma sessão nova do Claude
- [ ] Fase 2: uma sessão real fica registada
- [ ] Fase 4: confirmar com eventos reais como surgem as skills e os comandos escritos à mão
- [ ] Fase 5: iniciar sessão no `claude` do terminal e fazer uma tarefa completa
- [ ] Fase 6: comparar os números com uma sessão verificada à mão
- [ ] Fase 8: lançar um agente e confirmar que aparece como "A correr agora" e deixa de aparecer no fim, também se o interromperes
- [ ] Fase 8: escrever `/clear` e `/resume` no terminal do dashboard e confirmar que a página passa para a sessão nova
- [ ] Fase 9: com uma sessão real, aprovar, recusar e recusar com uma mensagem um pedido de autorização, e responder a uma pergunta; confirmar que o estado aparece e desaparece
- [ ] Fase 9: ativar os avisos no browser e confirmar que a notificação do Windows aparece
- [ ] Fase 9: começar uma sessão real com uma tarefa, com uma skill e com um agente (só testado com um `claude` falso)

## Arquitetura
```
claude (terminal) --hooks--> FastAPI --> PostgreSQL
                              |  ^
                   WebSocket  |  | lê .claude/ e plugins
                              v
                      React + Chakra + xterm.js
```

## Fase 0: Base
- [x] Criar o repositório a partir de `web-starter-chakra`
- [x] `make setup`, depois `make api` e `make web`
- [x] Confirmar na documentação que eventos de hook aceitam `type: "http"`; nos restantes usar um hook `command`. Resultado: aceitam, exceto o `SessionStart`; usa-se `command` com `async` em todos, porque uma ligação recusada demora 2 s no Windows

Feito quando: a app abre em http://localhost:5173 e `make check` passa.

## Fase 1: Tema e layout
- [x] Em `frontend/src/theme/index.ts`, trocar a escala `brand` (azul) por laranja (500: `#f97316`)
- [x] Fundos escuros por tokens semânticos (`bg` `#0f0f10`, `bg.panel` `#18181b`)
- [x] Forçar o modo escuro (classe `dark` no `index.html`; o `next-themes` saiu)
- [x] Texto escuro sobre laranja (`brand.contrast`), porque o branco tem pouco contraste
- [x] Layout: barra lateral (projetos), painel central (atividade), gaveta inferior (terminal)

Feito quando: o esqueleto está navegável, escuro e laranja.

## Fase 2: Receber eventos
- [x] Feature `events`: `POST /api/events`, modelos `Session` e `Event`, migração
- [x] Instalador dos hooks (`make hooks`) para `~/.claude/settings.json`: SessionStart, UserPromptSubmit, UserPromptExpansion, PreToolUse, PostToolUse, SubagentStart, SessionEnd. Também PostToolUseFailure (erros), SubagentStop, Stop e Interrupt (fim da resposta)
- [x] Os hooks não podem bloquear o Claude se o dashboard estiver parado
- [x] Token no pedido; não guardar segredos presentes nos argumentos das ferramentas

Feito quando: uma sessão real fica registada na base de dados.

## Fase 3: Atividade ao vivo
- [x] WebSocket `/api/ws/events` (no `vite.config.ts`, o proxy precisa de `ws: true`)
- [x] Sessões ativas por projeto
- [x] Linha temporal de ferramentas, subagentes e erros

Feito quando: o que o Claude faz aparece em cerca de um segundo.

## Fase 4: Comandos, skills e plugins
- [x] Feature `inventory`: ler `.claude/` do projeto, `~/.claude/` e plugins instalados
- [x] Cruzar o inventário com os eventos: "a usar agora", número de usos, última vez
- [ ] Verificar com eventos reais como surgem as skills e os comandos escritos à mão

Feito quando: correr uma skill acende o respetivo cartão.

## Fase 5: Terminal
- [x] Backend: pseudo-terminal a correr `claude` na pasta do projeto (Linux, macOS, WSL e também Windows, via ConPTY), ligado por WebSocket
- [x] Frontend: `@xterm/xterm` + `@xterm/addon-fit`, com carregamento diferido
- [x] Subir os limites de `bundle-budget.json` e justificar no commit
- [x] Só `127.0.0.1`, validação de `Origin` e token; só pastas de uma lista permitida
- [x] Redimensionar, fechar o processo e voltar a ligar

Feito quando: consegues fazer uma tarefa completa sem sair do dashboard.

## Fase 6: Estatísticas
- [x] Duração, prompts, ferramentas mais usadas, taxa de erro
- [x] Tokens, custo e contexto (avaliar status line ou OpenTelemetry). Escolhido: a transcrição da sessão, que já tem tudo e não exige configuração
- [x] Gráficos por sessão e por projeto

Feito quando: os números batem certo com uma sessão verificada à mão.

## Fase 7: Acabamento
- [x] Estados de carregamento, vazio e erro
- [x] Limpeza de eventos antigos
- [x] Revisão de segurança do terminal e da ingestão
- [x] README com a instalação dos hooks

## Fase 8: Uma página por sessão
Cada sessão tem a sua página, `/sessions/<id>`, com números, terminal, skills, plugins e atividade visíveis ao mesmo tempo.

```
+----------+-----------------------------------------------------+
| Projetos | projeto · modelo · estado               [Fechar]    |
|          | duração  prompts  erros  tokens  contexto  custo    |
| Sessões  +--------------------------------+--------------------+
| + Nova   |                                | Skills e comandos  |
|          |           Terminal             | Plugins            |
|          |                                | Ferramentas        |
|          |                                | Linha temporal     |
+----------+--------------------------------+--------------------+
```
Em ecrãs estreitos fica tudo numa coluna.

### Decisões
- O terminal passa a ser um por sessão, em vez de um por pasta. Pode haver vários na mesma pasta.
- Sessão nova: `claude --session-id <uuid>`, com o id criado pela API, para a página existir logo.
- Sessão terminada: botão "Retomar aqui", que corre `claude --resume <id>`.
- Sessão aberta noutra janela: tudo ao vivo menos o terminal, porque não é possível ligar a um terminal alheio. Retomá-la pede confirmação: com dois processos na mesma sessão podem perder-se mensagens.
- `/clear` e `/resume` devem mudar o id da sessão a meio (a confirmar em 8.0). O processo leva uma variável de ambiente com o id do terminal, os hooks devolvem-na num cabeçalho e a página segue para a sessão nova.
- A ligação terminal–sessão fica em memória, porque os terminais também acabam com a API. Sem migração.
- As páginas globais "Estatísticas" e "Skills e plugins" ficam, para comparar sessões e projetos. A gaveta inferior do terminal sai.

### 8.0 Confirmar antes de construir
- [x] `--session-id`: o `SessionStart` traz esse id (hook confirmado com `claude -p`; em modo interativo confirmei só que o `claude` arranca)
- [ ] `/clear` e `/resume` numa sessão real: que `session_id` e `source` chegam aos hooks. `--resume` está confirmado (mesmo id, `source: resume`); o `/clear` só corre com login. O código segue o id que o hook trouxer, por isso serve nos dois casos
- [x] A variável de ambiente chega ao comando do hook no Windows

### 8.1 Backend
- [x] `terminal`: guardar por id de terminal; abrir uma sessão nova ou retomar; listar terminais com a sessão e a pasta de cada um
- [x] Retomar só sessões registadas, com id UUID, e só em pastas de `TERMINAL_DIRS`
- [x] `events`: ler o cabeçalho do terminal e atualizar a sessão que ele mostra; hooks novos no instalador
- [x] Números e ferramentas de uma só sessão
- [x] `inventory`: filtro por sessão (usos nessa sessão, "a usar agora"); plugins com os usos somados das suas skills
- [x] Testes: duas sessões na mesma pasta, retomar, `/clear`, pasta não permitida, id inválido

### 8.2 Frontend
- [x] Rota `/sessions/$id` e página com o layout acima; a feature nova junta as peças de `stats`, `inventory`, `activity` e `terminal`, e o que for comum passa para `shared/`
- [x] Skills e plugins: primeiro os usados na sessão, com os restantes disponíveis recolhidos
- [x] Terminal: ligado, "Retomar aqui", aberto noutra janela, pasta não permitida
- [x] Página inicial: lista de sessões e "Nova sessão" com escolha de pasta; clicar abre a página da sessão
- [x] Trocar de sessão não fecha o processo; a lista mostra quais têm terminal aberto
- [x] Carregamento, sessão inexistente e à espera do primeiro evento (com aviso se faltarem os hooks)

### 8.3 Fecho
- [x] `make check`, testes do terminal em Linux, verificação no browser (desktop e 375 px)
- [x] README atualizado
- [x] Agentes ao lado das skills: os disponíveis (projeto, utilizador, plugins e os de origem) e os que estão a correr, mesmo em segundo plano

Feito quando: abres duas sessões do mesmo projeto, cada uma na sua página com o seu terminal e os seus números, e um `/clear` não separa a página do terminal.

## Fase 9: O que falta para ser um "agentic OS"
Ideias tiradas da Agent View do Claude Code, do octomux, do Codeman e do Mission Control. Por ordem de valor para uso pessoal; cada uma pode avançar sozinha.

- [x] Visual novo: navegação na barra lateral, página em painel, sessões agrupadas por estado com "À espera de ti" primeiro, listas densas no inventário
- [x] 9.1 "Precisa de autorização" (e perguntas do Claude): hook `PermissionRequest`, que chega logo e diz a ferramenta (o `Notification` só chega 6 s depois e não a diz). Limite: nada avisa quando aprovas, por isso o estado só sai quando a ferramenta termina
- [x] 9.2 Aviso fora da página: número de sessões à espera no título do separador e notificação do browser ("Ativar avisos")
- [x] 9.3 Sessões com nome (o que lhe deste, ou o primeiro prompt) e uma linha com o que estão a fazer
- [x] 9.4 Começar com uma tarefa: página "Nova sessão" com projeto, skill ou agente (`--agent`) e prompt. Se `CLAUDE_COMMAND` for um `.cmd`, recusa prompts com caracteres que o cmd.exe interpretaria
- [x] 9.5 Grelha de terminais: página "Terminais" com todos os que estão abertos
- [x] 9.6 Alterações da sessão: vista "Alterações" por cima do terminal, com o `git diff` desde o último commit, lido de 5 em 5 s enquanto está aberta. Dos ficheiros ainda fora do git só mostra o nome
- [x] 9.7 Memória: página só de leitura com os `CLAUDE.md` (raiz e um nível de subpastas), as regras e as notas que o Claude guardou

Fora: quadro kanban, agendamento e orquestração entre agentes. São produtos inteiros e parte disso já existe no Claude Code.

## Como executar
Uma `/feature` por fase (2 a 6), partindo de uma árvore git limpa. Rever o plano proposto antes de aprovar.
