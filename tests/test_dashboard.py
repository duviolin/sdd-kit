"""Painel ao vivo: hook de eventos, estado servido pelo sddctl e a página."""
import json
import subprocess
import sys
import time
import urllib.request

from conftest import ROOT, SCRIPTS, run_hook


def events(repo):
    p = repo / ".sdd" / "events.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def test_nao_grava_em_projeto_sem_sdd(git_repo):
    run_hook("sdd-events.py", {"hook_event_name": "UserPromptSubmit", "cwd": str(git_repo), "prompt": "oi"})
    assert not (git_repo / ".sdd").exists()


def test_grava_fase_subagente_humano_e_espera(git_repo):
    (git_repo / ".sdd").mkdir()
    base = {"cwd": str(git_repo), "session_id": "abcdef123456"}
    hooks = [
        {"hook_event_name": "PreToolUse", "tool_name": "Skill", "tool_input": {"skill": "sdd-kit:sdd-design"}},
        {"hook_event_name": "PreToolUse", "tool_name": "Skill", "tool_input": {"skill": "outra-coisa"}},
        {"hook_event_name": "PreToolUse", "tool_name": "Agent", "tool_use_id": "t1",
         "tool_input": {"description": "T2 [P]", "subagent_type": "general-purpose", "model": "sonnet"}},
        {"hook_event_name": "PostToolUse", "tool_name": "Agent", "tool_use_id": "t1",
         "tool_input": {"description": "T2 [P]"}},
        {"hook_event_name": "UserPromptSubmit", "prompt": "aprovado,\n segue"},
        {"hook_event_name": "Stop"},
    ]
    for h in hooks:
        assert run_hook("sdd-events.py", {**base, **h})[0] == 0
    ev = events(git_repo)
    assert [e["type"] for e in ev] == ["phase", "agent_start", "agent_end", "human", "waiting"]
    assert ev[0]["phase"] == "sdd-design" and ev[0]["model"] == "opus"
    assert ev[1]["model"] == "sonnet" and ev[1]["id"] == "t1"
    assert ev[3]["text"] == "aprovado, segue"
    assert ev[0]["session"] == "abcdef12"


def test_events_false_desliga(git_repo):
    (git_repo / ".sdd").mkdir()
    (git_repo / ".sdd" / "config.json").write_text(json.dumps({"events": False}))
    run_hook("sdd-events.py", {"hook_event_name": "Stop", "cwd": str(git_repo)})
    assert events(git_repo) == []


def test_sddctl_log_e_lock_viram_eventos(git_repo, git):
    git(git_repo, "checkout", "-q", "-b", "feat/a")
    (git_repo / ".sdd").mkdir()
    ctl = [sys.executable, str(SCRIPTS / "sddctl.py"), "--project-dir", str(git_repo)]
    subprocess.run(ctl + ["lock", "acquire", "001-a"], check=True, capture_output=True)
    subprocess.run(ctl + ["log", "001-a", "sdd-delivery", "T1", "done"], check=True, capture_output=True)
    ev = events(git_repo)
    assert ev[0]["type"] == "lock" and ev[0]["action"] == "acquire"
    assert ev[1] == {**ev[1], "type": "log", "feature": "001-a", "text": "T1 done"}


def test_servidor_entrega_pagina_e_estado(git_repo, git):
    git(git_repo, "checkout", "-q", "-b", "feat/a")
    (git_repo / ".sdd").mkdir()
    ctl = [sys.executable, str(SCRIPTS / "sddctl.py"), "--project-dir", str(git_repo)]
    subprocess.run(ctl + ["lock", "acquire", "001-a", "--phase", "sdd-design"], check=True, capture_output=True)
    srv = subprocess.Popen(ctl + ["dashboard", "--port", "0", "--no-cost"], stdout=subprocess.PIPE, text=True)
    try:
        url = srv.stdout.readline().split(" em ")[1].split()[0]
        html = urllib.request.urlopen(url, timeout=5).read().decode()
        assert "painel ao vivo" in html
        state = json.loads(urllib.request.urlopen(url + "api/state", timeout=5).read())
        assert state["branch"] == "feat/a"
        assert state["locks"][0]["feature"] == "001-a"
        assert state["config"]["models"]["design"]["model"] == "opus"
        assert state["events"][0]["type"] == "lock"
    finally:
        srv.terminate()
        srv.wait(5)


def test_copia_publica_do_painel_esta_em_dia():
    a = (ROOT / "sdd" / "dashboard" / "index.html").read_text()
    b = (ROOT / "docs" / "painel.html").read_text()
    assert a == b, "rode: cp sdd/dashboard/index.html docs/painel.html"


