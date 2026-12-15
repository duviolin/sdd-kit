# STATE — <projeto>

- **Atualizado:** <YYYY-MM-DD HH:MM>

> Fonte única de "o que está em execução **agora**". Toda skill lê este arquivo **antes de agir**,
> então ele fica curto: só a trava, o que está em execução e a fila. O passado vai para
> [`specs/HISTORY.md`](specs/HISTORY.md) (append-only, via `sddctl.py log`) — ninguém precisa
> lê-lo para trabalhar. A trava é reforçada pelo hook `sdd-lock` + arquivo `.sdd/lock`.

## Em execução (LOCK)

- **Feature:**    <NNN-slug | nenhuma>
- **Etapa:**      <sdd-requirements | sdd-design | sdd-backlog | sdd-analyze | sdd-delivery | sdd-acceptance | —>
- **Branch:**     <feat|fix|chore/slug | —>
- **Status:**     free            # free | in_progress | paused | blocked
- **Dono:**       <você / marca da sessão>
- **Task atual:** <Tn de N | —>
- **Início:**     <YYYY-MM-DD HH:MM | —>
- **Próxima ação:** <o que fazer ao retomar, numa frase | —>

## Fila

- <NNN-slug ou pedido ainda sem spec — uma linha cada, na ordem>

## Histórico

Movido para [`specs/HISTORY.md`](specs/HISTORY.md) (append-only, via `sddctl.py log`).
