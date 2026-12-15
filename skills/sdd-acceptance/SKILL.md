---
name: sdd-acceptance
model: opus
description: >-
  Use to validate a finished SDD delivery against the branch diff before merge.
  Auto-use when the user says "valida", "validate", "aceita", "pronto pra merge",
  or when the last task of a feature is done. Checks scope, coverage, evidence,
  tests and constitution conformance, then writes acceptance.md with the verdict.
---

# sdd-acceptance

Valida a entrega de `specs/<NNN>-<slug>/` contra o **diff da branch** e emite `acceptance.md`.

## Antes de tudo: modelo da fase (obrigatório)

Rodar `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py model acceptance`. Se o modelo indicado for
**o mesmo desta sessão**, seguir normalmente. Se for **outro**, é **obrigatório** fazer o trabalho da fase num
subagente (ferramenta Agent) com `model` igual ao indicado, passando este arquivo e os caminhos
dos artefatos, e revisar o resultado antes de mostrar ao humano. Se a fase precisar perguntar
algo ao humano, o subagente devolve as perguntas e esta sessão pergunta. (O `model:` do
frontmatter só vale quando a pessoa digita `/sdd-kit:sdd-acceptance`; quando a skill dispara sozinha, a
sessão mantém o modelo dela, por isso a delegação.)

## Passos

1. Ler `constitution.md`, `requirements.md`, `design.md` e `tasks.md` do `<NNN>-<slug>`.
2. Obter o diff da branch de trabalho contra a base (ex.: `git diff <base>...HEAD --stat` e
   detalhado). Conferir que os arquivos tocados **batem com o design** e nada relevante ficou fora.
3. Para cada critério de aceite, confirmar cobertura por evidência real (teste verde, saída,
   comportamento) — incluindo os **caminhos de erro/borda**. Rodar/observar os testes da
   "Estratégia de testes" e da "Validação planejada" do design.
4. **Gate de qualidade medível:** rodar o comando de cobertura do projeto e confrontar com o piso
   da `constitution.md`. Confirmar: todo CA provado? todo caminho de erro coberto? NFR
   (perf/segurança/acessibilidade) com evidência objetiva? Escopo entregue = escopo dos requisitos?
   Nada fora do escopo no diff? A entrega respeitou a `constitution.md`?
5. **Gates do projeto:** `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py gates acceptance` lista os checklists extras do projeto
   (ex.: segurança). Conferir cada item contra o diff e registrar na seção "Gates do projeto".
   Item de gate **bloqueante** não cumprido = `reprovado` (ou ressalva, se o gate disser `blocking: false`).
6. Preencher `${CLAUDE_PLUGIN_ROOT}/sdd/templates/acceptance.md` e gravar `acceptance.md` com o **veredito**
   (`aprovado` / `aprovado-com-ressalvas` / `reprovado`).
7. **Spec viva (opcional):** se `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py config living_docs` devolver uma pasta (ex.:
   `"docs/features"`), e o veredito for aprovado, atualizar a página da capacidade afetada
   (`<pasta>/<capacidade>.md`, a partir de `${CLAUDE_PLUGIN_ROOT}/sdd/templates/feature-doc.md`)
   para descrever o comportamento **atual** do sistema, com link para esta spec em "Origem".
   Atualizar, não duplicar: uma página por capacidade, várias specs apontando para ela.

## Regras

- Não emitir `aprovado` sem evidência objetiva de todos os critérios (senão `reprovado` ou ressalva).
- Violação de princípio da `constitution.md` é motivo de `reprovado` ou ressalva, conforme gravidade.
- Se reprovado, listar exatamente o que falta para reabrir — vira novas tasks.
- O `acceptance.md` é o registro auditável final da entrega; deve se sustentar sozinho,
  sem depender do histórico da conversa.
- **Merge é decisão humana.** O aceite termina no veredito; não fazer merge por conta própria.
  Se o projeto ligou `merge_guard` em `.sdd/config.json`, o hook só libera o merge depois que o
  humano escrever a palavra (ex.: "mergeia") — pedir explicitamente e esperar.

## Estado (lock)

- Respeitar o protocolo do `sdd-state`: ler `state.md` antes de agir; se **esta worktree** já estiver presa a outra feature, parar e avisar (features em paralelo rodam cada uma na sua worktree). Ao iniciar/fechar esta etapa, atualizar a trava (`python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py lock update <feature> --phase <etapa> [--task ...]`) e a linha da feature no `state.md`, e registrar o evento em `specs/HISTORY.md` com `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py log <feature> <etapa> <evento>` (nunca no `state.md`).
