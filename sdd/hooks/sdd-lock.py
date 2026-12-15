#!/usr/bin/env python3
"""sdd-lock — PreToolUse hook do sdd-kit.

Trava cooperativa REFORÇADA: se existir `.sdd/lock` no projeto e a branch dona for diferente da
branch atual, bloqueia escrita — Edit/Write/MultiEdit/NotebookEdit e, desde a v1.4, Bash que
grava (git commit/push/merge…, sed -i, redirecionamento `>`, tee, rm, mv, cp…). Evita que outra
janela de contexto sobrescreva o trabalho em andamento. É no-op em projeto sem `.sdd/lock`.

Protocolo: lê o JSON do PreToolUse no stdin. exit 0 = permite; exit 2 = bloqueia (stderr volta
para o modelo). Edições a `state.md` e a `.sdd/` seguem sempre liberadas (para gestão/override),
e `git checkout/switch` também (é o jeito de voltar para a branch dona).
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _sddlib as L  # noqa: E402

WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
TTL_SECONDS = 8 * 3600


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
    lock_path = os.path.join(root, ".sdd", "lock")
    if not os.path.isfile(lock_path):
        allow()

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

    lock = L.read_json(lock_path)
    if not isinstance(lock, dict):
        allow()

    ts = lock.get("ts", 0)
    if ts and (time.time() - ts) > TTL_SECONDS:
        print("[sdd-lock] lock expirado (> 8h) de "
              f"{lock.get('feature')} / {lock.get('branch')} — permitindo; revise o state.md.",
              file=sys.stderr)
        allow()

    cur = L.current_branch(root)
    locked_branch = lock.get("branch", "")
    if locked_branch and cur and locked_branch == cur:
        allow()  # mesma feature/branch — segue o trabalho

    deny(f"{what} bloqueada — trava ativa: feature '{lock.get('feature')}' na branch "
         f"'{locked_branch}' (dono {lock.get('owner')}). Você está em '{cur or 'sem git'}'. "
         f"Use sdd-state (release) ou troque para a branch da feature. "
         f"Edições a state.md/.sdd continuam liberadas.")


if __name__ == "__main__":
    main()