def test_resumo_de_uso_mostra_modelos_que_rodaram_por_fase():
    sys.path.insert(0, str(SCRIPTS))
    import importlib
    ctl = importlib.import_module("sddctl")
    t = {"input": 10, "output": 5, "thinking": 0, "cache_read": 100, "cache_write_5m": 0, "cache_write_1h": 0}
    data = {"totals": {"cost_usd": 1.5, "tokens": t}, "pricing": {"fx_to_brl": 5.2},
            "branches": {
                "fix/a": {"by_phase": {"quick": {"cost_usd": 1.0, "tokens": t, "models": {"claude-opus-5-5": 1.0}}},
                          "by_model": {"claude-opus-5-5": {"cost_usd": 1.0, "tokens": t}}},
                "feat/b": {"by_phase": {"quick": {"cost_usd": 0.5, "tokens": t, "models": {"claude-sonnet-5": 0.5}}},
                           "by_model": {"claude-sonnet-5": {"cost_usd": 0.5, "tokens": t}}}}}
    s = ctl.summarize_usage(data)
    assert s["tokens"] == 115
    assert s["by_phase"]["quick"]["usd"] == 1.5
    assert s["by_phase"]["quick"]["models"] == {"claude-opus-5-5": 1.0, "claude-sonnet-5": 0.5}
    assert s["by_model"]["claude-sonnet-5"]["tokens"] == 115


def test_subagente_em_segundo_plano_so_termina_no_relatorio(git_repo):
    (git_repo / ".sdd").mkdir()
    base = {"cwd": str(git_repo), "tool_name": "Agent", "tool_use_id": "t9",
            "tool_input": {"description": "quick", "model": "sonnet"}}
    run_hook("sdd-events.py", {**base, "hook_event_name": "PreToolUse"})
    run_hook("sdd-events.py", {**base, "hook_event_name": "PostToolUse",
                                "tool_response": {"status": "async_launched", "agentId": "a7af"}})
    run_hook("sdd-events.py", {"hook_event_name": "UserPromptSubmit", "cwd": str(git_repo),
                                "prompt": '<agent-message from="a7af"> [Subagent hand-back] ok'})
    ev = events(git_repo)
    assert [e["type"] for e in ev] == ["agent_start", "agent_bg", "agent_end"]
    assert ev[2]["handback"] is True
    assert not any(e["type"] == "human" for e in ev)


def test_skill_carregada_recebe_lembrete_de_modelo_e_autonomia(git_repo):
    (git_repo / ".sdd").mkdir()
    (git_repo / ".sdd" / "config.json").write_text(json.dumps({"model_profile": "economico",
                                                               "autonomy": "phase"}))
    import subprocess
    def post(skill):
        p = subprocess.run([sys.executable, str(ROOT / "sdd" / "hooks" / "sdd-events.py")],
                           input=json.dumps({"hook_event_name": "PostToolUse", "tool_name": "Skill",
                                             "cwd": str(git_repo), "tool_input": {"skill": skill}}),
                           capture_output=True, text=True)
        assert p.returncode == 0
        return json.loads(p.stdout)["hookSpecificOutput"]["additionalContext"] if p.stdout.strip() else ""
    ctx = post("sdd-kit:sdd-backlog")
    assert "haiku" in ctx and "OBRIGATÓRIO" in ctx and 'model: "haiku"' in ctx
    ctx = post("sdd-delivery")
    assert "sonnet" in ctx and "posso seguir" in ctx
    assert post("sdd-state") == ""
    assert events(git_repo) == []  # lembrete não vira evento


def test_segue_com_feature_ativa_recebe_lembrete_de_autonomia(git_repo, git):
    # no teste real, "segue" no delivery não recarrega a skill e o modelo ignorava autonomy=phase
    git(git_repo, "checkout", "-q", "-b", "feat/a")
    (git_repo / ".sdd").mkdir()
    (git_repo / ".sdd" / "config.json").write_text(json.dumps({"autonomy": "phase",
                                                               "model_profile": "economico"}))
    ctl = [sys.executable, str(SCRIPTS / "sddctl.py"), "--project-dir", str(git_repo)]
    subprocess.run(ctl + ["lock", "acquire", "001-a", "--phase", "sdd-delivery"], check=True, capture_output=True)
    p = subprocess.run([sys.executable, str(ROOT / "sdd" / "hooks" / "sdd-prompt.py")],
                       input=json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(git_repo),
                                         "prompt": "segue"}), capture_output=True, text=True)
    assert p.returncode == 0
    assert "sdd-delivery" in p.stdout and "TODAS as tasks" in p.stdout and "sonnet" in p.stdout
    # relatório de subagente não recebe lembrete
    p = subprocess.run([sys.executable, str(ROOT / "sdd" / "hooks" / "sdd-prompt.py")],
                       input=json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(git_repo),
                                         "prompt": "<agent-message from=x> ok"}), capture_output=True, text=True)
    assert p.stdout == ""
    # sem feature ativa: silêncio
    subprocess.run(ctl + ["lock", "release", "001-a"], check=True, capture_output=True)
    p = subprocess.run([sys.executable, str(ROOT / "sdd" / "hooks" / "sdd-prompt.py")],
                       input=json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(git_repo),
                                         "prompt": "segue"}), capture_output=True, text=True)
    assert p.stdout == ""
