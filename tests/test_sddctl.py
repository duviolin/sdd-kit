"""Testes do sdd/scripts/sddctl.py."""
import json
import subprocess
import sys

from conftest import SCRIPTS


def ctl(repo, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / "sddctl.py"), "--project-dir", str(repo), *args],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout.strip()


def mkspec(repo, name):
    d = repo / "specs" / name
    d.mkdir(parents=True)
    (d / "requirements.md").write_text("x")


def test_next_id_comeca_em_001(git_repo):
    assert ctl(git_repo, "next-id", "Nova Tela de Login!") == "001-nova-tela-de-login"


def test_next_id_usa_o_maior_da_arvore(git_repo):
    mkspec(git_repo, "001-a")
    mkspec(git_repo, "007-b")
    assert ctl(git_repo, "next-id", "c") == "008-c"


def test_next_id_enxerga_numeros_de_outras_branches(git_repo, git):
    # o caso do Clave: duas branches pegando o mesmo número
    git(git_repo, "checkout", "-q", "-b", "feat/outra")
    mkspec(git_repo, "065-outra")
    git(git_repo, "add", ".")
    git(git_repo, "commit", "-q", "-m", "spec 065")
    git(git_repo, "checkout", "-q", "main")
    assert not (git_repo / "specs").exists()
    assert ctl(git_repo, "next-id", "minha") == "066-minha"


def test_next_id_por_data(git_repo):
    (git_repo / ".sdd").mkdir()
    (git_repo / ".sdd" / "config.json").write_text(json.dumps({"numbering": "date"}))
    out = ctl(git_repo, "next-id", "x")
    assert out.endswith("-x") and len(out.split("-")[0]) == 8


def test_init_cria_config_e_gitignore(git_repo):
    ctl(git_repo, "init")
    cfg = json.loads((git_repo / ".sdd" / "config.json").read_text())
    assert cfg["require_sdd"] is False and cfg["numbering"] == "seq"
    assert ".sdd/lock" in (git_repo / ".gitignore").read_text()
    ctl(git_repo, "init")  # idempotente
    assert (git_repo / ".gitignore").read_text().splitlines().count(".sdd/lock") == 1


def test_config_le_chave(git_repo):
    (git_repo / ".sdd").mkdir()
    (git_repo / ".sdd" / "config.json").write_text(json.dumps({"merge_guard": True}))
    assert ctl(git_repo, "config", "merge_guard") == "true"
    assert ctl(git_repo, "config", "require_sdd") == "false"


def test_log_acrescenta_no_history(git_repo):
    ctl(git_repo, "log", "001-x", "sdd-delivery", "T1", "done", "--when", "2026-12-15 10:00")
    ctl(git_repo, "log", "001-x", "sdd-acceptance", "aprovado | sem ressalvas")
    text = (git_repo / "specs" / "HISTORY.md").read_text()
    assert "| 2026-12-15 10:00 | 001-x | sdd-delivery | T1 done |" in text
    assert "aprovado \\| sem ressalvas" in text
    assert text.index("T1 done") < text.index("aprovado")


STATE = """# STATE — p

## Em execução (LOCK)

- **Status:**     free

## Histórico

| Quando             | Feature   | Etapa            | Evento |
|--------------------|-----------|------------------|--------|
| 2026-01-01 10:00 | 001-a | sdd-requirements | iniciado |
| 2026-01-02 10:00 | 001-a | sdd-acceptance | aprovado |
"""


def test_compact_state_move_o_historico(git_repo):
    (git_repo / "state.md").write_text(STATE)
    out = ctl(git_repo, "compact-state")
    assert "2 linha(s)" in out
    state = (git_repo / "state.md").read_text()
    assert "2026-01-01" not in state and "specs/HISTORY.md" in state
    assert "**Status:**     free" in state
    hist = (git_repo / "specs" / "HISTORY.md").read_text()
    assert "| 2026-01-01 10:00 | 001-a | sdd-requirements | iniciado |" in hist
    # rodar de novo não duplica
    ctl(git_repo, "compact-state")
    assert (git_repo / "specs" / "HISTORY.md").read_text().count("iniciado") == 1


def test_trava_na_main_sem_branch_explicita_e_recusada(git_repo):
    ctl = [sys.executable, str(SCRIPTS / "sddctl.py"), "--project-dir", str(git_repo)]
    p = subprocess.run(ctl + ["lock", "acquire", "005-x"], capture_output=True, text=True)
    assert p.returncode == 2 and "--branch" in p.stderr
    p = subprocess.run(ctl + ["lock", "acquire", "005-x", "--branch", "feat/005-x"],
                       capture_output=True, text=True)
    assert p.returncode == 0
