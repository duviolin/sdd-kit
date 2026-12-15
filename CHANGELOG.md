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

## [1.4.0] — 2026-12-15

Lições do Clave levadas de volta para o kit.

### Adicionado
- `.sdd/config.json` com opções do projeto, todas desligadas por padrão.
- Hook `sdd-guard` com duas garantias opcionais:
  - `require_sdd` — "use o kit" (versão genérica do `sdd-obrigatorio.py` do Clave): bloqueia
    edição de código sem feature ativa na branch.
  - `merge_guard` — "merge só com palavra do humano" (P5 do Clave): bloqueia `gh pr merge`,
    merge via API, `git merge` e `git push` em branch protegida até o humano escrever a palavra.
- Hook `sdd-prompt` (UserPromptSubmit) que registra a palavra de merge digitada pelo humano.
- `sdd/scripts/sddctl.py`: `init`, `config`, `next-id`, `log`, `compact-state`.
- `specs/HISTORY.md`: histórico append-only das features.

### Alterado
- `state.md` agora é curto: trava, em execução, próxima ação e fila. O histórico saiu dele.
- `sdd-lock` também bloqueia Bash que grava (`git commit/push`, `sed -i`, `>`, `tee`, `rm`, `mv`…)
  fora da branch dona, e acha a raiz do projeto a partir de subpastas.
- Numeração de specs olha todas as branches locais e remotas (`sddctl.py next-id`), o que evita
  o caso de duas branches pegarem o mesmo número. Opção `numbering: "date"` para `AAAAMMDD-slug`.

### Migração
- Projeto com histórico dentro do `state.md`: rode `sddctl.py compact-state` uma vez (ou peça
  "enxuga o state" ao `sdd-state`). Nada é perdido; as linhas vão para `specs/HISTORY.md`.
- Coloque `.sdd/lock` e `.sdd/merge-approval` no `.gitignore` (`sddctl.py init` faz isso).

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

[1.4.0]: https://github.com/duviolin/sdd-kit/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/duviolin/sdd-kit/compare/c8bc42e...v1.3.0
