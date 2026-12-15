---
name: sdd-backlog
model: sonnet
description: >-
  Use to break an approved design into executable, verifiable tasks. Auto-use
  when the user says "tasks", "tarefas", "backlog", "quebra o plano" for a
  feature that already has a design.md. Produces tasks.md with per-task origin,
  expected evidence, status, blockers and parallel markers.
---

# sdd-backlog

Quebra o `design.md` de `specs/<NNN>-<slug>/` em `tasks.md`.

## Antes de tudo: modelo da fase (obrigatório)

Rodar `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py model backlog`. Se o modelo indicado for
**o mesmo desta sessão**, seguir normalmente. Se for **outro**, é **obrigatório** fazer o trabalho da fase num
subagente (ferramenta Agent) com `model` igual ao indicado, passando este arquivo e os caminhos
dos artefatos, e revisar o resultado antes de mostrar ao humano. Se a fase precisar perguntar
algo ao humano, o subagente devolve as perguntas e esta sessão pergunta. (O `model:` do
frontmatter só vale quando a pessoa digita `/sdd-kit:sdd-backlog`; quando a skill dispara sozinha, a
sessão mantém o modelo dela, por isso a delegação.)

## Pré-condição

- Existir `design.md` (`Status: ready`) para o mesmo `<NNN>-<slug>`.

## Passos

1. Ler `design.md` (e `requirements.md` para rastreio de critérios).
2. Para cada passo da ordem de execução, criar uma task a partir de `${CLAUDE_PLUGIN_ROOT}/sdd/templates/tasks.md`:
   - **Origem** (passo do design / requisito, R1/CA1),
   - **Fazer** (ação concreta),
   - **Evidência esperada** (o teste/saída/diff que fecha a task),
   - **Bloqueios** e dependências entre tasks,
   - **Status:** `todo`.
3. Marcar `[P]` nas tasks que podem rodar em paralelo (sem dependência entre si).
4. Cada task deve ser pequena o bastante para caber num turno de implementação e ter
   evidência objetiva de conclusão. Preencher a tabela-resumo (task ↔ critérios cobertos).
5. Gravar `tasks.md`.

## Regras

- Toda task rastreia de volta a um requisito/critério — nada órfão.
- Ordem respeita dependências.
- Próximo passo: **chamar a skill `sdd-analyze`** (ferramenta Skill) — é ela que roda o gate de
  consistência no modelo certo. Não fazer a análise de cabeça dentro do backlog.

## Estado (lock)

- Respeitar o protocolo do `sdd-state`: ler `state.md` antes de agir; se **esta worktree** já estiver presa a outra feature, parar e avisar (features em paralelo rodam cada uma na sua worktree). Ao iniciar/fechar esta etapa, atualizar a trava (`python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py lock update <feature> --phase <etapa> [--task ...]`) e a linha da feature no `state.md`, e registrar o evento em `specs/HISTORY.md` com `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py log <feature> <etapa> <evento>` (nunca no `state.md`).
