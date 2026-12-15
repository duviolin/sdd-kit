#!/usr/bin/env python3
"""sdd-lock — PreToolUse hook do sdd-kit.

Trava cooperativa REFORÇADA: se esta worktree tem uma feature presa a ela (trava em
`<git-common-dir>/sdd-locks/` desde a v2.0, ou o `.sdd/lock` legado) e a branch atual não é a
dessa feature, bloqueia escrita — Edit/Write/MultiEdit/NotebookEdit e, desde a v1.4, Bash que
grava (git commit/push/merge…, sed -i, redirecionamento `>`, tee, rm, mv, cp…). Evita que outra
janela de contexto sobrescreva o trabalho em andamento. É no-op em worktree sem trava.
Várias features podem rodar em paralelo, cada uma na sua worktree (ver sddctl.py worktree).

Protocolo: lê o JSON do PreToolUse no stdin. exit 0 = permite; exit 2 = bloqueia (stderr volta
para o modelo). Edições a `state.md` e a `.sdd/` seguem sempre liberadas (para gestão/override),
e `git checkout/switch` também (é o jeito de voltar para a branch dona).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _sddlib as L  # noqa: E402

WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def allow():
    sys.exit(0)


def deny(msg):
    print(f"[sdd-lock] {msg}", file=sys.stderr)
    sys.exit(2)


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        allow()

    tool = data.get("tool_name", "")
    if tool not in WRITE_TOOLS and tool != "Bash":
        allow()

    root = L.project_root(data.get("cwd"))
    locks = L.locks_for_worktree(root)
    if not locks:
        allow()  # nenhuma feature presa a esta worktree

    tin = data.get("tool_input") or {}
    if tool == "Bash":
        if not L.bash_writes_outside(root, tin.get("command", ""), L.is_sdd_bookkeeping):
            allow()
        what = "comando Bash que grava"
    else:
        fp = tin.get("file_path") or tin.get("notebook_path") or ""
        if L.is_sdd_bookkeeping(L.rel(root, fp)):
            allow()  # nunca bloquear a gestão do próprio estado/lock
        what = "edição"

    cur = L.current_branch(root)
    live = []
    for lk in locks:
        if L.is_expired(lk):
            print(f"[sdd-lock] lock expirado (> 8h) de {lk.get('feature')} / {lk.get('branch')} "
                  f"— ignorando; revise o state.md.", file=sys.stderr)
            continue
        if cur and lk.get("branch") == cur:
            allow()  # esta worktree está na branch de uma feature dela — segue o trabalho
        live.append(lk)
    if not live:
        allow()

    lk = live[0]
    deny(f"{what} bloqueada — esta worktree pertence à feature '{lk.get('feature')}' na branch "
         f"'{lk.get('branch')}' (dono {lk.get('owner')}). Você está em '{cur or 'sem git'}'. "
         f"Volte para a branch da feature, libere a trava (sdd-state release) ou abra outra "
         f"worktree para trabalhar em paralelo (sddctl.py worktree). "
         f"Edições a state.md/.sdd continuam liberadas.")


if __name__ == "__main__":
    main()
