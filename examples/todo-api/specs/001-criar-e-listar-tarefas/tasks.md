# TASKS — Criar e listar tarefas

- **ID:** 001-criar-e-listar-tarefas
- **Design:** ./design.md
- **Data:** 2026-12-15

## T1 — Domínio: criar e listar com validação do título

- **Status:** done
- **Origem:** design passo 1 · R1, R2, R3 · CA1, CA2, CA3
- **Fazer:** `Task` e `TaskList.add/all` em `todo/domain.py`.
- **Casos de borda/erro:** título vazio, só espaços, nulo, numérico, 120 e 121 caracteres.
- **Evidência esperada:** `test_ca1_*`, `test_ca2_*`, `test_ca3_*` verdes.
- **Bloqueios:** nenhum
- **Evidência obtida:**
  ```
  $ python3 -m pytest -q tests
  E   ModuleNotFoundError: No module named 'todo.api'
  1 error in 0.10s                      # vermelho: nada implementado
  $ python3 -m pytest -q tests -k "ca1 or ca2 or ca3"
  9 passed, 2 deselected in 0.04s       # verde
  ```

## T2 — Borda HTTP: rotas, JSON inválido e 404

- **Status:** done
- **Origem:** design passo 2 · R1, R2, R4 · CA1, CA2, CA4
- **Fazer:** `App.handle` e `serve()` em `todo/api.py`.
- **Casos de borda/erro:** corpo não-JSON, JSON que não é objeto, rota desconhecida.
- **Evidência esperada:** `test_ca4_*` e `test_rota_desconhecida_*` verdes; suíte inteira verde.
- **Bloqueios:** depende de T1
- **Evidência obtida:**
  ```
  $ python3 -m pytest -q tests -k "ca4 or rota"
  2 passed, 9 deselected in 0.03s
  $ python3 -m pytest -q
  11 passed in 0.04s
  ```

---
### Resumo

| Task | Status | Critérios cobertos | Paralela |
|------|--------|--------------------|----------|
| T1   | done   | CA1, CA2, CA3 | não |
| T2   | done   | CA1, CA2, CA4 | não |
