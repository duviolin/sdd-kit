# Como contribuir com o sdd-kit

Obrigado pelo interesse. O kit é pequeno de propósito: cada skill é um `SKILL.md`, cada regra
determinística é um script Python sem dependências, e tudo tem teste.

## Rodar localmente

```bash
python3 -m pip install pytest
python3 -m pytest -q tests                      # testes do kit
(cd examples/todo-api && python3 -m pytest -q)  # testes do exemplo
claude plugin validate .                        # valida o plugin (precisa do Claude Code)
claude --plugin-dir .                           # abre o Claude Code com o kit desta pasta
```

## Regras da casa

- **Comportamento determinístico vira script com teste.** Hooks e scripts em `sdd/` não usam
  bibliotecas fora da padrão do Python e têm teste em `tests/`.
- **Skill nova** precisa de `name` igual ao nome da pasta, `model:` e uma `description` que diga
  quando disparar. O teste `tests/test_plugin_structure.py` confere.
- **Versão:** suba `plugin.json` e `marketplace.json` juntos e adicione a entrada no
  `CHANGELOG.md` (a CI falha se faltar). Veja os critérios de MAJOR/MINOR/PATCH no topo do
  changelog.
- **Commits** no estilo `feat:`, `fix:`, `docs:`, `test:`, `chore:`, com a versão no fim quando
  houver bump, por exemplo `feat: modo leve (v2.0.0)`.
- Documentação em português por enquanto; descrições das skills em inglês (é o que o Claude
  usa para decidir quando disparar).
