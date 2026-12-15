"""v2.0 — travas por feature, worktrees paralelas, perfis de modelo, autonomia e gates."""
import json
import subprocess
import sys
import time

from conftest import SCRIPTS, run_hook


def ctl(repo, *args, ok=True):
    p = subprocess.run([sys.executable, str(SCRIPTS / "sddctl.py"), "--project-dir", str(repo), *args],
                       capture_output=True, text=True)
    if ok:
        assert p.returncode == 0, p.stderr
    return p


def edit(repo, path="src/a.py"):
    return {"tool_name": "Edit", "cwd": str(repo), "tool_input": {"file_path": str(repo / path)}}


def test_lock_fica_no_dir_comum_do_git_e_nao_no_projeto(git_repo, git):
    git(git_repo, "checkout", "-q", "-b", "feat/a")
    ctl(git_repo, "lock", "acquire", "001-a", "--owner", "eu")
    assert (git_repo / ".git" / "sdd-locks" / "001-a.json").exists()
    assert not (git_repo / ".sdd").exists()
    assert "001-a" in ctl(git_repo, "status").stdout


def test_duas_features_em_paralelo_em_worktrees(git_repo, git, tmp_path):
    git(git_repo, "checkout", "-q", "-b", "feat/a")
    ctl(git_repo, "lock", "acquire", "001-a")
    wt = tmp_path / "wt-b"
    out = ctl(git_repo, "worktree", "002-b", "--branch", "feat/b", "--path", str(wt)).stdout.strip()
    assert out == str(wt)
    ctl(wt, "lock", "acquire", "002-b")
    # cada worktree edita livre na sua branch
    assert run_hook("sdd-lock.py", edit(git_repo))[0] == 0
    assert run_hook("sdd-lock.py", edit(wt))[0] == 0
    # as duas aparecem no status de qualquer uma
    st = json.loads(ctl(wt, "status", "--json").stdout)
    assert {lk["feature"] for lk in st} == {"001-a", "002-b"}


def test_trocar_de_branch_na_worktree_presa_bloqueia(git_repo, git):
    git(git_repo, "checkout", "-q", "-b", "feat/a")
    ctl(git_repo, "lock", "acquire", "001-a")
    git(git_repo, "checkout", "-q", "main")
    code, err = run_hook("sdd-lock.py", edit(git_repo))
    assert code == 2 and "001-a" in err and "worktree" in err


def test_segunda_feature_na_mesma_worktree_e_recusada(git_repo, git):
    git(git_repo, "checkout", "-q", "-b", "feat/a")
    ctl(git_repo, "lock", "acquire", "001-a")
    p = ctl(git_repo, "lock", "acquire", "002-b", "--branch", "feat/b", ok=False)
    assert p.returncode == 3 and "worktree" in p.stderr


def test_mesma_branch_para_duas_features_e_recusada(git_repo, git, tmp_path):
    git(git_repo, "checkout", "-q", "-b", "feat/a")
    ctl(git_repo, "lock", "acquire", "001-a")
    wt = tmp_path / "wt"
    ctl(git_repo, "worktree", "002-b", "--branch", "feat/b", "--path", str(wt))
    p = ctl(wt, "lock", "acquire", "002-b", "--branch", "feat/a", ok=False)
    assert p.returncode == 3 and "feat/a" in p.stderr


def test_max_parallel(git_repo, git, tmp_path):
    (git_repo / ".sdd").mkdir()
    (git_repo / ".sdd" / "config.json").write_text(json.dumps({"max_parallel": 1}))
    git(git_repo, "checkout", "-q", "-b", "feat/a")
    ctl(git_repo, "lock", "acquire", "001-a")
    wt = tmp_path / "wt"
    ctl(git_repo, "worktree", "002-b", "--branch", "feat/b", "--path", str(wt))
    (wt / ".sdd").mkdir(exist_ok=True)
    (wt / ".sdd" / "config.json").write_text(json.dumps({"max_parallel": 1}))
    p = ctl(wt, "lock", "acquire", "002-b", ok=False)
    assert p.returncode == 3 and "max_parallel" in p.stderr


def test_update_e_release(git_repo, git):
    git(git_repo, "checkout", "-q", "-b", "feat/a")
    ctl(git_repo, "lock", "acquire", "001-a", "--phase", "sdd-design")
    ctl(git_repo, "lock", "update", "001-a", "--phase", "sdd-delivery", "--task", "T2 de 4")
    st = json.loads(ctl(git_repo, "status", "--json").stdout)[0]
    assert (st["phase"], st["task"]) == ("sdd-delivery", "T2 de 4")
    assert "liberada" in ctl(git_repo, "lock", "release", "001-a").stdout
    assert "nenhuma" in ctl(git_repo, "status").stdout


def test_lock_legado_continua_valendo(git_repo):
    (git_repo / ".sdd").mkdir()
    (git_repo / ".sdd" / "lock").write_text(json.dumps(
        {"feature": "001-x", "branch": "feat/x", "owner": "t", "ts": time.time()}))
    assert run_hook("sdd-lock.py", edit(git_repo))[0] == 2
    st = json.loads(ctl(git_repo, "status", "--json").stdout)
    assert st[0]["legacy"] is True
    ctl(git_repo, "lock", "release", "001-x")
    assert run_hook("sdd-lock.py", edit(git_repo))[0] == 0


