# REQUIREMENTS — Criar e listar tarefas

- **ID:** 001-criar-e-listar-tarefas
- **Status:** approved
- **Origem:** conversa — "quero uma API onde eu crie tarefas e veja a lista"
- **Autor:** exemplo do sdd-kit
- **Data:** 2026-12-15
- **Aprovado em:** 2026-12-15 ("aprovado", humano)

## Problema / motivação

Quem usa precisa anotar tarefas e consultá-las depois. Hoje não existe nada: é a primeira
feature do projeto.

## Escopo

**Dentro:**
- Criar uma tarefa com título.
- Listar as tarefas na ordem em que foram criadas.

**Fora (explicitamente):**
- Concluir, editar ou apagar tarefa (vira spec própria).
- Persistência em disco ou banco.
- Autenticação.

## Requisitos (notação EARS)

- **R1** — WHEN o cliente envia `POST /tasks` com um título válido, THE SYSTEM SHALL criar a tarefa com `done=false` e responder `201` com a tarefa criada.
- **R2** — WHEN o cliente envia `GET /tasks`, THE SYSTEM SHALL responder `200` com todas as tarefas na ordem de criação.
- **R3** — IF o título estiver ausente, vazio, só com espaços, não for texto ou passar de 120 caracteres, THEN THE SYSTEM SHALL responder `400` com um código de erro estável e não criar nada.
- **R4** — IF o corpo não for JSON válido, THEN THE SYSTEM SHALL responder `400` com `invalid_json`.

## Critérios de aceite

- **CA1** — Dado uma lista vazia, quando envio `{"title": "Comprar pão"}`, então recebo `201` e `{"id": 1, "title": "Comprar pão", "done": false}`.
- **CA2** — Dado que criei "A" e depois "B", quando listo, então recebo `200` com `["A", "B"]` nessa ordem; com a lista vazia recebo `[]`.
- **CA3** — Dado um título vazio, só espaços, nulo ou numérico, quando envio, então recebo `400 title_required` e a lista continua vazia; com 121 caracteres recebo `400 title_too_long`; com 120 caracteres a tarefa é criada.
- **CA4** — Dado um corpo que não é JSON, quando envio, então recebo `400 invalid_json`.

## Premissas

- Tarefas ficam em memória; reiniciar apaga tudo (aceito para o exemplo).

## Dúvidas em aberto

- [x] Limite do título? → 120 caracteres (decisão humana em 2026-12-15).

## Rastreabilidade

| Requisito | Critério(s) | Task(s) | Evidência |
|-----------|-------------|---------|-----------|
| R1        | CA1         | T1, T2  | `test_ca1_*` |
| R2        | CA2         | T1, T2  | `test_ca2_*` |
| R3        | CA3         | T1      | `test_ca3_*` |
| R4        | CA4         | T2      | `test_ca4_*` |

## Checklist de qualidade (antes de pedir aprovação)

- [x] Requisitos escritos em EARS, sem ambiguidade.
- [x] Todo critério de aceite é **verificável**.
- [x] Cada requisito tem ao menos um critério de aceite mapeado.
- [x] Escopo "fora" preenchido explicitamente.
- [x] Sem detalhe de implementação.
- [x] Nada contraria a `constitution.md` do projeto.
- [x] Dúvidas críticas viraram pergunta em aberto, não achismo.
