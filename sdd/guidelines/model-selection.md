# Model Selection — qual modelo do Claude usar em cada fase

Cada fase do SDD tem uma demanda diferente: umas exigem **julgamento e raciocínio**
(decidir escopo, arquitetura, aprovar entrega), outras são **estruturadas e mecânicas**
(quebrar tarefas, anotar estado). Escolher o modelo por fase economiza custo sem perder
qualidade onde ela importa.

Regra de bolso:

- **Opus** *pensa* — decisões de alto impacto e difíceis de reverter.
- **Sonnet** *executa* — trabalho estruturado com bom custo-benefício.
- **Haiku** *anota* — tarefas triviais, rápidas e baratas.

## Benefícios

- **Gasta onde importa**: o modelo mais forte fica nas fases de decisão (onde um erro se propaga em
  cascata); as mecânicas rodam num modelo mais barato. Qualidade onde decide, economia onde executa.
- **Zero fricção**: a escolha é automática por fase — ninguém precisa lembrar de ajustar o `/model`.
- **Seguro por padrão**: sem acesso ao modelo, a fase roda no modelo da sessão (não quebra).
- **Ajustável**: continua sendo um ponto de partida — `/model` sobrepõe pontualmente, `inherit`/remover
  desliga.

## Sugestão por fase

| Fase | Modelo | Por quê |
|------|--------|---------|
| `sdd-constitution` | **Opus** | Define princípios que valem pra tudo; um erro aqui se propaga em cascata. Roda raramente. |
| `sdd-discovery` | **Opus** (repo grande/desconhecido) · **Sonnet** (repo pequeno/familiar) | Ler muito código e sintetizar a arquitetura pede contexto amplo e raciocínio. |
| `sdd-requirements` | **Opus** | Traduzir história → spec, resolver ambiguidade e fechar escopo é a fase de maior julgamento. |
| `sdd-design` | **Opus** | Decisões técnicas e trade-offs de arquitetura — o núcleo pensante do fluxo. |
| `sdd-backlog` | **Sonnet** | Quebrar um design aprovado em tarefas é estruturado; Sonnet resolve com custo menor. |
| `sdd-analyze` | **Sonnet** | Gate barato de consistência entre artefatos; não escreve código. |
| `sdd-delivery` | **Sonnet** (padrão) · **Opus** (task espinhosa) | Implementar task a task; suba pra Opus só nas tarefas difíceis. |
| `sdd-acceptance` | **Opus** | Validação adversarial contra o diff antes do merge — vale o modelo mais criterioso. |
| `sdd-state` | **Haiku** | Bookkeeping de `state.md` e do lock; tarefa trivial e frequente. |

## Como a troca acontece de verdade

