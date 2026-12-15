# STATE — <projeto>

- **Atualizado:** <YYYY-MM-DD HH:MM>

> O que está em execução **agora**. Toda skill lê este arquivo antes de agir, então ele fica
> curto: uma linha por feature ativa, a próxima ação e a fila. O passado vai para
> [`specs/HISTORY.md`](specs/HISTORY.md) (append-only). A verdade entre sessões e worktrees são
> as travas: `python3 ${CLAUDE_PLUGIN_ROOT}/sdd/scripts/sddctl.py status`.

## Em execução

| Feature | Etapa | Task | Branch | Worktree | Status | Próxima ação |
|---------|-------|------|--------|----------|--------|--------------|
| <NNN-slug> | <sdd-…> | <Tn de N | —> | <feat/slug> | <. ou ../repo-NNN> | <in_progress | paused | blocked> | <o que fazer ao retomar> |

> Sem feature ativa: deixe só o cabeçalho da tabela. Em branches paralelas, cada feature mexe
> só na **sua** linha.

## Fila

- <NNN-slug ou pedido ainda sem spec — uma linha cada, na ordem>

## Histórico

Movido para [`specs/HISTORY.md`](specs/HISTORY.md) (append-only, via `sddctl.py log`).
