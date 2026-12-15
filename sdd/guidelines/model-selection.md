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
- **Zero fricção**: a troca é automática por fase — ninguém precisa lembrar de ajustar o `/model`.
- **Seguro por padrão**: sem acesso ao modelo, mantém o atual (não quebra); o override dura o turno e
  reverte (não sequestra a sessão).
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

## Troca automática (já embutida)

Cada `SKILL.md` declara o modelo da fase no frontmatter (`model:`). Quando a skill dispara, o
Claude Code **troca sozinho** pro modelo indicado **pelo resto daquele turno** e volta pro modelo
da sessão no próximo prompt. Você não precisa mexer no `/model` — o kit pilota.

Como isso se comporta:

- **Degrada com segurança**: se o seu plano/organização não libera o modelo (ex.: sem Opus), a
  sessão **mantém o modelo atual** em vez de falhar. Nada quebra.
- **Não gruda**: o override dura o turno e reverte. Em `sdd-delivery` (uma task por turno) reaplica
  a cada disparo — que é o comportamento desejado.
- **Não pergunta**: a troca é silenciosa a cada turno em que a skill roda. Você "consente" ao manter
  o campo `model:`; não existe um "perguntar antes" nativo.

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

**Como o kit aplica:** o `model:` do frontmatter continua sendo o do perfil equilibrado. Quando o
modelo configurado para a fase é outro, a skill roda o trabalho da fase num **subagente** com o
modelo escolhido (`sddctl.py model <fase>` responde `delegate`) e revisa o resultado. A conversa
curta de orquestração ainda acontece no modelo do frontmatter; o grosso do trabalho, no escolhido.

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
