# Changelog

Todas as mudanças relevantes do sdd-kit ficam registradas aqui.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto usa
[versionamento semântico](https://semver.org/lang/pt-BR/):

- **MAJOR** quando muda um formato que o projeto-alvo já tem versionado (`state.md`, trava,
  estrutura de `specs/`) ou quando uma skill deixa de existir.
- **MINOR** para skill, hook, template ou opção nova que não quebra quem já usa.
- **PATCH** para correção e documentação.

A versão fica em `.claude-plugin/plugin.json` e em `.claude-plugin/marketplace.json`, sempre
iguais (a CI confere), e cada versão publicada ganha uma tag `vX.Y.Z`.

## [1.3.0] — 2026-12-15

### Adicionado
- Testes automatizados (pytest) para o hook `sdd-lock`, para o agregador `usage.py` e para a
  estrutura do plugin (manifestos, frontmatter das skills, assets citados, hooks).
- CI no GitHub Actions: roda os testes em Python 3.10 e 3.13 e valida o plugin com
  `claude plugin validate` a cada PR.
- Projeto de exemplo `examples/todo-api/`: uma API de tarefas com a trilha completa da spec
  `001` (requirements → design → tasks com vermelho e verde → acceptance).
- Este `CHANGELOG.md`, `CONTRIBUTING.md` e modelos de issue e de PR.

## [1.2.1] — 2026-09-19

### Alterado
- Diagrama do fluxo mostra `sdd-state` e `sdd-report` como transversais.

## [1.2.0] — 2026-09-19

### Adicionado
- `sdd-report` e `sdd/report/usage.py`: tokens, tempo, mix de modelos e custo estimado por
  feature e por fase, lidos dos transcripts locais.

## [1.1.1] — 2026-09-19

### Alterado
- Documenta o loop de aprovação por task e a estratégia de fallback de modelo.

## [1.1.0] — 2026-09-19

### Adicionado
- Modelo do Claude por fase via `model:` no frontmatter (Opus decide, Sonnet executa, Haiku anota).

## [1.0.0] — 2026-09-05

### Adicionado
- Primeira versão pública: 9 skills `sdd-*`, templates, guidelines, hook `sdd-lock` e
  marketplace do Claude Code.

[1.3.0]: https://github.com/duviolin/sdd-kit/compare/c8bc42e...v1.3.0
