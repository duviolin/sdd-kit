---
name: sdd-state
model: haiku
description: >-
  Manages the project's execution state and per-feature locks. Auto-use when
  starting, pausing, resuming or finishing SDD work, when the user says "onde
  paramos", "retomar", "status", "trava", "lock", "o que está rodando", "em
  paralelo", "worktree", "perfil de modelo", "usa o perfil econômico", "põe opus
  no delivery", "painel", "dashboard", "abre o painel", or when any SDD skill
  needs to know what is in progress.
  Reads/updates state.md, the locks (sddctl.py) and specs/HISTORY.md.
---

# sdd-state

Mantém a **fonte de execução** do projeto:

- **travas por feature** (`sddctl.py lock …`) — guardadas no diretório comum do git, vistas por
  todas as worktrees do clone e nunca versionadas. Reforçadas pelo hook `sdd-lock`;
- **`state.md`** (raiz, **curto**) — uma linha por feature ativa, próxima ação e fila;
- **`specs/HISTORY.md`** — o passado, append-only (`sddctl.py log`).

Utilitário: `CTL="python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py"` (rodar na raiz da worktree).

## Ações

- **status / onde paramos:** `$CTL status` (features ativas em **todas** as worktrees) + `state.md`.
  Dizer feature, etapa, task, branch, worktree e a próxima ação. Mostrar também o **perfil de
  modelo ativo** (`$CTL models`, primeira linha). Não precisa ler `specs/HISTORY.md`.
- **acquire (iniciar):** `$CTL lock acquire <feature> --branch <branch> --phase <etapa>`.
  Se recusar (worktree já presa a outra feature, branch de outra feature, `max_parallel`),
  **parar e avisar** com a mensagem do comando. Acrescentar a linha da feature em
  "Em execução" no `state.md` (se ele ainda tiver o bloco v1 "Em execução (LOCK)", trocar pela
  tabela do template); `$CTL log <feature> <etapa> iniciado`.
- **paralelo:** para começar outra feature sem largar a atual, criar uma worktree:
  `$CTL worktree <feature> --branch feat/<slug> [--base main]` — devolve o caminho. A nova
  feature é trabalhada **numa sessão aberta nesse caminho**. Cada worktree, uma feature.
- **update:** `$CTL lock update <feature> --phase <etapa> --task "Tn de N" --next "<próxima ação>"`;
  atualizar a linha no `state.md`; `$CTL log <feature> <etapa> <evento>`.
- **pause / block:** `--next` com o motivo, linha com `paused`/`blocked`, `$CTL log` (não libera).
- **release (concluir/liberar):** `$CTL lock release <feature>`; tirar a linha do `state.md` (e
  da `Fila`); `$CTL log <feature> — concluído` (ou `liberado`).
- **perfil de modelo:** "usa o perfil econômico" → `$CTL set model_profile economico`;
  "põe opus no delivery" → `$CTL set models.delivery opus`; "volta o delivery pro padrão" →
  `$CTL set models.delivery --unset`. Confirmar mostrando `$CTL models`. Perfis: `economico`,
  `equilibrado` (padrão, melhor custo-benefício), `maximo` — ver
  `${CLAUDE_PLUGIN_ROOT}/sdd/guidelines/model-selection.md`.
- **painel ao vivo:** "abre o painel" → rodar `$CTL dashboard` **em segundo plano** (é um servidor)
  e passar o endereço (`http://127.0.0.1:8765/`). Porta ocupada: `--port <outra>`. Para gravar
  GIF/vídeo de divulgação: `$CTL dashboard --demo`.
- **enxugar (migração v1):** se o `state.md` ainda tiver a tabela de histórico antiga,
  `$CTL compact-state` uma vez.

## Regras

- **Uma feature por worktree;** várias features em paralelo, cada uma na sua worktree.
- As travas são a verdade entre sessões — **rodar `$CTL status` antes de agir**.
- **Nunca** escrever histórico no `state.md`. Sem Python, acrescentar a linha à mão no fim de
  `specs/HISTORY.md` (`| quando | feature | etapa | evento |`) e usar `.sdd/lock` (formato v1).
- Trava com mais de 8h é tratada como expirada; **confirmar com o humano** antes de sobrescrever
  (`--force`).
- Criar `state.md` a partir de `${CLAUDE_PLUGIN_ROOT}/sdd/templates/state.md` se não existir.
  Em branches paralelas, cada feature mexe só na **sua** linha (conflito de merge vira "manter
  as duas linhas").
- `.sdd/config.json` guarda as opções do projeto; `$CTL init` cria com os padrões. Ver
  `${CLAUDE_PLUGIN_ROOT}/sdd/README.md`.

## Modelo da fase

Rodar `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py model state`. Se a saída disser `delegate`, o usuário escolheu outro modelo
para esta fase (perfil ou override em `.sdd/config.json`): fazer o trabalho da fase num subagente
(ferramenta Agent) com o modelo indicado, passando este arquivo e os caminhos dos artefatos, e
revisar o resultado antes de mostrar ao humano. Se disser `inline`, seguir normalmente.
