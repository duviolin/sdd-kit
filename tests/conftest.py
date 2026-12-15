"""Fixtures compartilhadas pelos testes do sdd-kit."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "sdd" / "hooks"
SCRIPTS = ROOT / "sdd" / "scripts"
REPORT = ROOT / "sdd" / "report"


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True)


@pytest.fixture
def git_repo(tmp_path):
    """Repo git vazio com um commit inicial na branch `main`."""
    repo = tmp_path / "proj"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "t@example.com")
    _git(repo, "config", "user.name", "teste")
    _git(repo, "config", "commit.gpgsign", "false")
    (repo / "README.md").write_text("x\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "init")
    return repo


@pytest.fixture
def git():
    return _git


def run_hook(script, payload, env=None):
    """Roda um hook PreToolUse/UserPromptSubmit com o JSON no stdin. Devolve (exit, stderr)."""
    full_env = dict(os.environ)
    full_env.pop("CLAUDE_PROJECT_DIR", None)
    if env:
        full_env.update(env)
    p = subprocess.run(
        [sys.executable, str(HOOKS / script)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=full_env,
    )
    return p.returncode, p.stderr
