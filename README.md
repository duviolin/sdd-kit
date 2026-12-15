# sdd-kit — fluxo SDD portátil para o Claude Code

[![CI](https://github.com/duviolin/sdd-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/duviolin/sdd-kit/actions/workflows/ci.yml)
[![versão](https://img.shields.io/github/v/tag/duviolin/sdd-kit?label=vers%C3%A3o&sort=semver)](CHANGELOG.md)
[![licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green)](LICENSE)

Conjunto de **11 skills** (`sdd-*`) + **templates** + **guidelines** + **hook de trava** que
padronizam Spec-Driven Development em **qualquer projeto**, com auditoria persistida no próprio repo.

Documentação visual: **[docs/index.html](docs/index.html)** (abra no navegador).

**Quer ver o resultado antes de instalar?** O [`examples/todo-api`](examples/todo-api) traz uma
API de tarefas pequena com a trilha inteira de uma feature: pedido em EARS, design, tasks com o
teste vermelho e o verde colados, e o veredito do aceite contra o diff.

## Instalar (plugin do Claude Code)

Este pacote é um **plugin + marketplace** do Claude Code. Cole os **dois comandos** abaixo
**dentro de uma sessão do Claude Code** (o terminal interativo do `claude`) — não no terminal
comum do sistema:

```
/plugin marketplace add duviolin/sdd-kit
/plugin install sdd-kit@sdd-kit
```

Depois **abra uma sessão nova**. As skills ficam disponíveis como `/sdd-kit:sdd-requirements`
(e disparam por linguagem natural); a trava (hook `sdd-lock`) é ativada pelo próprio plugin — sem
mexer em `~/.claude` na mão. O `/plugin` sozinho só abre o gerenciador; quem instala é o
`/plugin install` acima.

**Pré-requisitos:** Claude Code numa versão recente (com suporte a plugins) · rodar os comandos
dentro dele · **Python 3** na máquina só para a trava `sdd-lock` (sem ele, as skills funcionam;
só a trava fica inativa).

**Testar localmente** (sem instalar), a partir do clone:

```bash
claude --plugin-dir .
# ou: bash install.sh   (imprime as instruções + valida o pacote)
```

## Layout

```
sdd-kit/
├── .claude-plugin/
│   ├── plugin.json         # manifesto do plugin
│   └── marketplace.json    # manifesto do marketplace (source ".")
├── skills/                 # as 11 skills sdd-* (viram /sdd-kit:sdd-*)
│   └── sdd-{constitution,discovery,requirements,design,backlog,analyze,delivery,acceptance,quick,state,report}/SKILL.md
├── hooks/
│   └── hooks.json          # registra a trava PreToolUse (sdd-lock)
├── sdd/                    # assets referenciados via ${CLAUDE_PLUGIN_ROOT}/sdd
│   ├── templates/          # CONSTITUTION ARCHITECTURE STATE requirements design tasks acceptance report
│   ├── guidelines/         # tdd test-strategy solid defensive-programming rich-domain dry kiss
│   │                       # yagni clean-code error-handling secure-by-default code-review
│   │                       # model-selection (qual modelo do Claude usar em cada fase)
│   ├── report/             # usage.py (agregador de tokens/tempo/custo) + pricing.json (editável)
│   └── hooks/              # sdd-lock.py — o script da trava
├── docs/index.html         # documentação visual
├── docs/painel.html        # painel ao vivo (cópia pública, abre em modo demonstração)
├── examples/todo-api/      # projeto de exemplo com a spec 001 completa
├── tests/                  # testes do kit (pytest) — rodam na CI a cada PR
├── CHANGELOG.md            # histórico de versões (semver)
└── install.sh              # helper de teste local + validação
```

## Fluxo

```
sdd-constitution → sdd-discovery → sdd-requirements → [APROVAÇÃO HUMANA] → sdd-design → sdd-backlog → sdd-analyze → sdd-delivery ⟳ → sdd-acceptance
                                                                                                        (⟳ 1 task → prova → seu ok → próxima)
```

Para **bug e ajuste pequeno** há um caminho curto, o **`sdd-quick`**: um parágrafo de problema,
teste vermelho, correção, prova verde e registro em `quick.md`, sem design nem backlog. A skill
decide sozinha qual caminho usar pelo tamanho do pedido e escala para o fluxo completo se a
mudança crescer.

```
sdd-quick:  problema → vermelho → correção → verde → gates → quick.md   (para só no fim, por padrão)
```

No fluxo completo, você aprova em **dois momentos**: no pedido (`sdd-requirements` sempre para e espera o "aprovado")
e **a cada task** — `sdd-delivery` fecha uma task com a prova, para, e só segue pra próxima com o seu
ok. Assim o desvio aparece cedo, não no fim. Quer menos paradas? A **autonomia** é configurável:
`task` (padrão, para a cada task), `phase` (para no fim do delivery) ou `acceptance` (só no
veredito). A aprovação do pedido nunca é pulada.

`sdd-state` é transversal: mantém as **travas por feature**, o `state.md` (curto: o que está
rodando, onde paramos, a fila) e o `specs/HISTORY.md` (o passado, append-only). Várias features
podem andar **em paralelo**, cada uma na sua worktree (`sddctl.py worktree`); o hook `sdd-lock`
impede que uma sessão escreva na worktree de outra feature, inclusive por Bash.

## Garantias opcionais do projeto

Ligadas em `.sdd/config.json` (crie com `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py init`):

- **`require_sdd`** — "use o kit": nada de editar código sem uma feature SDD ativa na branch.
- **`merge_guard`** — merge só depois que o **humano** escrever "mergeia" (ou outra palavra
  configurada). Um hook lê o que a pessoa digitou; o modelo não consegue se autorizar.
- **`numbering`** — specs numeradas sem colisão entre branches paralelas (`seq`) ou por data (`date`).
- **`autonomy`** / **`quick_autonomy`** — onde o fluxo para (`task`, `phase`, `acceptance`).
- **`model_profile`** / **`models`** — perfil de modelo e ajuste por fase.
- **`max_parallel`** — quantas features podem rodar em paralelo.
- **`living_docs`** — **spec viva**: o aceite atualiza `docs/features/<capacidade>.md` com o
  comportamento atual.
- **Gates do projeto** — checklists em `.sdd/gates/*.md` (ex.: segurança) que o kit aplica nas
  fases que você escolher, sem editar o kit. Modelo em `sdd/templates/gate.md`.

Detalhes e todas as chaves em [`sdd/README.md`](sdd/README.md#configuração-do-projeto-sddconfigjson).

## Painel ao vivo

![Painel do sdd-kit em modo demonstração](docs/painel-demo.gif)

Uma página local que mostra o kit trabalhando: a fase de cada feature (com o modelo que está
rodando), a parada de aprovação, a task atual, os subagentes abertos e o custo estimado por fase.
Peça "abre o painel" ou rode, na raiz do projeto:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py dashboard     # http://127.0.0.1:8765/
python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py dashboard --demo   # roteiro simulado, para GIF/vídeo
```

Os hooks do plugin gravam os eventos em `.sdd/events.jsonl` (fase iniciada, subagente criado e
terminado, mensagem do humano, espera) e o `sddctl` junta com as travas e o `usage.py`. Nada sai
da máquina; `"events": false` no `.sdd/config.json` desliga. Sem servidor, abrir
[`docs/painel.html`](docs/painel.html) direto no navegador mostra a demonstração.

## Modelo por fase (troca automática, com perfis)

Cada skill declara no frontmatter (`model:`) o modelo do Claude indicado pra fase — **Opus** pensa
(constitution, discovery, requirements, design, acceptance), **Sonnet** executa (backlog, analyze,
delivery) e **Haiku** anota (state). Quando a fase pede um modelo diferente do da sua sessão, a
skill roda o trabalho num **subagente** com esse modelo (o `model:` do frontmatter só vale quando
você digita o comando, não quando a skill dispara sozinha). Dica: abrir a sessão com
`claude --model sonnet` deixa a execução direta e só sobe para Opus nas decisões. O painel e o
`sdd-report` mostram o modelo que **rodou** em cada fase. O racional completo e o fallback estão
em `sdd/guidelines/model-selection.md`.

Esse é o perfil **equilibrado**, o padrão recomendado. Dá para trocar por **`economico`** (~55% do
custo: Sonnet nas decisões, Haiku no mecânico) ou **`maximo`** (~145%: Opus em quase tudo), e
ainda ajustar fases soltas por cima do perfil. O `sdd-constitution` pergunta na primeira vez; depois
é só pedir: "usa o perfil econômico", "põe opus no delivery". Fica em `.sdd/config.json`:

```json
{ "model_profile": "economico", "models": { "design": "opus" } }
```

## Métricas & relatório (`sdd-report`)

Depois de usar o SDD, `sdd-report` gera um `report.md` pra **justificar/analisar o uso** (no plano
Pro/Max o foco é consumo de tokens; `"billing": "api"` mostra como custo) — juntando
duas fontes **locais** (nada sai da máquina):

- **Esforço** (dos transcripts do Claude Code): tokens, tempo, turnos, **mix de modelos** e **custo
  estimado**, atribuídos por **feature** (branch) e por **fase** (a skill `sdd-*` ativa).
- **Qualidade & governança** (dos artefatos SDD): cobertura de evidência, defeitos pegos pelo
  `analyze` antes de codar, re-trabalho, checkpoints humanos e o veredito do `acceptance`.

Rode com "relatório", "métricas", "quanto custou". O custo é **estimativa** via
`sdd/report/pricing.json` (editável). O agregador é determinístico:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/sdd/report/usage.py --project-dir . [--branch feat/<slug>]
```

Cada feature gera uma trilha versionada em `specs/<NNN>-<slug>/` no projeto-alvo.

## Desenvolvimento

```bash
python3 -m pytest -q tests                      # hooks, scripts e estrutura do plugin
(cd examples/todo-api && python3 -m pytest -q)  # o exemplo
claude plugin validate .
```

A CI roda tudo isso a cada PR. Mudanças por versão em [CHANGELOG.md](CHANGELOG.md); como
contribuir em [CONTRIBUTING.md](CONTRIBUTING.md).
