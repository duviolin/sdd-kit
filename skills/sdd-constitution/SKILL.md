---
name: sdd-constitution
model: opus
description: >-
  Use to define or update a project's non-negotiable engineering principles that
  govern every SDD phase. Auto-use when starting SDD on a project with no
  constitution.md, or when the user says "princípios", "constituição",
  "constitution", "padrões do projeto", "regras que valem pra tudo". Creates or
  updates a project-level constitution.md.
---

# sdd-constitution

Cria/atualiza `constitution.md` na raiz do projeto: os **princípios inegociáveis** que toda
feature herda. É o documento que gateia `sdd-requirements`, `sdd-design`, `sdd-delivery` e
`sdd-acceptance`.

## Antes de tudo: modelo da fase (obrigatório)

Rodar `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py model constitution`. Se o modelo indicado for
**o mesmo desta sessão**, seguir normalmente. Se for **outro**, é **obrigatório** fazer o trabalho da fase num
subagente (ferramenta Agent) com `model` igual ao indicado, passando este arquivo e os caminhos
dos artefatos, e revisar o resultado antes de mostrar ao humano. Se a fase precisar perguntar
algo ao humano, o subagente devolve as perguntas e esta sessão pergunta. (O `model:` do
frontmatter só vale quando a pessoa digita `/sdd-kit:sdd-constitution`; quando a skill dispara sozinha, a
sessão mantém o modelo dela, por isso a delegação.)

## Passos

1. Ler `constitution.md` se já existir (documento vivo — atualizar com bump de versão, não recriar).
2. Levantar os princípios reais: padrões de código/teste, política de erro e segurança, camadas
   permitidas/proibidas, processo (branch, revisão), restrições de negócio/plataforma. Basear-se
   em evidência do repo + decisão humana — não inventar regra que o time não segue. Incorporar as
   **guidelines/convenções já existentes no projeto** (CONTRIBUTING, guia de estilo, config de lint)
   — a constituição as torna oficiais e o SDD passa a exigi-las.
3. Preencher a partir de `${CLAUDE_PLUGIN_ROOT}/sdd/templates/constitution.md`. Cada princípio deve ser
   **verificável** (dá pra dizer objetivamente se foi violado).
4. Escrever/atualizar `constitution.md` na raiz e registrar a versão no histórico.
5. **Configuração do kit (só na primeira vez, se não existir `.sdd/config.json`):** rodar
   `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py init` e fazer **uma** pergunta curta com as escolhas e o padrão recomendado:
   - **Perfil de modelo:** `equilibrado` (recomendado — Opus decide, Sonnet executa, Haiku anota),
     `economico` (Sonnet nas decisões, Haiku no mecânico; mais barato, menos criterioso) ou
     `maximo` (Opus em quase tudo; mais caro). Gravar com `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py set model_profile <perfil>`.
   - **Autonomia do fluxo completo:** `task` (recomendado para começar), `phase` ou `acceptance`.
   - Princípios que viram trava: "merge só com palavra do humano" → `set merge_guard true`;
     "nada de código sem spec" → `set require_sdd true`.
   Sem resposta, ficar com os padrões e dizer que dá para mudar depois por linguagem natural
   ("usa o perfil econômico", "põe opus no delivery").

## Regras

- Um `constitution.md` por projeto. É prescritivo (o que **sempre/nunca** fazer), diferente do
  `architecture.md`, que é descritivo (o que o sistema **é**).
- Só muda por decisão humana explícita, com bump de versão.
- Mudança aqui pode invalidar specs/planos em aberto — sinalizar quando isso acontecer.
- Próximo passo natural: `sdd-discovery` (ou direto `sdd-requirements`).
