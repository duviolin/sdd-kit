---
name: sdd-state
model: haiku
description: >-
  Manages the project's single execution state and lock. Auto-use when starting,
  pausing, resuming or finishing SDD work, when the user says "onde paramos",
  "retomar", "status", "trava", "lock", "o que está rodando", or when any SDD
  skill needs to know what is in progress. Reads/updates state.md and .sdd/lock,
  logs history to specs/HISTORY.md and enforces one active feature at a time.
---

# sdd-state

Mantém a **fonte única de execução** do projeto: `state.md` (na raiz, **curto**: trava, em
execução e fila), `.sdd/lock` (trava reforçada pelo hook `sdd-lock`) e `specs/HISTORY.md` (o
passado, append-only). É o que responde "onde paramos" e impede duas janelas de contexto de se
sobrescreverem.

Utilitário: `CTL="python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py"` (rodar na raiz do projeto).

## Ações

- **status / onde paramos:** ler `state.md`; dizer feature, etapa, branch, status e a próxima ação.
  Não precisa ler `specs/HISTORY.md` para isso.
- **acquire (iniciar):** só se `Status: free` (ou lock ausente/expirado). Escrever `.sdd/lock` (JSON:
  `feature`, `branch`, `owner`, `ts` epoch) e o bloco LOCK do `state.md` como `in_progress`;
  `$CTL log <feature> <etapa> iniciado`. Se já houver **outra** feature `in_progress`, **parar e
  avisar** — não começar.
- **update:** avançar etapa/task e `Próxima ação` no bloco LOCK; `$CTL log <feature> <etapa> <evento>`.
- **pause / block:** mudar `Status`, registrar o motivo com `$CTL log` (não libera o lock).
- **release (concluir/liberar):** `Status: free`, limpar o bloco LOCK, remover `.sdd/lock`,
  tirar a feature da `Fila` se estiver lá, `$CTL log <feature> — concluído` (ou `liberado`).
- **enxugar (migração):** se o `state.md` ainda tiver a tabela de histórico antiga, rodar
  `$CTL compact-state` uma vez — ela move as linhas para `specs/HISTORY.md` sem perder nada.

## Regras

- **Uma feature ativa por vez.** Nada começa enquanto outra estiver `in_progress`.
- `state.md` e `.sdd/lock` são a verdade entre janelas — **releia sempre antes de agir**.
- **Nunca** escrever histórico no `state.md`: todo evento vai para `specs/HISTORY.md` via `$CTL log`.
  Sem Python, acrescentar a linha à mão no fim de `specs/HISTORY.md` (`| quando | feature | etapa | evento |`).
- Lock com `ts` > 8h pode estar expirado; **confirmar com o humano** antes de sobrescrever.
- Criar `state.md` a partir de `${CLAUDE_PLUGIN_ROOT}/sdd/templates/state.md` se não existir.
- A trava é reforçada pelo hook `sdd-lock` (nega Edit/Write e Bash que grava fora da branch
  dona). Edições a `state.md` e `.sdd/` seguem liberadas para permitir gestão/override.
- Config opcional do projeto em `.sdd/config.json` (`$CTL init` cria com os padrões). Ver
  `${CLAUDE_PLUGIN_ROOT}/sdd/README.md`.
