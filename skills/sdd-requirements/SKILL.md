---
name: sdd-requirements
model: opus
description: >-
  Auto-use when the user wants a new feature, product/behavior change, API or
  contract change, or says anything like "quero", "preciso", "vamos fazer",
  "feature", "spec", "nova tela", "novo endpoint" — even without naming this
  skill. Turns a story/description/ticket/code into a versioned requirements
  doc, then STOPS for human approval before any design or code.
---

# sdd-requirements

Transforma demanda (história, descrição, ticket, bug, código) em `specs/<NNN>-<slug>/requirements.md`.

## Antes de tudo: modelo da fase (obrigatório)

Rodar `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py model requirements`. Se o modelo indicado for
**o mesmo desta sessão**, seguir normalmente. Se for **outro**, é **obrigatório** fazer o trabalho da fase num
subagente (ferramenta Agent) com `model` igual ao indicado, passando este arquivo e os caminhos
dos artefatos, e revisar o resultado antes de mostrar ao humano. Se a fase precisar perguntar
algo ao humano, o subagente devolve as perguntas e esta sessão pergunta. (O `model:` do
frontmatter só vale quando a pessoa digita `/sdd-kit:sdd-requirements`; quando a skill dispara sozinha, a
sessão mantém o modelo dela, por isso a delegação.)

## Triagem (antes de tudo)

Se o pedido for **bug ou ajuste pequeno** — até 2 arquivos de código, sem mudar contrato
público nem criar regra de negócio, provável com um teste — usar o **`sdd-quick`** em vez
deste fluxo e dizer isso em uma frase. Na dúvida, seguir aqui (fluxo completo).

## Passos

1. Ler `constitution.md` (princípios que a feature herda) e `architecture.md` se existirem. Se o
   repo for novo/desconhecido e isso ajudar, sugerir `sdd-constitution` e/ou `sdd-discovery` antes.
2. Definir o id com `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py next-id "<título>" --fetch`.
   Ele devolve `<NNN>-<slug>` olhando `specs/` na árvore **e em todas as branches locais e
   remotas** (sem colisão entre branches paralelas), ou `<AAAAMMDD>-<slug>` se o projeto usar
   `"numbering": "date"` em `.sdd/config.json`. Criar a pasta `specs/<id>/`. Sem Python: varrer
   `specs/` à mão (maior número + 1, 3 dígitos). Para **reservar** o número, commitar e publicar
   a branch com o `requirements.md` assim que ele existir.
3. Preencher a partir de `${CLAUDE_PLUGIN_ROOT}/sdd/templates/requirements.md`: problema, escopo (dentro/fora),
   requisitos em **notação EARS**, critérios de aceite (Dado/Quando/Então), premissas, dúvidas,
   rastreabilidade.
4. **Clarify:** varrer o documento por ambiguidade e fazer as perguntas de decisão humana que
   faltarem — não preencher dúvida crítica com achismo. Repetir até não restar ambiguidade bloqueante.
5. Rodar o **checklist de qualidade** do rodapé do template (EARS sem ambiguidade, todo CA
   verificável, escopo-fora preenchido, nada contra a `constitution.md`, zero detalhe de implementação).
6. Gravar `requirements.md` com `Status: awaiting_approval`.

## Gate (obrigatório)

- Resumir em 5–10 linhas + critérios e **pedir aprovação humana explícita**.
- **NÃO** gerar design, NÃO criar branch, NÃO codar neste turno.
- Só após um "aprovado"/"segue"/"implementa" do humano, mudar `Status: approved` e seguir para `sdd-design`.

## Regras

- Critério de aceite tem que ser verificável (vira teste/evidência lá no `sdd-acceptance`).
- Escopo "fora" explícito evita creep.
- Se a demanda já tem número/slug (retomada), atualizar o documento existente em vez de duplicar.

## Estado (lock)

- Respeitar o protocolo do `sdd-state`: ler `state.md` antes de agir; se **esta worktree** já estiver presa a outra feature, parar e avisar (features em paralelo rodam cada uma na sua worktree). Ao iniciar/fechar esta etapa, atualizar a trava (`python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py lock update <feature> --phase <etapa> [--task ...]`) e a linha da feature no `state.md`, e registrar o evento em `specs/HISTORY.md` com `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py log <feature> <etapa> <evento>` (nunca no `state.md`).
