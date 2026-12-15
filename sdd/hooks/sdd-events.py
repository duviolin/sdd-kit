#!/usr/bin/env python3
"""sdd-events — grava o que o kit está fazendo em `.sdd/events.jsonl` para o painel ao vivo.

Registrado em vários eventos do Claude Code (ver hooks/hooks.json):
- PreToolUse  Skill        → fase iniciada (skill sdd-*), com o modelo efetivo da fase
- PreToolUse  Agent|Task   → subagente criado (descrição, tipo, modelo)
- PostToolUse Agent|Task   → subagente terminou
- UserPromptSubmit         → mensagem do humano (só o começo, para mostrar aprovações)
- Stop                     → o Claude terminou o turno e está esperando o humano

Só grava em projeto que usa o kit (tem `.sdd/`, `state.md` ou `specs/`) e se `events` não for
`false` em `.sdd/config.json`. Nunca bloqueia nada: sai sempre com 0.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _sddlib as L  # noqa: E402

AGENT_TOOLS = {"Agent", "Task"}


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    root = L.project_root(data.get("cwd"))
    hook = data.get("hook_event_name", "")
    tool = data.get("tool_name", "")
    tin = data.get("tool_input") or {}
    branch = L.current_branch(root)
    base = {"session": (data.get("session_id") or "")[:8], "branch": branch,
            "feature": L.feature_for_branch(root, branch)}

    ev = None
    if hook == "PreToolUse" and tool == "Skill":
        skill = str(tin.get("skill", "")).split(":")[-1]
        if skill.startswith("sdd-"):
            model, origin = L.effective_model(L.load_config(root), skill)
            ev = {"type": "phase", "phase": skill, "model": model, "origin": origin}
    elif hook == "PreToolUse" and tool in AGENT_TOOLS:
        ev = {"type": "agent_start", "id": data.get("tool_use_id", ""),
              "desc": str(tin.get("description", ""))[:80],
              "agent": tin.get("subagent_type") or "general-purpose",
              "model": tin.get("model") or "herdado"}
    elif hook == "PostToolUse" and tool in AGENT_TOOLS:
        ev = {"type": "agent_end", "id": data.get("tool_use_id", ""),
              "desc": str(tin.get("description", ""))[:80]}
    elif hook == "UserPromptSubmit":
        text = " ".join(str(data.get("prompt", "")).split())
        ev = {"type": "human", "text": text[:120]}
    elif hook == "Stop":
        ev = {"type": "waiting"}

    if ev:
        base.update(ev)
        L.emit_event(root, base)
    sys.exit(0)


if __name__ == "__main__":
    main()
