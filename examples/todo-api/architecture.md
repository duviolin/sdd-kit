# ARCHITECTURE — todo-api (exemplo do sdd-kit)

- **Status:** living document
- **Atualizado:** 2026-12-15

## Visão geral

API HTTP mínima de tarefas, em memória, feita para mostrar uma trilha SDD completa. Sem banco,
sem framework: o objetivo é o processo, não a tecnologia.

## Componentes

| Componente | Responsabilidade | Tecnologia | Localização |
|------------|------------------|------------|-------------|
| Domínio    | `Task`, `TaskList` e as regras de validação | Python stdlib | `todo/domain.py` |
| Borda HTTP | traduz pedido → domínio e erro → status | `http.server` | `todo/api.py` |
| Testes     | provam cada critério de aceite | pytest | `tests/` |

## Decisões arquiteturais

| Decisão | Contexto | Consequência |
|---------|----------|--------------|
| Armazenamento em memória | exemplo didático | dados somem ao reiniciar |
| `App.handle` puro | testar sem subir servidor | `serve()` fica fino e sem regra |

## Restrições e convenções

- Regras só no domínio (P2). Códigos de erro estáveis em snake_case.
