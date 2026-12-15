# CONSTITUTION — todo-api (exemplo do sdd-kit)

- **Status:** living document
- **Versão:** v1
- **Atualizado:** 2026-12-15

> Princípios **inegociáveis** deste projeto. Governam toda a trilha SDD.

## Princípios

- **P1 —** Toda regra de negócio nasce de um teste que falha antes (TDD, `tdd`).
- **P2 —** Regra de negócio vive no domínio (`todo/domain.py`); a borda HTTP (`todo/api.py`) só traduz.
- **P3 —** Nenhuma dependência fora da biblioteca padrão do Python, exceto `pytest` para testes.
- **P4 —** Entrada externa é não confiável: todo campo é validado no domínio e erro vira 4xx com código estável.

## Padrões de código

- Python 3.10+, PEP 8, nomes em inglês no código e mensagens de erro como códigos (`title_required`).
- Guidelines aplicáveis por padrão: `clean-code`, `kiss`, `yagni`, `defensive-programming`.

## Testes (piso de QA — inegociável)

- **Cobertura mínima:** 100% das regras de negócio novas. Comando: `python3 -m pytest -q`.
- **Tipos obrigatórios:** teste de comportamento pela borda (`App.handle`), sem rede.
- **Sempre testar:** caminho feliz **e** negativo/borda/erro.

## Erros & segurança

- Erro de validação → `400` com `{"error": "<codigo>"}`; rota desconhecida → `404`.
- Nada de `eval`, nada de segredo no código.

## Processo

- Branch `feat|fix|chore/<slug>`; merge só com `acceptance.md` aprovado.

---

## Histórico de versões

| Versão | Data | Mudança | Quem |
|--------|------|---------|------|
| v1     | 2026-12-15 | criação | exemplo |
