---
name: sdd-discovery
model: opus
description: >-
  Use to map or refresh a project's real technical architecture before speccing
  work. Auto-use when onboarding into an unfamiliar repo, when the user asks
  about "arquitetura", componentes, dependências, decisões técnicas, or when a
  spec/plan needs a current architectural baseline. Creates/updates a
  project-level architecture.md.
---

# sdd-discovery

Cria/atualiza `architecture.md` na raiz do projeto: visão técnica **real e atual** (não aspiracional).

## Antes de tudo: modelo da fase (obrigatório)

Rodar `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py model discovery`. Se o modelo indicado for
**o mesmo desta sessão**, seguir normalmente. Se for **outro**, é **obrigatório** fazer o trabalho da fase num
subagente (ferramenta Agent) com `model` igual ao indicado, passando este arquivo e os caminhos
dos artefatos, e revisar o resultado antes de mostrar ao humano. Se a fase precisar perguntar
algo ao humano, o subagente devolve as perguntas e esta sessão pergunta. (O `model:` do
frontmatter só vale quando a pessoa digita `/sdd-kit:sdd-discovery`; quando a skill dispara sozinha, a
sessão mantém o modelo dela, por isso a delegação.)

## Passos

1. Ler `architecture.md` se já existir (é documento vivo — atualizar, não recriar do zero).
2. Explorar o projeto real: estrutura de pastas, manifestos de deps, entrypoints, integrações,
   camadas. Basear-se em evidência do código, não em suposição.
3. Preencher a partir do template `${CLAUDE_PLUGIN_ROOT}/sdd/templates/architecture.md`:
   componentes, integrações externas, dependências, fluxos-chave, decisões, restrições/convenções.
4. Escrever/atualizar `architecture.md` na raiz (ou em `docs/` se o projeto já concentra docs lá).

## Regras

- Um `architecture.md` por projeto (não por feature). Feature vive em `specs/<NNN>-<slug>/`.
- É **descritivo** (o que o sistema é). O que é **prescritivo** (regra inegociável) vive na
  `constitution.md` — não misturar os dois.
- Registrar **decisões** e **restrições** — são o que specs/planos futuros precisam respeitar.
- Capturar as **convenções e guidelines do próprio projeto** (guia de estilo, lint/format,
  CONTRIBUTING, padrões do código) em "Restrições e convenções" — o SDD deve segui-las.
- Não inventar arquitetura desejada; descrever a que existe, marcando gaps como tal.
- Próximo passo natural: `sdd-requirements`.
