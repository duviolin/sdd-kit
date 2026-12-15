---
name: sdd-design
model: opus
description: >-
  Use after a requirements doc is approved to design the technical plan. Auto-use
  when the user approves requirements and says "plano", "plan", "design", "como
  vamos fazer", or asks to move an approved spec toward implementation. Converts
  approved requirements into design.md; refuses to run if not yet approved.
---

# sdd-design

Converte um `requirements.md` **aprovado** em `specs/<NNN>-<slug>/design.md`.

## Antes de tudo: modelo da fase (obrigatório)

Rodar `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py model design`. Se o modelo indicado for
**o mesmo desta sessão**, seguir normalmente. Se for **outro**, é **obrigatório** fazer o trabalho da fase num
subagente (ferramenta Agent) com `model` igual ao indicado, passando este arquivo e os caminhos
dos artefatos, e revisar o resultado antes de mostrar ao humano. Se a fase precisar perguntar
algo ao humano, o subagente devolve as perguntas e esta sessão pergunta. (O `model:` do
frontmatter só vale quando a pessoa digita `/sdd-kit:sdd-design`; quando a skill dispara sozinha, a
sessão mantém o modelo dela, por isso a delegação.)

## Pré-condição

- O `requirements.md` do mesmo `<NNN>-<slug>` deve estar `Status: approved`.
- Se estiver `awaiting_approval`/`draft` → **parar** e pedir a aprovação antes (não planejar).

## Passos

1. Ler `requirements.md`, a `constitution.md`, o `architecture.md` e as **convenções/guidelines do
   próprio projeto** (CONTRIBUTING, guia de estilo, config de lint/format, padrões do código existente).
2. Preencher a partir de `${CLAUDE_PLUGIN_ROOT}/sdd/templates/design.md`: estratégia técnica (1 recomendação,
   não catálogo), impacto por arquivo, dependências, riscos+mitigação, ordem de execução,
   validação planejada (como cada CA será provado), e a **branch** de trabalho (`feat|fix|chore/<slug>`).
3. Garantir que a estratégia **respeita a `constitution.md`** — citar quais princípios guiam a escolha.
4. Preencher a **Estratégia de testes** (nível + casos de borda/erro por CA) — ver `test-strategy`.
5. Citar as guidelines relevantes de `${CLAUDE_PLUGIN_ROOT}/sdd/guidelines/` e **onde** importam
   (`tdd`, `test-strategy`, `solid`, `defensive-programming`, `rich-domain`, `dry`, `kiss`, `yagni`,
   `clean-code`, `error-handling`, `secure-by-default`, `code-review`). As guidelines do sdd-kit são
   uma **base**; as **guidelines/convenções do próprio projeto têm precedência** — onde conflitarem, o projeto vence.
6. **Extensões do projeto:** `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py gates design` lista checklists que o projeto exige
   já no design (ex.: performance, LGPD) — tratar cada um no design. Guidelines do próprio
   projeto em `.sdd/guidelines/*.md` **substituem** a do kit com o mesmo nome e somam às demais.
7. Gravar `design.md` com `Status: ready`.

## Regras

- A "Validação planejada" é a base do `sdd-acceptance` — cada critério de aceite mapeado a uma prova.
- Não incluir trabalho fora do escopo dos requisitos. Se surgir necessidade nova, volta pra `sdd-requirements`.
- Próximo passo natural: `sdd-backlog`.

## Estado (lock)

- Se a feature ainda não tem trava: criar a branch de trabalho e travar **com a branch explícita**
  (`python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py lock acquire <feature> --branch <branch> --phase sdd-design`).
  Travar estando na `main` sem `--branch` é recusado.

- Respeitar o protocolo do `sdd-state`: ler `state.md` antes de agir; se **esta worktree** já estiver presa a outra feature, parar e avisar (features em paralelo rodam cada uma na sua worktree). Ao iniciar/fechar esta etapa, atualizar a trava (`python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py lock update <feature> --phase <etapa> [--task ...]`) e a linha da feature no `state.md`, e registrar o evento em `specs/HISTORY.md` com `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py log <feature> <etapa> <evento>` (nunca no `state.md`).