def test_require_sdd_enxerga_a_trava_v2(git_repo, git):
    (git_repo / ".sdd").mkdir()
    (git_repo / ".sdd" / "config.json").write_text(json.dumps({"require_sdd": True}))
    git(git_repo, "checkout", "-q", "-b", "feat/a")
    assert run_hook("sdd-guard.py", edit(git_repo))[0] == 2
    ctl(git_repo, "lock", "acquire", "001-a")
    assert run_hook("sdd-guard.py", edit(git_repo))[0] == 0


# ---- modelo por fase: perfis + override ------------------------------------------------------

def cfg(repo, **kw):
    (repo / ".sdd").mkdir(exist_ok=True)
    (repo / ".sdd" / "config.json").write_text(json.dumps(kw))


def test_sem_config_usa_o_equilibrado_inline(git_repo):
    assert ctl(git_repo, "model", "sdd-design").stdout.strip() == "opus inline (perfil equilibrado)"
    assert ctl(git_repo, "model", "delivery").stdout.startswith("sonnet inline")


def test_perfil_economico_delega(git_repo):
    cfg(git_repo, model_profile="economico")
    assert ctl(git_repo, "model", "design").stdout.strip() == "sonnet delegate (perfil economico)"
    assert ctl(git_repo, "model", "delivery").stdout.startswith("sonnet inline")


def test_override_por_fase_vence_o_perfil(git_repo):
    cfg(git_repo, model_profile="economico", models={"design": "opus"})
    assert ctl(git_repo, "model", "design").stdout.strip() == "opus inline (override)"
    assert ctl(git_repo, "model", "requirements").stdout.startswith("sonnet delegate")


def test_perfil_desconhecido_cai_no_equilibrado(git_repo):
    cfg(git_repo, model_profile="turbo")
    assert ctl(git_repo, "model", "design").stdout.strip() == "opus inline (perfil equilibrado)"


def test_perfis_cobrem_todas_as_skills():
    from conftest import ROOT
    sys.path.insert(0, str(ROOT / "sdd" / "hooks"))
    import _sddlib as L
    phases = {p.name.removeprefix("sdd-") for p in (ROOT / "skills").iterdir() if p.is_dir()}
    for name, table in L.MODEL_PROFILES.items():
        assert set(table) == phases, name
    # equilibrado == frontmatter de cada skill
    for p in (ROOT / "skills").iterdir():
        fm = (p / "SKILL.md").read_text().split("model:")[1].split("\n")[0].strip()
        assert L.MODEL_PROFILES["equilibrado"][p.name.removeprefix("sdd-")] == fm, p.name


# ---- autonomia e gates -----------------------------------------------------------------------

def test_autonomia_padrao(git_repo):
    assert ctl(git_repo, "autonomy").stdout.strip() == "task"
    assert ctl(git_repo, "autonomy", "quick").stdout.strip() == "acceptance"
    cfg(git_repo, autonomy="phase")
    assert ctl(git_repo, "autonomy").stdout.strip() == "phase"


def test_gates_por_fase(git_repo):
    g = git_repo / ".sdd" / "gates"
    g.mkdir(parents=True)
    (g / "seguranca.md").write_text("---\nname: Segurança (P7)\nphases: [acceptance, quick]\n---\n- [ ] x\n")
    (g / "perf.md").write_text("---\nphases: [design]\nblocking: false\n---\n- [ ] y\n")
    (g / "sempre.md").write_text("- [ ] sem frontmatter vale em toda fase\n")
    acc = json.loads(ctl(git_repo, "gates", "sdd-acceptance", "--json").stdout)
    assert [x["name"] for x in acc] == ["Segurança (P7)", "sempre"]
    des = json.loads(ctl(git_repo, "gates", "design", "--json").stdout)
    assert {x["name"]: x["blocking"] for x in des} == {"perf": False, "sempre": True}
    (g / "sempre.md").unlink()
    assert "nenhum gate" in ctl(git_repo, "gates", "backlog").stdout


def test_set_grava_perfil_e_override(git_repo):
    ctl(git_repo, "set", "model_profile", "economico")
    ctl(git_repo, "set", "models.delivery", "opus")
    data = json.loads((git_repo / ".sdd" / "config.json").read_text())
    assert data == {"model_profile": "economico", "models": {"delivery": "opus"}}
    out = ctl(git_repo, "models").stdout
    assert "perfil: economico" in out and "delivery      opus    override" in out
    ctl(git_repo, "set", "models.delivery", "--unset")
    assert json.loads((git_repo / ".sdd" / "config.json").read_text())["models"] == {}


def test_set_recusa_valor_invalido(git_repo):
    assert ctl(git_repo, "set", "model_profile", "turbo", ok=False).returncode == 2
    assert ctl(git_repo, "set", "models.inexistente", "opus", ok=False).returncode == 2
    assert ctl(git_repo, "set", "chave_inventada", "1", ok=False).returncode == 2


def test_set_converte_tipos(git_repo):
    ctl(git_repo, "set", "merge_guard", "true")
    ctl(git_repo, "set", "max_parallel", "3")
    data = json.loads((git_repo / ".sdd" / "config.json").read_text())
    assert data["merge_guard"] is True and data["max_parallel"] == 3
