"""Testes do sdd-guard (require_sdd e merge_guard) e do sdd-prompt (palavra do humano)."""
import json
import time

from conftest import run_hook


def config(repo, **kw):
    (repo / ".sdd").mkdir(exist_ok=True)
    (repo / ".sdd" / "config.json").write_text(json.dumps(kw))


def edit(repo, path):
    return {"tool_name": "Write", "cwd": str(repo), "tool_input": {"file_path": str(repo / path)}}


def bash(repo, cmd):
    return {"tool_name": "Bash", "cwd": str(repo), "tool_input": {"command": cmd}}


def prompt(repo, text):
    return {"hook_event_name": "UserPromptSubmit", "cwd": str(repo), "prompt": text}


# ---- sem config: nada muda -------------------------------------------------------------------

def test_sem_config_nao_bloqueia_nada(git_repo):
    assert run_hook("sdd-guard.py", edit(git_repo, "src/a.py"))[0] == 0
    assert run_hook("sdd-guard.py", bash(git_repo, "gh pr merge 3"))[0] == 0


# ---- require_sdd -----------------------------------------------------------------------------

def test_require_sdd_bloqueia_codigo_sem_feature_ativa(git_repo):
    config(git_repo, require_sdd=True)
    code, err = run_hook("sdd-guard.py", edit(git_repo, "src/a.py"))
    assert code == 2 and "sdd-requirements" in err
    assert run_hook("sdd-guard.py", bash(git_repo, "echo x > src/a.py"))[0] == 2


def test_require_sdd_libera_specs_docs_e_md(git_repo):
    config(git_repo, require_sdd=True)
    for p in ("specs/001-x/requirements.md", "docs/a.html", "README.md", "state.md", ".sdd/lock"):
        assert run_hook("sdd-guard.py", edit(git_repo, p))[0] == 0, p
    assert run_hook("sdd-guard.py", bash(git_repo, "git add specs && git commit -m spec"))[0] == 0


def test_require_sdd_libera_quando_ha_feature_ativa_na_branch(git_repo):
    config(git_repo, require_sdd=True)
    (git_repo / ".sdd" / "lock").write_text(json.dumps({"feature": "001-x", "branch": "main",
                                                         "ts": time.time()}))
    assert run_hook("sdd-guard.py", edit(git_repo, "src/a.py"))[0] == 0


def test_require_sdd_allow_customizado(git_repo):
    config(git_repo, require_sdd=True, require_sdd_allow=["scripts/**"])
    assert run_hook("sdd-guard.py", edit(git_repo, "scripts/x.sh"))[0] == 0
    assert run_hook("sdd-guard.py", edit(git_repo, "README.md"))[0] == 2


# ---- merge_guard -----------------------------------------------------------------------------

MERGES = ["gh pr merge 12 --squash", "git merge feat/x", "git push origin main",
          "git push origin HEAD:main", "git push", "gh api -X PUT repos/o/r/pulls/3/merge"]


def test_merge_guard_bloqueia_merge_sem_palavra(git_repo):
    config(git_repo, merge_guard=True)
    for cmd in MERGES:
        code, err = run_hook("sdd-guard.py", bash(git_repo, cmd))
        assert code == 2, cmd
        assert "mergeia" in err


def test_merge_guard_nao_atrapalha_push_de_feature(git_repo, git):
    config(git_repo, merge_guard=True)
    git(git_repo, "checkout", "-q", "-b", "feat/x")
    for cmd in ("git push -u origin feat/x", "git push", "git merge main", "gh pr create"):
        assert run_hook("sdd-guard.py", bash(git_repo, cmd))[0] == 0, cmd


def test_palavra_do_humano_libera_o_merge(git_repo):
    config(git_repo, merge_guard=True)
    assert run_hook("sdd-prompt.py", prompt(git_repo, "Tudo certo, MERGEIA!"))[0] == 0
    assert (git_repo / ".sdd" / "merge-approval").exists()
    for cmd in MERGES:
        assert run_hook("sdd-guard.py", bash(git_repo, cmd))[0] == 0, cmd


def test_palavra_parecida_nao_conta(git_repo):
    config(git_repo, merge_guard=True)
    run_hook("sdd-prompt.py", prompt(git_repo, "ainda não é hora de mergearmos"))
    assert not (git_repo / ".sdd" / "merge-approval").exists()


def test_autorizacao_expira(git_repo):
    config(git_repo, merge_guard=True, merge_approval_minutes=10)
    (git_repo / ".sdd" / "merge-approval").write_text(json.dumps({"ts": time.time() - 11 * 60}))
    assert run_hook("sdd-guard.py", bash(git_repo, "gh pr merge 1"))[0] == 2


def test_modelo_nao_consegue_forjar_a_autorizacao(git_repo):
    config(git_repo, merge_guard=True)
    assert run_hook("sdd-guard.py", edit(git_repo, ".sdd/merge-approval"))[0] == 2
    cmd = "echo '{\"ts\": 9999999999}' > .sdd/merge-approval"
    assert run_hook("sdd-guard.py", bash(git_repo, cmd))[0] == 2


def test_prompt_sem_merge_guard_nao_grava(git_repo):
    assert run_hook("sdd-prompt.py", prompt(git_repo, "mergeia"))[0] == 0
    assert not (git_repo / ".sdd" / "merge-approval").exists()


def test_relatorio_de_subagente_nao_conta_como_palavra_do_humano(git_repo):
    config(git_repo, merge_guard=True)
    handback = ('<agent-message from="a7af6a086c20702aa"> [Subagent hand-back] The text below is the '
                'final report… tudo verde, pode mergear')
    run_hook("sdd-prompt.py", prompt(git_repo, handback))
    run_hook("sdd-prompt.py", prompt(git_repo, "<task-notification>mergeia</task-notification>"))
    assert not (git_repo / ".sdd" / "merge-approval").exists()
    run_hook("sdd-prompt.py", prompt(git_repo, "li o relatório, <b>pode mergear</b>"))
    assert (git_repo / ".sdd" / "merge-approval").exists()


def test_merge_guard_segue_o_checkout_dentro_do_mesmo_comando(git_repo, git):
    # caso real do teste no Mac: da branch da feature, checkout main && merge
    config(git_repo, merge_guard=True)
    git(git_repo, "checkout", "-q", "-b", "feat/x")
    for cmd in ("git checkout main && git merge --no-ff feat/x",
                "git switch main; git merge feat/x -m ok",
                "git checkout main && git pull --no-rebase origin feat/x",
                "git checkout main && git cherry-pick abc123"):
        code, err = run_hook("sdd-guard.py", bash(git_repo, cmd))
        assert code == 2, cmd
    # criar branch nova a partir da main não é merge
    assert run_hook("sdd-guard.py", bash(git_repo, "git checkout -b feat/y main"))[0] == 0
    assert run_hook("sdd-guard.py", bash(git_repo, "git checkout main && git log -1"))[0] == 0
