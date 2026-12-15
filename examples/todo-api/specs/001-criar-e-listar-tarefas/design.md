# DESIGN — Criar e listar tarefas

- **ID:** 001-criar-e-listar-tarefas
- **Status:** done
- **Requirements:** ./requirements.md (aprovado em 2026-12-15)
- **Branch:** feat/criar-e-listar-tarefas
- **Data:** 2026-12-15

## Estratégia técnica

Domínio puro em `todo/domain.py` (`Task` imutável + `TaskList` que valida e numera) e uma borda
`App.handle(method, path, body) -> (status, json)` em `todo/api.py`, sem framework. `serve()`
só liga a borda num `http.server` para teste manual. Segue P2 (regra no domínio), P3 (só stdlib)
e P4 (validação no domínio, erro com código estável).

## Impacto no código

| Área / arquivo | Mudança | Motivo |
|----------------|---------|--------|
| `todo/domain.py` | criar | R1, R2, R3 |
| `todo/api.py`    | criar | R1, R2, R4 |
| `tests/test_api.py` | criar | CA1–CA4 |

## Riscos

- Validação duplicada na borda e no domínio → só o domínio valida o título; a borda valida só o JSON.

## Guidelines aplicáveis

`tdd` (todo comportamento), `defensive-programming` e `secure-by-default` na entrada,
`error-handling` (códigos estáveis), `kiss`/`yagni` (nada de framework ou banco).

## Ordem de execução

1. Domínio: `TaskList.add` e `TaskList.all` com as regras de título.
2. Borda: `App.handle` para `GET`/`POST /tasks`, JSON inválido e rota desconhecida.

## Estratégia de testes

| CA  | Nível | Casos |
|-----|-------|-------|
| CA1 | comportamento pela borda | feliz |
| CA2 | comportamento pela borda | feliz, lista vazia |
| CA3 | comportamento pela borda | vazio, espaços, nulo, número, 120 (limite), 121 |
| CA4 | comportamento pela borda | corpo inválido |

## Validação planejada

- `python3 -m pytest -q` verde, um teste por caso acima. Cobertura: toda regra de `domain.py`
  exercitada pelos testes de CA3.
