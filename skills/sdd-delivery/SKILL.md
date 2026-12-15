---
name: sdd-delivery
model: sonnet
description: >-
  Use to implement an SDD feature task-by-task from the real project artifacts.
  Auto-use when the user says "implementa", "segue", "continua", "aprovado", or
  when there is a tasks.md with open tasks. Executes exactly one task per turn
  and only marks it done with objective evidence.
---

# sdd-delivery

Executa as tasks de `specs/<NNN>-<slug>/tasks.md` a partir dos artefatos reais do projeto.

## Antes de tudo: modelo da fase (obrigatório)

Rodar `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py model delivery`. Se o modelo indicado for
**o mesmo desta sessão**, seguir normalmente. Se for **outro**, é **obrigatório** fazer o trabalho da fase num
subagente (ferramenta Agent) com `model` igual ao indicado, passando este arquivo e os caminhos
dos artefatos, e revisar o resultado antes de mostrar ao humano. Se a fase precisar perguntar
algo ao humano, o subagente devolve as perguntas e esta sessão pergunta. (O `model:` do
frontmatter só vale quando a pessoa digita `/sdd-kit:sdd-delivery`; quando a skill dispara sozinha, a
sessão mantém o modelo dela, por isso a delegação.)

## Pré-condição

- Existir `tasks.md` com tasks. Ler `constitution.md`, `requirements.md`, `design.md` e `tasks.md`.
- `sdd-analyze` já passou (consistência ok). Se não passou, rodar antes.
- Estar na branch de trabalho definida no design (`feat|fix|chore/<slug>`); criar/confirmar antes de codar.

## Autonomia

Ler `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py autonomy` (padrão `task`), definido em `.sdd/config.json`:

- **task** (padrão) — uma task por turno; parar a cada task e esperar o "segue".
- **phase** — fazer **todas** as tasks em sequência, cada uma fechada com evidência, e parar
  só no fim do delivery, antes do `sdd-acceptance`, mostrando a tabela-resumo. **Não** perguntar
  "posso seguir?" entre as tasks: a resposta já foi dada na configuração.
- **acceptance** — como `phase`, e já emendar o `sdd-acceptance`; parar no veredito.

Em qualquer modo: task sem evidência **interrompe** a sequência (fica `blocked` e para), e
necessidade nova fora do escopo também para. A aprovação dos requisitos nunca é pulada.

## Ciclo (uma task por vez)

1. Escolher a próxima task `todo` sem bloqueios (respeitar ordem/dependências). Marcar `in_progress`.
2. Aplicar as guidelines do design — em especial **TDD** (`${CLAUDE_PLUGIN_ROOT}/sdd/guidelines/tdd.md`) e
   `test-strategy`: **red-first** — escreva o teste que falha (caso feliz **e** os "casos de borda/erro"
   da task) e mostre o vermelho; depois o código mínimo pro verde; depois refactor. Seguir `solid`,
   `defensive-programming`, `dry`, `kiss`, `yagni`, `clean-code`, `error-handling`, `rich-domain`,
   `secure-by-default` conforme o design indicou, sempre dentro dos princípios da `constitution.md`.
   Respeite as **convenções do próprio projeto** (estilo, lint/format, padrões do código ao redor);
   elas têm **precedência** sobre as guidelines genéricas do kit.
3. Rodar a verificação (testes/comando da "evidência esperada"), incluindo os casos de borda/erro.
4. Só marcar `done` com **evidência objetiva** — colar o comando + resultado em "Evidência obtida"
   (o vermelho inicial e o verde final). Sem evidência, a task fica `in_progress` ou `blocked`
   (com o motivo), nunca `done`.
5. Atualizar a tabela-resumo de `tasks.md`.
6. **Gates do projeto:** se `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py gates delivery` listar algum gate, cumprir os itens
   que se aplicam a esta task e citar a evidência.
7. **Parar ou seguir conforme a autonomia.** Em `task`: encerrar o turno mostrando a task
   fechada e a evidência; só seguir pra próxima quando o humano der o ok ("segue", "continua",
   "aprovado"). Em `phase`/`acceptance`: atualizar a trava (`lock update --task`) e seguir.

## Regras

- Nunca pular para a próxima task antes de fechar a atual com evidência.
- Tasks marcadas `[P]` podem ir para subagentes em paralelo (ferramenta Agent), cada um com a
  sua task e o mesmo protocolo de evidência; o delivery confere cada evidência antes de marcar
  `done`.
- Não sair do escopo da task/requisitos. Necessidade nova → volta pra `sdd-requirements`/`sdd-design`, não improvisa.
- Trabalho de feature vai numa branch, não direto na `main`.
- Ao fechar a **última** task, encaminhar para `sdd-acceptance`.

## Estado (lock)

- Respeitar o protocolo do `sdd-state`: ler `state.md` antes de agir; se **esta worktree** já estiver presa a outra feature, parar e avisar (features em paralelo rodam cada uma na sua worktree). Ao iniciar/fechar esta etapa, atualizar a trava (`python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py lock update <feature> --phase <etapa> [--task ...]`) e a linha da feature no `state.md`, e registrar o evento em `specs/HISTORY.md` com `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py log <feature> <etapa> <evento>` (nunca no `state.md`).
