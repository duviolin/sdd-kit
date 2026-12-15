#!/usr/bin/env python3
"""Hook do sdd-kit: garante que o trabalho da fase rode no modelo da fase.

O `model:` do frontmatter de uma skill só vale quando a pessoa digita /sdd-kit:<skill>. Quando
a skill dispara sozinha, a sessão mantém o modelo dela, e pedir para "delegar a um subagente"
não basta: no teste real o modelo às vezes delegava, às vezes fazia inline.

Por isso, com `model_enforce: "block"` (padrão) e uma feature ativa na branch:
- se o modelo da sessão principal é diferente do modelo da fase, este hook nega ao agente
  principal editar arquivos, ler/buscar código e rodar Bash (fora do próprio kit e do git);
- nega também abrir subagente com outro modelo que não o da fase.
Dentro de um subagente (o input traz `agent_id`) tudo passa: é ali que o trabalho deve rodar.

Também guarda o modelo da sessão a partir do SessionStart e do PostModelSwitch.
Erro interno nunca bloqueia: sai com 0.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _sddlib as L  # noqa: E402

AGENT_TOOLS = {"Agent", "Task"}
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
READ_TOOLS = {"Read", "Grep", "Glob"}
READ_ALLOW = {"constitution.md", "architecture.md", "specs/HISTORY.md"}


def _inside(root, path):
    if not path:
        return True  # sem caminho = raiz do projeto
    full = path if os.path.isabs(path) else os.path.join(root, path)
    try:
        return os.path.realpath(full).startswith(os.path.realpath(root) + os.sep) \
            or os.path.realpath(full) == os.path.realpath(root)
    except Exception:
        return True


def _bash_ok(cmd):
    """Comandos que o agente principal pode rodar mesmo na fase "errada": o próprio kit e git."""
    for seg, _masked in L._segments(cmd):
        toks = L._tokens(seg)
        if not toks:
            continue
        joined = " ".join(toks)
        if "sddctl.py" in joined or "usage.py" in joined:
            continue
        if toks[0] == "git" or toks[0] in ("pwd", "ls", "echo", "cd"):
            continue
        return False
    return True


def decide(root, data, cfg):
    """Devolve (mensagem, modo) para negar/avisar, ou None para deixar passar."""
    if data.get("agent_id"):
        return None
    mode = cfg.get("model_enforce", "block")
    if mode not in ("block", "warn"):
        return None
    lock = L.active_lock_for_branch(root, L.current_branch(root))
    phase = (lock or {}).get("phase") or ""
    if not lock or phase.removeprefix("sdd-") not in L.FEATURE_PHASES:
        return None
    required, _ = L.effective_model(cfg, phase)
    want = L.model_family(required)
    have = L.model_family(L.session_model(root, data))
    if not want or not have or want == have:
        return None

    tool = data.get("tool_name", "")
    tin = data.get("tool_input") or {}
    if tool in AGENT_TOOLS:
        if L.model_family(tin.get("model")) == want:
            return None
        return (f"[sdd-kit] A fase {phase} roda em {required}. Abra o subagente com "
                f"model: \"{required}\" (sem isso ele herda {have}).", mode)
    if tool in EDIT_TOOLS:
        path = tin.get("file_path") or tin.get("notebook_path") or ""
        if not _inside(root, path) or L.is_sdd_bookkeeping(L.rel(root, path)):
            return None
    elif tool in READ_TOOLS:
        path = tin.get("file_path") or tin.get("path") or ""
        if path and (not _inside(root, path) or L.is_sdd_bookkeeping(L.rel(root, path))
                     or L.rel(root, path) in READ_ALLOW):
            return None
    elif tool == "Bash":
        if _bash_ok(str(tin.get("command", ""))):
            return None
    else:
        return None
    return (f"[sdd-kit] Esta sessão está em {have}, mas a fase {phase} roda em {required} "
            f"(model_profile / models no .sdd/config.json). Faça o trabalho da fase num subagente: "
            f"ferramenta Agent com model: \"{required}\", passando a skill e os caminhos dos "
            f"artefatos; depois revise o que ele devolver. Alternativas: a pessoa troca o modelo "
            f"da sessão com /model, ou desliga a garantia com `sddctl.py set model_enforce warn`.",
            mode)


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    try:
        root = L.project_root(data.get("cwd"))
        hook = data.get("hook_event_name", "")
        if hook == "SessionStart":
            L.remember_session_model(root, data.get("session_id"), data.get("model"))
            sys.exit(0)
        if hook == "PostModelSwitch":
            L.remember_session_model(root, data.get("session_id"), data.get("to_model"))
            sys.exit(0)
        if hook != "PreToolUse":
            sys.exit(0)
        out = decide(root, data, L.load_config(root))
    except Exception:
        sys.exit(0)
    if not out:
        sys.exit(0)
    msg, mode = out
    if mode == "warn":
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                 "additionalContext": msg}}, ensure_ascii=False))
        sys.exit(0)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": "deny",
                                             "permissionDecisionReason": msg}}, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    main()
