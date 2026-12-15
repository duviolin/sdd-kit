"""Testes do hook sdd-lock (PreToolUse)."""
import json
import time

from conftest import run_hook


def write_lock(repo, branch, ts=None, feature="001-x"):
    (repo / ".sdd").mkdir(exist_ok=True)
    (repo / ".sdd" / "lock").write_text(json.dumps({
        "feature": feature, "branch": branch, "owner": "teste",
        "ts": time.time() if ts is None else ts,
    }))


def edit(repo, path="src/app.py", tool="Edit"):
    return {"tool_name": tool, "cwd": str(repo), "tool_input": {"file_path": str(repo / path)}}


def test_sem_lock_permite(git_repo):
    code, _ = run_hook("sdd-lock.py", edit(git_repo))
    assert code == 0


def test_lock_na_mesma_branch_permite(git_repo):
    write_lock(git_repo, "main")
    code, _ = run_hook("sdd-lock.py", edit(git_repo))
    assert code == 0


def test_lock_de_outra_branch_bloqueia(git_repo):
    write_lock(git_repo, "feat/outra")
    code, err = run_hook("sdd-lock.py", edit(git_repo))
    assert code == 2
    assert "feat/outra" in err and "001-x" in err


def test_todas_as_ferramentas_de_escrita_sao_cobertas(git_repo):
    write_lock(git_repo, "feat/outra")
    for tool in ("Edit", "Write", "MultiEdit"):
        assert run_hook("sdd-lock.py", edit(git_repo, tool=tool))[0] == 2
    nb = {"tool_name": "NotebookEdit", "cwd": str(git_repo),
          "tool_input": {"notebook_path": str(git_repo / "n.ipynb")}}
    assert run_hook("sdd-lock.py", nb)[0] == 2


def test_ferramenta_de_leitura_nunca_bloqueia(git_repo):
    write_lock(git_repo, "feat/outra")
    payload = {"tool_name": "Read", "cwd": str(git_repo), "tool_input": {"file_path": "x"}}
    assert run_hook("sdd-lock.py", payload)[0] == 0


def test_state_md_e_pasta_sdd_seguem_liberados(git_repo):
    write_lock(git_repo, "feat/outra")
    assert run_hook("sdd-lock.py", edit(git_repo, "state.md"))[0] == 0
    assert run_hook("sdd-lock.py", edit(git_repo, ".sdd/lock"))[0] == 0


def test_lock_expirado_permite_com_aviso(git_repo):
    write_lock(git_repo, "feat/outra", ts=time.time() - 9 * 3600)
    code, err = run_hook("sdd-lock.py", edit(git_repo))
    assert code == 0
    assert "expirado" in err


def test_lock_corrompido_nao_bloqueia(git_repo):
    (git_repo / ".sdd").mkdir()
    (git_repo / ".sdd" / "lock").write_text("{nao é json")
    assert run_hook("sdd-lock.py", edit(git_repo))[0] == 0


def test_stdin_invalido_nao_bloqueia():
    import subprocess, sys
    from conftest import HOOKS
    p = subprocess.run([sys.executable, str(HOOKS / "sdd-lock.py")], input="lixo",
                       capture_output=True, text=True)
    assert p.returncode == 0


def test_fora_de_repo_git_com_lock_bloqueia(tmp_path):
    # sem git não dá pra provar a branch: o lock vale (fail-closed para código).
    (tmp_path / ".sdd").mkdir()
    (tmp_path / ".sdd" / "lock").write_text(json.dumps(
        {"feature": "001-x", "branch": "feat/x", "owner": "t", "ts": time.time()}))
    payload = {"tool_name": "Write", "cwd": str(tmp_path),
               "tool_input": {"file_path": str(tmp_path / "a.py")}}
    code, err = run_hook("sdd-lock.py", payload)
    assert code == 2 and "sem git" in err


# ---- v1.4: Bash que grava também passa pela trava -----------------------------------------

def bash(repo, cmd):
    return {"tool_name": "Bash", "cwd": str(repo), "tool_input": {"command": cmd}}


def test_bash_que_grava_e_bloqueado_fora_da_branch_dona(git_repo):
    write_lock(git_repo, "feat/outra")
    for cmd in ("git commit -m x", "sed -i 's/a/b/' src/a.py", "echo x > src/a.py",
                "cat a | tee out.log", "rm -rf build", "git push origin HEAD",
                "ls && mv a.py b.py"):
        code, err = run_hook("sdd-lock.py", bash(git_repo, cmd))
        assert code == 2, cmd
        assert "Bash" in err


def test_bash_de_leitura_e_de_troca_de_branch_passa(git_repo):
    write_lock(git_repo, "feat/outra")
    for cmd in ("git status", "ls -la > /dev/null 2>&1", "grep -n 'a>b' f",
                "git checkout feat/outra", "git switch feat/outra", "python3 -m pytest -q",
                "echo ok >> .sdd/notas", "sed -i 's/x/y/' state.md"):
        assert run_hook("sdd-lock.py", bash(git_repo, cmd))[0] == 0, cmd


def test_bash_na_branch_dona_passa(git_repo):
    write_lock(git_repo, "main")
    assert run_hook("sdd-lock.py", bash(git_repo, "git commit -m x"))[0] == 0


def test_lock_e_achado_a_partir_de_subpasta(git_repo):
    write_lock(git_repo, "feat/outra")
    (git_repo / "src").mkdir()
    payload = {"tool_name": "Edit", "cwd": str(git_repo / "src"),
               "tool_input": {"file_path": str(git_repo / "src" / "a.py")}}
    assert run_hook("sdd-lock.py", payload)[0] == 2
