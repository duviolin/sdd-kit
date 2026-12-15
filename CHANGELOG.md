# Changelog

Todas as mudanças relevantes do sdd-kit ficam registradas aqui.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto usa
[versionamento semântico](https://semver.org/lang/pt-BR/):

- **MAJOR** quando muda um formato que o projeto-alvo já tem versionado (`state.md`, trava,
  estrutura de `specs/`) ou quando uma skill deixa de existir.
- **MINOR** para skill, hook, template ou opção nova que não quebra quem já usa.
- **PATCH** para correção e documentação.

A versão fica em `.claude-plugin/plugin.json` e em `.claude-plugin/marketplace.json`, sempre
iguais (a CI confere), e cada versão publicada ganha uma tag `vX.Y.Z`.

## [2.1.0] — 2026-12-15

### Adicionado
- **Painel ao vivo** (`sddctl.py dashboard`): página local que mostra cada feature em execução no
  fluxo de fases (com o modelo de cada fase e a parada de aprovação), a task atual, os subagentes
  abertos e terminados, a linha do tempo, o custo estimado por fase e por modelo e o perfil ativo.
  Atualiza sozinha a cada 1,5 s. Nada sai da máquina.
- Hook `sdd-events` (PreToolUse Skill/Agent, PostToolUse Agent, UserPromptSubmit, Stop) e eventos
  do `sddctl` (log e travas) em `.sdd/events.jsonl`. Só grava em projeto que usa o kit;
  `"events": false` desliga.
- Modo demonstração (`--demo`, `?demo=1` ou abrir `docs/painel.html` direto), com um roteiro
  simulado de uma feature completa e um bug em paralelo, para GIF e vídeo de divulgação.
  `docs/painel-demo.gif` gerado a partir dele.
- `billing` em `.sdd/config.json`: `"plan"` (padrão, Pro/Max/Team) faz o painel e o `sdd-report`
  falarem em **consumo** (tokens e fatia de cada modelo), com o US$ rotulado como "equivalente a
  preço de API"; `"api"` mostra como custo.
- `usage.py` informa os modelos que **rodaram** em cada fase (`by_phase.*.models`); o painel mostra
  isso e avisa quando a fase rodou num modelo diferente do planejado.

### Corrigido
- **Consumo de subagente caía na fase errada.** O `usage.py` agora atribui cada turno à fase em
  vigor na hora em que ele rodou; antes o Haiku do backlog/analyze aparecia sob delivery.
- **Trava presa na `main`.** `lock acquire` estando numa branch protegida exige `--branch`; antes
  a trava ficava na `main` e o guard negava tudo na branch da feature criada depois.
- **Troca de modelo por fase agora é garantida, não só pedida.** Novo hook `sdd-model.py`
  (`model_enforce: "block"`, padrão): com feature ativa e a sessão num modelo diferente do da
  fase, o agente principal não edita/lê código nem abre subagente no modelo errado; o trabalho
  só anda num subagente com o modelo da fase. O modelo da sessão vem do `SessionStart` /
  `PostModelSwitch` (ou do transcript); chamadas de subagente são reconhecidas pelo `agent_id`.
  A fase da trava passa a ser atualizada pelo hook quando a skill da fase é chamada.
  `"warn"` só avisa; `"off"` desliga.
- **Autonomia `phase` ignorada num "segue".** O lembrete da fase só chegava quando a skill
  carregava; nas mensagens seguintes o modelo voltava a pedir ok a cada task (teste real: 12
  "segue" para 12 tasks). Agora o hook de prompt, enquanto há feature ativa na branch, devolve a
  cada mensagem do humano a fase, o modelo obrigatório e a autonomia. Relatórios de subagente não
  recebem o lembrete.
- **`sdd-analyze` não virava fase.** O backlog fazia a análise de cabeça, no modelo dele. Agora o
  backlog chama a skill `sdd-analyze`, que delega ao modelo da fase (Haiku no perfil econômico).
- **Modelo por fase não trocava quando a skill disparava sozinha.** O `model:` do frontmatter só
  vale quando a pessoa digita `/sdd-kit:<skill>`; por linguagem natural a sessão mantém o modelo
  dela (documentado pelo Claude Code). Num teste real, um `sdd-quick` rodou inteiro em Opus. Agora
  toda skill (menos `sdd-state`) compara o modelo da fase com o da sessão e, se forem diferentes,
  delega o trabalho a um subagente com o modelo certo. `sddctl.py model` passa a imprimir só
  `<modelo> (<origem>)`. Documentação corrigida no README, na landing e em `model-selection.md`.
- **`merge_guard` contornado com `git checkout main && git merge …`** disparado de uma branch de
  feature (achado no teste no Mac). O guard agora acompanha `checkout`/`switch` dentro do próprio
  comando e também cobre `pull`, `rebase`, `cherry-pick` e `am` na branch protegida.
- **Fases do perfil econômico rodavam inline em Sonnet.** O modelo pulava a delegação. Agora a
  seção de modelo é a primeira de cada skill ("obrigatório") e um hook `PostToolUse` em `Skill`
  devolve ao modelo, logo que a skill carrega, o modelo obrigatório da fase e a autonomia
  (no delivery em `phase`: não perguntar "posso seguir?" entre as tasks).
- **Relatório de subagente contava como mensagem do humano.** Subagentes em segundo plano entregam
  o resultado pelo mesmo canal do prompt; o `sdd-prompt` agora ignora esses textos, então um
  relatório com "pode mergear" não libera mais o `merge_guard`. O painel também passou a mostrar o
  subagente rodando até o relatório chegar.

## [2.0.0] — 2026-12-15

Modos de trabalho. É MAJOR porque muda o formato da trava e do `state.md`; veja "Migração".

### Adicionado
- **`sdd-quick`** — modo leve para bug e ajuste pequeno: problema em um parágrafo, teste
  vermelho, correção, prova verde, gates e registro em `quick.md`, sem design nem backlog. A
  triagem é automática (até 2 arquivos de código, sem contrato público, provável com um teste) e
  ele escala para o fluxo completo se a mudança crescer. Template `quick.md`.
- **Autonomia configurável** — `autonomy` (`task` | `phase` | `acceptance`, padrão `task`) para o
  fluxo completo e `quick_autonomy` (padrão `acceptance`, ou seja, para só no aceite) para o leve.
  A aprovação dos requisitos nunca é pulada.
- **Paralelismo** — trava por feature no diretório comum do git (vista por todas as worktrees),
  `sddctl.py lock acquire|update|release`, `status` (todas as worktrees), `worktree` (cria a
  worktree da nova feature) e `max_parallel`. Tasks `[P]` podem ir para subagentes em paralelo.
- **Modelo por fase configurável** — perfis `economico` (~55% do custo), `equilibrado` (padrão,
  o atual) e `maximo` (~145%), com override por fase (`models`). Quando o modelo configurado
  difere do padrão, a fase roda num subagente com ele. O `sdd-constitution` pergunta o perfil na
  primeira configuração; o `sdd-state` troca por linguagem natural ("usa o perfil econômico",
  "põe opus no delivery") e mostra o perfil ativo. `sddctl.py set`, `models`, `model`.
- **Spec viva opcional** — `living_docs` (ex.: `docs/features`): o aceite atualiza a página da
  capacidade com o comportamento atual. Template `feature-doc.md`.
- **Extensões do projeto** — gates em `.sdd/gates/*.md` (checklists por fase, bloqueantes ou não,
  como o P7 de segurança do Clave) e guidelines próprias em `.sdd/guidelines/`. `sddctl.py gates`
  e template `gate.md`. Seções "Gates do projeto" e "Spec viva" no `acceptance.md`.
- Exemplo `todo-api` ganhou um bug resolvido pelo modo leve (`002`), um gate de segurança e a
  spec viva `docs/features/tarefas.md`.

### Alterado
- `state.md` passa a ter uma tabela "Em execução" (uma linha por feature ativa).
- `sdd-report` conta transcripts de subagentes e a fase `quick`, e cita o perfil de modelo.
- Todas as skills consultam `sddctl.py model <fase>` e delegam quando o usuário escolheu outro modelo.

### Migração
- A trava sai de `.sdd/lock` e vai para `.git/sdd-locks/<feature>.json` (via `sddctl.py lock`).
  Um `.sdd/lock` antigo continua sendo respeitado até ser liberado; não é preciso fazer nada.
- `state.md`: troque o bloco "Em execução (LOCK)" pela tabela do novo template quando for mexer
  nele (o `sdd-state` faz isso ao adquirir a próxima trava).

## [1.4.0] — 2026-12-15

Lições do Clave levadas de volta para o kit.

### Adicionado
- `.sdd/config.json` com opções do projeto, todas desligadas por padrão.
- Hook `sdd-guard` com duas garantias opcionais:
  - `require_sdd` — "use o kit" (versão genérica do `sdd-obrigatorio.py` do Clave): bloqueia
    edição de código sem feature ativa na branch.
  - `merge_guard` — "merge só com palavra do humano" (P5 do Clave): bloqueia `gh pr merge`,
    merge via API, `git merge` e `git push` em branch protegida até o humano escrever a palavra.
- Hook `sdd-prompt` (UserPromptSubmit) que registra a palavra de merge digitada pelo humano.
- `sdd/scripts/sddctl.py`: `init`, `config`, `next-id`, `log`, `compact-state`.
- `specs/HISTORY.md`: histórico append-only das features.

### Alterado
- `state.md` agora é curto: trava, em execução, próxima ação e fila. O histórico saiu dele.
- `sdd-lock` também bloqueia Bash que grava (`git commit/push`, `sed -i`, `>`, `tee`, `rm`, `mv`…)
  fora da branch dona, e acha a raiz do projeto a partir de subpastas.
- Numeração de specs olha todas as branches locais e remotas (`sddctl.py next-id`), o que evita
  o caso de duas branches pegarem o mesmo número. Opção `numbering: "date"` para `AAAAMMDD-slug`.

### Migração
- Projeto com histórico dentro do `state.md`: rode `sddctl.py compact-state` uma vez (ou peça
  "enxuga o state" ao `sdd-state`). Nada é perdido; as linhas vão para `specs/HISTORY.md`.
- Coloque `.sdd/lock` e `.sdd/merge-approval` no `.gitignore` (`sddctl.py init` faz isso).

## [1.3.0] — 2026-12-15

### Adicionado
- Testes automatizados (pytest) para o hook `sdd-lock`, para o agregador `usage.py` e para a
  estrutura do plugin (manifestos, frontmatter das skills, assets citados, hooks).
- CI no GitHub Actions: roda os testes em Python 3.10 e 3.13 e valida o plugin com
  `claude plugin validate` a cada PR.
- Projeto de exemplo `examples/todo-api/`: uma API de tarefas com a trilha completa da spec
  `001` (requirements → design → tasks com vermelho e verde → acceptance).
- Este `CHANGELOG.md`, `CONTRIBUTING.md` e modelos de issue e de PR.

## [1.2.1] — 2026-09-19

### Alterado
- Diagrama do fluxo mostra `sdd-state` e `sdd-report` como transversais.

## [1.2.0] — 2026-09-19

### Adicionado
- `sdd-report` e `sdd/report/usage.py`: tokens, tempo, mix de modelos e custo estimado por
  feature e por fase, lidos dos transcripts locais.

## [1.1.1] — 2026-09-19

### Alterado
- Documenta o loop de aprovação por task e a estratégia de fallback de modelo.

## [1.1.0] — 2026-09-19

### Adicionado
- Modelo do Claude por fase via `model:` no frontmatter (Opus decide, Sonnet executa, Haiku anota).

## [1.0.0] — 2026-09-05

### Adicionado
- Primeira versão pública: 9 skills `sdd-*`, templates, guidelines, hook `sdd-lock` e
  marketplace do Claude Code.

[2.1.0]: https://github.com/duviolin/sdd-kit/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/duviolin/sdd-kit/compare/v1.4.0...v2.0.0
[1.4.0]: https://github.com/duviolin/sdd-kit/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/duviolin/sdd-kit/compare/c8bc42e...v1.3.0
