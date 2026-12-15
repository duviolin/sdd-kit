#!/usr/bin/env python3
"""sdd-guard — PreToolUse hook do sdd-kit com as garantias opcionais do projeto.

Tudo aqui é desligado por padrão e ligado em `.sdd/config.json`:

- `require_sdd: true` — "use o kit": bloqueia edição de código (Edit/Write e Bash que grava)
  quando não há uma feature SDD ativa na branch atual. Specs, docs e `.sdd/` seguem livres
  (`require_sdd_allow`). Versão genérica do sdd-obrigatorio.py do Clave.
- `merge_guard: true` — "merge só com palavra do humano" (P5 do Clave): bloqueia `gh pr merge`,
  merge via API, `git merge` numa branch protegida e `git push` para ela, a menos que o humano
  tenha escrito uma das `merge_words` há menos de `merge_approval_minutes`. Quem registra a
  palavra é o hook `sdd-prompt.py` (UserPromptSubmit), que o modelo não consegue imitar; por
  isso este hook também bloqueia qualquer escrita em `.sdd/merge-approval`.

exit 0 = permite; exit 2 = bloqueia (stderr volta para o modelo).
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _sddlib as L  # noqa: E402

WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
APPROVAL_REL = ".sdd/merge-approval"


def deny(msg):
    print(f"[sdd-guard] {msg}", file=sys.stderr)
    sys.exit(2)


def check_merge(root, cfg, cmd):
    if not cfg.get("merge_guard"):
        return
    hits = L.merge_commands(cmd, L.current_branch(root), set(cfg.get("protected_branches") or []))
    if not hits:
        return
    appr = L.read_json(os.path.join(root, APPROVAL_REL)) or {}
    age = time.time() - float(appr.get("ts", 0) or 0)
    if age <= float(cfg.get("merge_approval_minutes", 30)) * 60:
        return
    words = ", ".join(f'"{w}"' for w in cfg.get("merge_words", []))
    deny(f"merge bloqueado: este projeto só faz merge com a palavra do humano ({words}). "
         f"Comando: `{hits[0]}`. Pare e peça a autorização; não tente contornar.")


def check_require_sdd(root, cfg, tool, tin):
    if not cfg.get("require_sdd"):
        return
    branch = L.current_branch(root)
    if L.active_lock_for_branch(root, branch):
        return
    allow_globs = cfg.get("require_sdd_allow") or []

    def allowed(relpath):
        return L.is_sdd_bookkeeping(relpath) or L.matches_any(relpath, allow_globs)

    if tool == "Bash":
        # git commit/push de specs é livre; o que importa aqui é gravar arquivo de código.
        writes = [w for w in L.bash_writes(tin.get("command", "")) if w[0] == "file"]
        blocked = any(not t or any(not allowed(L.rel(root, x)) for x in t) for _, t in writes)
        target = "comando Bash que grava código"
    else:
        relpath = L.rel(root, tin.get("file_path") or tin.get("notebook_path") or "")
        blocked = not allowed(relpath)
        target = f"edição de '{relpath}'"
    if blocked:
        deny(f"{target} bloqueada: este projeto exige o sdd-kit e não há feature ativa na branch "
             f"'{branch or 'sem git'}'. Comece pelo sdd-requirements (ou sdd-quick, para bug e "
             f"ajuste pequeno) e adquira a trava com o sdd-state antes de editar código.")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    tool = data.get("tool_name", "")
    if tool not in WRITE_TOOLS and tool != "Bash":
        sys.exit(0)
    root = L.project_root(data.get("cwd"))
    cfg = L.load_config(root)
    tin = data.get("tool_input") or {}

    if cfg.get("merge_guard"):
        if tool == "Bash":
            cmd = tin.get("command", "")
            if "merge-approval" in cmd:
                deny("só o humano registra a autorização de merge (.sdd/merge-approval).")
        elif L.rel(root, tin.get("file_path") or "") == APPROVAL_REL:
            deny("só o humano registra a autorização de merge (.sdd/merge-approval).")

    if tool == "Bash":
        check_merge(root, cfg, tin.get("command", ""))
    check_require_sdd(root, cfg, tool, tin)
    sys.exit(0)


if __name__ == "__main__":
    main()
