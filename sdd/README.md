# SDD — fluxo portátil (skills `sdd-*`)

Spec-Driven Development como um conjunto de skills globais do Claude Code. Roda em
**qualquer projeto**, sem copiar nada por repo. Toda a trilha fica versionada no
próprio repositório-alvo (auditoria persistida), independente do histórico da conversa.

## Ordem do fluxo

```
sdd-constitution        (opcional, 1x por projeto — princípios inegociáveis)
sdd-discovery           (opcional, 1x por projeto / quando muda de forma relevante)
        │
        ▼
sdd-requirements ─► [APROVAÇÃO HUMANA] ─► sdd-design ─► sdd-backlog ─► sdd-analyze ─► sdd-delivery ─► sdd-acceptance
```

- **sdd-constitution** → `constitution.md` (princípios inegociáveis, nível projeto).
- **sdd-discovery** → `architecture.md` (nível projeto, evolutivo).
- **sdd-requirements** → `specs/<NNN>-<slug>/requirements.md` (EARS). **Para e pede aprovação. Não avança sozinha.**
- **sdd-design** → `specs/<NNN>-<slug>/design.md` (só depois dos requisitos aprovados).
- **sdd-backlog** → `specs/<NNN>-<slug>/tasks.md`.
- **sdd-analyze** → gate de consistência (requirements ↔ design ↔ tasks). Não escreve artefato; bloqueia se algo não bater.
- **sdd-delivery** → executa **uma task por vez**, só fecha com **evidência objetiva** (red-first).
- **sdd-acceptance** → valida a entrega contra o diff da branch → `specs/<NNN>-<slug>/acceptance.md`.
- **sdd-state** (transversal) → mantém `state.md` + `.sdd/lock`: uma feature ativa por vez, retomada segura.

## Convenção de artefatos (no projeto-alvo)

```
<projeto>/
├── constitution.md                 # princípios inegociáveis (único por projeto)
├── architecture.md                 # visão técnica real (único por projeto)
├── state.md                        # o que está rodando AGORA: trava + fila (curto)
├── .sdd/config.json                # opções do projeto (versionado; `sddctl.py init` cria)
├── .sdd/lock                       # trava (feature/branch/dono/ts) — local, no .gitignore
└── specs/
    ├── HISTORY.md                  # histórico append-only (sddctl.py log)
    └── <NNN>-<slug>/
        ├── requirements.md
        ├── design.md
        ├── tasks.md
        └── acceptance.md
```

- `<NNN>` = próximo número livre **em todas as branches** (`sddctl.py next-id <slug> --fetch`),
  com 3 dígitos. Ou `<AAAAMMDD>` se o projeto preferir `"numbering": "date"`.
- `<slug>` = kebab-case curto do título da feature.
- Cada artefato tem um cabeçalho `Status:` — o estado vive no arquivo, não numa conversa.

## Gates de aprovação

- **requirements → design**: exige um "aprovado"/"segue" humano explícito. A skill
  `sdd-requirements` **nunca** gera o design no mesmo turno.
- **backlog → delivery**: `sdd-analyze` precisa dar **consistente** antes de codar.
- **última task → acceptance**: `sdd-acceptance` só emite `acceptance.md: aprovado` com evidência —
  cobertura conferida contra o piso da `constitution.md`, todo CA e caminho de erro provado.

## Trava de execução (state.md + hook)

- `state.md` (raiz) é a fonte única de "o que está rodando / onde paramos" e fica **curto** (trava,
  em execução, fila). O histórico vai para `specs/HISTORY.md`, que nenhuma skill precisa ler para
  agir. `.sdd/lock` guarda a trava (feature, branch, dono, timestamp). Gerenciados por `sdd-state`.
  Projeto antigo com histórico dentro do `state.md`: `sddctl.py compact-state` migra.
- O script `sdd/hooks/sdd-lock.py` (PreToolUse) **bloqueia Edit/Write e Bash que grava**
  (`git commit/push/merge`, `sed -i`, `>`, `tee`, `rm`, `mv`, `cp`…) quando o lock pertence a
  outra branch — evita duas janelas se sobrescreverem. É **advisory reforçada**, não mutex de SO:
  edições a `state.md`/`.sdd` e `git checkout/switch` seguem liberados, lock > 8h é tratado como
  expirado, e um script arbitrário (`python x.py`) não é detectado.
- **Registro automático:** o plugin declara os hooks em `hooks/hooks.json`; eles passam a valer
  assim que o plugin é instalado/ativado — sem editar `settings.json` na mão.

## Configuração do projeto (`.sdd/config.json`)

Tudo é opcional; sem o arquivo, o kit se comporta como antes. `sddctl.py init` cria com os padrões
e põe `.sdd/lock` e `.sdd/merge-approval` no `.gitignore`.

| Chave | Padrão | O que faz |
|-------|--------|-----------|
| `require_sdd` | `false` | **"Use o kit."** Hook `sdd-guard` bloqueia edição de código sem feature ativa na branch. |
| `require_sdd_allow` | `specs/**`, `docs/**`, `*.md`, `.sdd/**`, `.github/**` | O que pode ser editado mesmo sem feature ativa. |
| `merge_guard` | `false` | **Merge só com palavra do humano.** Bloqueia `gh pr merge`, merge via API, `git merge` e `git push` em branch protegida. |
| `merge_words` | `mergeia`, `mergear`, `pode mergear`, `merge aprovado`, `faz o merge` | Palavras que, digitadas pelo humano, liberam o merge. |
| `merge_approval_minutes` | `30` | Quanto tempo a palavra vale. |
| `protected_branches` | `main`, `master` | Branches onde merge/push exige a palavra. |
| `numbering` | `seq` | `seq` = `001-slug` sem colisão entre branches; `date` = `20261215-slug`. |

Como a palavra do humano é verificada: o hook `sdd-prompt.py` (UserPromptSubmit) lê o que a
pessoa digitou e grava `.sdd/merge-approval`; o `sdd-guard` bloqueia o modelo de escrever esse
arquivo. O modelo não consegue se autorizar.

## `sddctl.py` — utilitário determinístico

```bash
CTL="python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py"
$CTL init                                 # cria .sdd/config.json + .gitignore
$CTL config [chave]                       # config efetiva
$CTL next-id "<título>" [--fetch]         # próximo id livre em todas as branches
$CTL log <feature> <etapa> <evento...>    # 1 linha em specs/HISTORY.md
$CTL compact-state                        # migra o histórico antigo do state.md
```

## Assets deste pacote

- `templates/` — esqueleto de cada artefato. As skills copiam daqui e preenchem.
- `guidelines/` — princípios de engenharia citados por `sdd-design` e `sdd-delivery`
  (`tdd`, `test-strategy`, `solid`, `defensive-programming`, `rich-domain`, `dry`, `kiss`, `yagni`,
  `clean-code`, `error-handling`, `secure-by-default`, `code-review`).
- `hooks/` — `sdd-lock.py` (trava), `sdd-guard.py` (use o kit + merge com palavra),
  `sdd-prompt.py` (registra a palavra do humano) e `_sddlib.py` (código comum).
- `scripts/` — `sddctl.py`, o utilitário que as skills chamam.

> As skills referenciam estes assets via `${CLAUDE_PLUGIN_ROOT}/sdd/...`, resolvido pelo Claude Code
> quando o plugin está ativo. Se `sdd/` estiver ausente/parcial, reinstale o plugin.
