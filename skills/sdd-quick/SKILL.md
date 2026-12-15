---
name: sdd-quick
model: sonnet
description: >-
  Light SDD path for bugs and small adjustments. Auto-use when the user reports a
  bug or asks a small, contained change — "bug", "corrige", "conserta", "fix",
  "tá quebrado", "ajuste", "ajusta", "pequena mudança", "typo" — that touches at
  most 2 files and no public contract. One problem paragraph, red test, fix, green
  proof and a record in quick.md; no design or backlog. Escalates to the full flow
  (sdd-requirements) when the change turns out bigger.
---

# sdd-quick

Caminho curto do SDD para **bug e ajuste pequeno**. Mantém o que dá valor (prova objetiva e
registro auditável) e tira o que não compensa nesses casos (design, backlog, aprovação por task).
Grava `specs/<id>/quick.md`.

Utilitário: `CTL="python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py"` (na raiz do projeto).

## Antes de tudo: modelo da fase (obrigatório)

Rodar `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py model quick`. Se o modelo indicado for
**o mesmo desta sessão**, seguir normalmente. Se for **outro**, é **obrigatório** fazer o trabalho da fase num
subagente (ferramenta Agent) com `model` igual ao indicado, passando este arquivo, o problema e o
caminho do `quick.md`, e revisar o resultado antes de mostrar ao humano. Se a fase precisar perguntar
algo ao humano, o subagente devolve as perguntas e esta sessão pergunta. (O `model:` do
frontmatter só vale quando a pessoa digita `/sdd-kit:sdd-quick`; quando a skill dispara sozinha, a
sessão mantém o modelo dela, por isso a delegação.)

## Triagem (decide o modo sozinho)

Usar o **modo leve** quando **todas** valem:

- é bug, regressão, ajuste de texto/estilo/config ou mudança pequena e contida;
- toca **no máximo 2 arquivos de código** (testes não contam);
- **não muda contrato público** (API, schema, formato de arquivo, CLI) nem regra de negócio nova;
- dá para provar com **um teste** (ou um comando) que falha antes e passa depois.

Se qualquer uma falhar — ou deixar de valer no meio do caminho — **escalar**: dizer em uma
frase por quê e seguir pelo `sdd-requirements` (o `quick.md` vira a origem do `requirements.md`).
Na dúvida entre os dois, escolher o completo.

## Passos

1. Ler `state.md` e `constitution.md` (se houver). Rodar `$CTL gates quick` e ler os gates que
   aparecerem.
2. Id: `$CTL next-id "<título curto>"`. Branch: `fix/<slug>` (ou `chore/<slug>`).
   Trava: `$CTL lock acquire <id> --branch fix/<slug> --phase sdd-quick`.
3. Preencher `${CLAUDE_PLUGIN_ROOT}/sdd/templates/quick.md`: **problema em um parágrafo**
   (o que acontece, o que devia acontecer, como reproduzir) e o critério de pronto.
4. **Vermelho:** escrever o teste que reproduz o problema (seguir `tdd` e `test-strategy`) e
   colar o comando + saída falhando.
5. **Correção mínima** respeitando as convenções do projeto e a `constitution.md`.
6. **Verde:** rodar o teste novo **e** a suíte afetada; colar comando + saída.
7. **Gates:** marcar cada item dos gates da fase `quick` com a evidência. Gate bloqueante
   não cumprido = não está pronto.
8. **Registro:** completar o `quick.md` (arquivos tocados, prova, gates, veredito) e
   `$CTL log <id> sdd-quick concluído`. Se o projeto usa spec viva (`$CTL config living_docs`),
   atualizar a página da capacidade afetada se o comportamento mudou.

## Autonomia

Ler `$CTL autonomy quick` (padrão `acceptance`):

- **acceptance** (padrão) — fazer os passos 1–8 sem parar e **parar só no fim**, mostrando o
  vermelho, o verde e o diff para o humano aceitar.
- **phase** — parar depois do vermelho (passo 4) para o humano confirmar que o teste
  reproduz o problema certo; depois seguir até o fim.
- **task** — parar depois de cada passo com evidência (4, 6 e 8).

Em qualquer modo: **sem prova verde não há "pronto"**, e merge continua sendo decisão humana.

## Regras

- Sem design e sem backlog: se precisar deles, não é quick — escalar.
- Não aproveitar o quick para refatorar ou "já que estou aqui". Achado extra vira item na
  `Fila` do `state.md`.
- Ao terminar: `$CTL lock release <id>` depois do ok do humano.