O `model:` no frontmatter de uma skill **só vale quando a pessoa digita o comando**
(`/sdd-kit:sdd-design`). Quando o Claude dispara a skill sozinho, por linguagem natural, a sessão
**mantém o modelo dela** — é o que diz a [documentação de skills do Claude Code](https://code.claude.com/docs/en/skills).
As versões até a 2.0 do kit contavam com essa troca e, num teste real, uma correção pelo
`sdd-quick` rodou inteira no Opus de uma sessão em Opus, em vez do Sonnet planejado.

Por isso, desde a 2.1, cada skill faz assim:

1. Pergunta ao `sddctl.py model <fase>` em que modelo a fase deve rodar (perfil + override).
2. Se for o modelo da própria sessão, faz o trabalho ali mesmo.
3. Se for outro, **delega a um subagente** (ferramenta Agent com `model`), que respeita o
   modelo pedido, e revisa o resultado. Se a fase precisa perguntar algo ao humano (requisitos,
   design), o subagente devolve as perguntas e a sessão pergunta.

O `sdd-state` é exceção: são comandos curtos, roda sempre no modelo da sessão.

**A garantia (2.1, `model_enforce: "block"`, padrão).** Pedir para delegar não bastou: no teste real
o backlog delegou ao Haiku e o analyze rodou inline em Sonnet. Agora o hook `sdd-model.py` garante:
com uma feature ativa na branch, se o modelo da sessão principal é diferente do modelo da fase,
o agente principal não consegue editar nem ler código, nem rodar Bash fora do kit e do git, e só
pode abrir subagente com o modelo da fase. Dentro do subagente tudo passa. O hook sabe o modelo da
sessão pelo `SessionStart`/`PostModelSwitch` (ou pelo transcript) e sabe que a chamada veio de um
subagente pelo `agent_id` que o Claude Code manda aos hooks. A fase da trava é atualizada
sozinha quando uma skill de fase é chamada. `model_enforce: "warn"` só avisa; `"off"` desliga.
Limite: sem feature ativa (antes do `lock acquire` dos requisitos/quick) não há o que garantir.

Consequências práticas:

- **A sessão em Opus** decide nas fases de decisão e manda a execução para subagentes em
  Sonnet/Haiku. A conversa de orquestração (curta) continua em Opus.
- **A sessão em Sonnet** (`claude --model sonnet`) executa direto e só sobe para Opus, via
  subagente, nas fases de decisão. Costuma ser o jeito mais econômico de usar o perfil equilibrado.
- **Sem acesso a um modelo**, o subagente falha ao abrir; a skill então faz a fase no modelo da
  sessão e avisa. Nada quebra.
- **Confira no painel ou no `sdd-report`**: os dois mostram o modelo que **rodou** em cada fase, e o
  painel avisa quando ele não bate com o planejado.

## Perfis e ajuste por fase (v2.0)

O padrão do kit é o perfil **equilibrado** — a tabela acima, o melhor custo-benefício que a gente
recomenda. Quem quiser gastar menos ou mais escolhe outro perfil, e pode ainda trocar fases
específicas por cima do perfil. Tudo fica em `.sdd/config.json` do projeto:

```json
{ "model_profile": "economico", "models": { "design": "opus" } }
```

| Fase | economico | **equilibrado** (padrão) | maximo |
|------|-----------|--------------------------|--------|
| constitution, discovery, requirements, design, acceptance | Sonnet | **Opus** | Opus |
| backlog, analyze | Haiku | **Sonnet** | Opus |
| delivery, quick | Sonnet | **Sonnet** | Opus |
| report | Haiku | **Sonnet** | Sonnet |
| state | Haiku | **Haiku** | Haiku |
| **Custo relativo (estimativa)** | **~55%** | **100%** | **~145%** |

Como chegamos no custo relativo: preço por token da tabela `sdd/report/pricing.json` (Opus ≈ 2,5×
o Sonnet 5 e 5× o Haiku) e uma feature típica com ~45% dos tokens nas fases de decisão, ~50% na
execução e ~5% no estado. É **estimativa**: o seu número real sai do `sdd-report`, que agora
mostra também o perfil ativo.

**Onde ajustar:**

- **Na primeira configuração:** o `sdd-constitution` pergunta o perfil (sugere o equilibrado).
- **Por linguagem natural, a qualquer momento:** "usa o perfil econômico", "põe opus no delivery",
  "volta o delivery pro padrão" — o `sdd-state` grava no `.sdd/config.json`.
- **À mão:** `sddctl.py set model_profile economico`, `sddctl.py set models.delivery opus`,
  `sddctl.py set models.delivery --unset`, e `sddctl.py models` para ver o que vale em cada fase.

**Como o kit aplica:** ver "Como a troca acontece de verdade" acima — a fase roda num subagente
com o modelo escolhido sempre que ele for diferente do modelo da sessão.

**Plano ou API?** Quem usa o Claude pelo plano (Pro, Max, Team) não paga por token: o que pesa é o
consumo do limite. Por isso o painel e o `sdd-report` mostram **tokens e a fatia de cada modelo** e
tratam o valor em US$ como "equivalente a preço de API". Quem paga por token põe
`"billing": "api"` no `.sdd/config.json` e vê o valor como custo.

## Overrides pontuais

Overrides manuais quando quiser fugir do default só uma vez:

- `/model` (ou o seletor do app) antes de disparar a skill sobrepõe pontualmente.
- `sdd-discovery`: em repo grande/desconhecido vale Opus; em repo pequeno/familiar, Sonnet basta.
- `sdd-delivery`: se o Sonnet está patinando numa task difícil, suba pra Opus só naquela task.

Para **fixar** uma fase num modelo, use o override em `.sdd/config.json` (acima) em vez de editar
o plugin: os arquivos do plugin são substituídos a cada atualização.

## E se você não tiver o modelo?

Não existe cadeia de fallback nativa ("tenta Opus, senão Sonnet, senão..."): o campo `model:` aceita
**um valor só**. Quando esse modelo não está disponível (allowlist da org, ou auto/plan mode que não o
suporta), o Claude Code **mantém o modelo atual da sessão** — não troca e não quebra.

Ou seja, **o fallback é sempre o modelo padrão da sessão** — e é aí que mora a escolha inteligente:

- **Rode a sessão no melhor modelo que você tem.** Com Opus, as fases de decisão sobem pra Opus e as
  demais descem pra Sonnet/Haiku. Sem Opus (sessão em Sonnet), as fases que pedem Opus caem no Sonnet —
  uma degradação sensata — e as de execução/registro seguem em Sonnet/Haiku.
- O `model:` por fase só **melhora** quando o modelo pedido existe; quando não, cai no seu default.
  Escolher bem o default da sessão é o que torna o fallback bom.
- Não tem Opus e quer mais qualidade nas fases de decisão sem trocar de modelo? Suba o `effort` da
  sessão nessas fases (constitution, requirements, design, acceptance) em vez de trocar o modelo.

## Anti-padrões

- Usar Opus pra `sdd-state` (anotar onde parou) — custo alto pra ganho nenhum.
- Usar Haiku pra `sdd-design` ou `sdd-requirements` — economia que sai cara em retrabalho.
- Trocar de modelo no meio de uma task e perder o contexto do que já foi decidido.

## Aplicação no SDD

- Trate esta guideline como referência: consulte-a ao iniciar cada fase, não como regra travada.
- A qualidade das fases de decisão (Opus) sustenta o custo baixo das fases de execução —
  um bom `requirements`/`design` deixa `backlog` e `delivery` mais mecânicos e baratos.
