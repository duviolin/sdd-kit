# Tarefas — como funciona hoje

- **Atualizado:** 2026-12-15 (por `sdd-quick` da spec 002)
- **Origem:** [002-rota-com-barra-final](../../specs/002-rota-com-barra-final/quick.md),
  [001-criar-e-listar-tarefas](../../specs/001-criar-e-listar-tarefas/acceptance.md)

> Spec viva: descreve o comportamento **atual**. O histórico de cada mudança está nas specs.

## O que faz

Cria tarefas com um título e lista todas na ordem em que foram criadas. Tudo fica em memória.

## Regras em vigor

- Título obrigatório, texto, não vazio e até 120 caracteres (`title_required`, `title_too_long`).
- Espaços nas pontas do título são removidos.
- Corpo que não é JSON (ou não é objeto) → `400 invalid_json`.
- `/tasks`, `/tasks/` e `/tasks?…` são a mesma rota.

## Contratos

- `POST /tasks` `{"title": "Comprar pão"}` → `201 {"id": 1, "title": "Comprar pão", "done": false}`
- `GET /tasks` → `200 [ … ]`

## Fora do comportamento atual

- Concluir, editar ou apagar tarefa. Persistência entre reinícios.
