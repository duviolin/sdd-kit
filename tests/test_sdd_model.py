"""Garantia da troca de modelo por fase (sdd-model.py)."""
import json
import subprocess
import sys

from conftest import HOOKS, SCRIPTS


def _hook(payload):
    p = subprocess.run([sys.executable, str(HOOKS / "sdd-model.py")], input=json.dumps(payload),
                       capture_output=True, text=True)
    assert p.returncode == 0
    return json.loads(p.stdout)["hookSpecificOutput"] if p.stdout.strip() else None


def _setup(repo, git, cfg, phase="sdd-analyze"):
    git(repo, "checkout", "-q", "-b", "feat/a")
    (repo / ".sdd").mkdir(exist_ok=True)
    (repo / ".sdd" / "config.json").write_text(json.dumps(cfg))
    subprocess.run([sys.executable, str(SCRIPTS / "sddctl.py"), "--project-dir", str(repo),
                    "lock", "acquire", "001-a", "--phase", phase], check=True, capture_output=True, text=True)


def _transcript(tmp_path, model):
    t = tmp_path / "t.jsonl"
    t.write_text(json.dumps({"type": "user", "message": {"content": "oi"}}) + "\n" +
                 json.dumps({"type": "assistant", "message": {"model": model, "content": []}}) + "\n")
    return str(t)


def _call(repo, tool, tin, transcript, **extra):
    d = {"hook_event_name": "PreToolUse", "cwd": str(repo), "session_id": "s1",
         "transcript_path": transcript, "tool_name": tool, "tool_input": tin}
    d.update(extra)
    return _hook(d)


def test_sessao_sonnet_em_fase_haiku_nao_faz_inline(git_repo, git, tmp_path):
    _setup(git_repo, git, {"model_profile": "economico"})
    tr = _transcript(tmp_path, "claude-sonnet-5-5")
    out = _call(git_repo, "Read", {"file_path": str(git_repo / "specs/001-a/tasks.md")}, tr)
    assert out["permissionDecision"] == "deny" and "haiku" in out["permissionDecisionReason"]
    assert _call(git_repo, "Edit", {"file_path": str(git_repo / "app.py")}, tr)["permissionDecision"] == "deny"
    assert _call(git_repo, "Bash", {"command": "pytest -q"}, tr)["permissionDecision"] == "deny"
    # subagente sem model herda sonnet: negado; com model haiku: passa
    assert _call(git_repo, "Agent", {"prompt": "x"}, tr)["permissionDecision"] == "deny"
    assert _call(git_repo, "Agent", {"prompt": "x", "model": "haiku"}, tr) is None
    # o próprio kit, git e arquivos de gestão continuam livres
    assert _call(git_repo, "Bash", {"command": "python3 /p/sdd/scripts/sddctl.py model analyze"}, tr) is None
    assert _call(git_repo, "Bash", {"command": "git status && git log -1"}, tr) is None
    assert _call(git_repo, "Read", {"file_path": str(git_repo / "state.md")}, tr) is None
    assert _call(git_repo, "Read", {"file_path": "/fora/do/projeto/SKILL.md"}, tr) is None


def test_dentro_do_subagente_tudo_passa(git_repo, git, tmp_path):
    _setup(git_repo, git, {"model_profile": "economico"})
    tr = _transcript(tmp_path, "claude-sonnet-5-5")
    assert _call(git_repo, "Edit", {"file_path": str(git_repo / "app.py")}, tr, agent_id="a1") is None


def test_modelo_certo_warn_off_e_sem_feature(git_repo, git, tmp_path):
    _setup(git_repo, git, {"model_profile": "economico"})
    assert _call(git_repo, "Edit", {"file_path": str(git_repo / "a.py")},
                 _transcript(tmp_path, "claude-haiku-5-5")) is None
    tr = _transcript(tmp_path, "claude-opus-5-5")
    (git_repo / ".sdd" / "config.json").write_text(json.dumps({"model_profile": "economico",
                                                               "model_enforce": "warn"}))
    assert "additionalContext" in _call(git_repo, "Edit", {"file_path": str(git_repo / "a.py")}, tr)
    (git_repo / ".sdd" / "config.json").write_text(json.dumps({"model_profile": "economico",
                                                               "model_enforce": "off"}))
    assert _call(git_repo, "Edit", {"file_path": str(git_repo / "a.py")}, tr) is None
    git(git_repo, "checkout", "-q", "main")  # sem feature ativa nesta branch
    (git_repo / ".sdd" / "config.json").write_text(json.dumps({"model_profile": "economico"}))
    assert _call(git_repo, "Edit", {"file_path": str(git_repo / "a.py")}, tr) is None


def test_troca_de_modelo_da_sessao_vale_mais_que_o_transcript(git_repo, git, tmp_path):
    _setup(git_repo, git, {"model_profile": "economico"})
    tr = _transcript(tmp_path, "claude-sonnet-5-5")
    _hook({"hook_event_name": "PostModelSwitch", "cwd": str(git_repo), "session_id": "s1",
           "from_model": "claude-sonnet-5-5", "to_model": "claude-haiku-5-5"})
    assert _call(git_repo, "Edit", {"file_path": str(git_repo / "a.py")}, tr) is None


def test_chamar_a_skill_atualiza_a_fase_da_trava(git_repo, git, tmp_path):
    _setup(git_repo, git, {"model_profile": "economico"}, phase="sdd-design")
    tr = _transcript(tmp_path, "claude-sonnet-5-5")
    assert _call(git_repo, "Read", {"file_path": str(git_repo / "a.py")}, tr) is None  # design = sonnet
    subprocess.run([sys.executable, str(HOOKS / "sdd-events.py")], input=json.dumps(
        {"hook_event_name": "PreToolUse", "cwd": str(git_repo), "tool_name": "Skill",
         "tool_input": {"skill": "sdd-kit:sdd-analyze"}}), check=True, capture_output=True, text=True)
    assert _call(git_repo, "Read", {"file_path": str(git_repo / "a.py")}, tr)["permissionDecision"] == "deny"
    # sdd-state não muda a fase da feature
    subprocess.run([sys.executable, str(HOOKS / "sdd-events.py")], input=json.dumps(
        {"hook_event_name": "PreToolUse", "cwd": str(git_repo), "tool_name": "Skill",
         "tool_input": {"skill": "sdd-state"}}), check=True, capture_output=True, text=True)
    assert _call(git_repo, "Read", {"file_path": str(git_repo / "a.py")}, tr)["permissionDecision"] == "deny"
