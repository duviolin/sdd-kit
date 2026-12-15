# ACCEPTANCE — Criar e listar tarefas

- **ID:** 001-criar-e-listar-tarefas
- **Veredito:** aprovado
- **Branch:** feat/criar-e-listar-tarefas
- **Validado em:** 2026-12-15
- **Validador:** sdd-acceptance (exemplo)

## Escopo entregue vs requisitos

| Requisito | Critério | Coberto? | Evidência |
|-----------|----------|----------|-----------|
| R1        | CA1      | ✅ | `test_ca1_cria_tarefa_e_devolve_201` |
| R2        | CA2      | ✅ | `test_ca2_lista_tarefas_na_ordem_de_criacao`, `test_ca2_lista_vazia` |
| R3        | CA3      | ✅ | `test_ca3_titulo_invalido_devolve_400` (4 casos), `..._no_limite_de_120_passa`, `..._acima_de_120_...` |
| R4        | CA4      | ✅ | `test_ca4_json_invalido_devolve_400` |

## Cobertura de testes

- 11 testes de comportamento pela borda, todos verdes (`python3 -m pytest -q` → `11 passed`).
- Toda regra de `domain.py` (ausente, vazio, tipo, limite) tem teste próprio.

## Diff da branch

- `git diff main...feat/criar-e-listar-tarefas --stat`: `todo/domain.py`, `todo/api.py`,
  `tests/test_api.py`, `pytest.ini`. Bate com o "Impacto no código" do design; nada fora do escopo.

## Conformidade com a CONSTITUTION

- P1 ✅ testes escritos antes (vermelho registrado na T1). P2 ✅ regra só no domínio.
  P3 ✅ só stdlib. P4 ✅ validação no domínio com códigos estáveis.

## Ressalvas / débito técnico

- Nenhuma. Concluir/apagar tarefa ficou fora por escopo (requirements, "Fora").

## Conclusão

Aprovado: os quatro critérios têm prova objetiva, os caminhos de erro estão cobertos e o diff
bate com o design.
