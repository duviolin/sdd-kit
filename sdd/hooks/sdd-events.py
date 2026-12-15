#!/usr/bin/env python3
"""sdd-events — grava o que o kit está fazendo em `.sdd/events.jsonl` para o painel ao vivo.

Registrado em vários eventos do Claude Code (ver hooks/hooks.json):
- PreToolUse  Skill        → fase iniciada (skill sdd-*), com o modelo efetivo da fase
- PreToolUse  Agent|Task   → subagente criado (descrição, tipo, modelo)
- PostToolUse Agent|Task   → subagente terminou
- PostToolUse Skill        → devolve ao modelo um lembrete do modelo obrigatório da fase e da
                             autonomia (additionalContext); não grava evento
- UserPromptSubmit         → mensagem do humano (só o começo, para mostrar aprovações); se for o
                             relatório de um subagente em segundo plano, marca o fim dele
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


def remind(root, skill):
    """Logo depois que a skill carrega, lembra o modelo OBRIGATÓRIO da fase e a autonomia.

    No teste real, com o texto só dentro da skill, o modelo fez backlog/analyze inline em Sonnet
    em vez de delegar ao Haiku do perfil econômico. O lembrete entra como contexto do hook.
    """
    if skill == "sdd-state":
        return
    cfg = L.load_config(root)
    model, origin = L.effective_model(cfg, skill)
    lines = [f"[sdd-kit] {skill}: esta fase roda em **{model}** ({origin})."]
    lines.append(f"Se você não é {model}, é OBRIGATÓRIO fazer o trabalho da fase num subagente "
                 f"(ferramenta Agent, model: \"{model}\") — não faça inline. Só faça inline se "
                 f"você já for {model}.")
    if skill == "sdd-delivery":
        auto = cfg.get("autonomy", "task")
        if auto in ("phase", "acceptance"):
            lines.append(f"Autonomia \"{auto}\": feche TODAS as tasks em sequência, cada uma com "
                         f"evidência, sem perguntar \"posso seguir?\" entre elas"
                         + (" e emende o sdd-acceptance." if auto == "acceptance" else
                            "; pare só no fim do delivery."))
    if skill == "sdd-quick":
        lines.append(f"Autonomia do modo leve: \"{cfg.get('quick_autonomy', 'acceptance')}\".")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                             "additionalContext": " ".join(lines)}},
                     ensure_ascii=False))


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
    elif hook == "PostToolUse" and tool == "Skill":
        skill = str(tin.get("skill", "")).split(":")[-1]
        if skill.startswith("sdd-"):
            remind(root, skill)
    elif hook == "PostToolUse" and tool in AGENT_TOOLS:
        if L.is_background_launch(data.get("tool_response")):
            ev = {"type": "agent_bg", "id": data.get("tool_use_id", "")}  # segue rodando
        else:
            ev = {"type": "agent_end", "id": data.get("tool_use_id", ""),
                  "desc": str(tin.get("description", ""))[:80]}
    elif hook == "UserPromptSubmit":
        raw = str(data.get("prompt", ""))
        if L.is_machine_prompt(raw):
            # relatório de subagente em segundo plano chegando: fecha o subagente mais antigo aberto
            ev = {"type": "agent_end", "id": "", "desc": "", "handback": True}
        else:
            ev = {"type": "human", "text": " ".join(raw.split())[:120]}
    elif hook == "Stop":
        ev = {"type": "waiting"}

    if ev:
        base.update(ev)
        L.emit_event(root, base)
    sys.exit(0)


if __name__ == "__main__":
    main()
