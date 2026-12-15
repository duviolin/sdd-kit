"""Valida a estrutura do plugin: manifestos, skills, hooks e referências a assets."""
import json
import re

import pytest

from conftest import ROOT

SKILLS = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
MODELS = {"opus", "sonnet", "haiku", "inherit"}


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, f"{path} sem frontmatter"
    fm = {}
    key = None
    for line in m.group(1).splitlines():
        if re.match(r"^[a-z_-]+:", line):
            key, _, val = line.partition(":")
            fm[key.strip()] = val.strip()
        elif key:
            fm[key] += " " + line.strip()
    return fm, text


def test_manifestos_sao_json_validos_e_versoes_batem():
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    assert plugin["name"] == "sdd-kit"
    entry = next(p for p in market["plugins"] if p["name"] == "sdd-kit")
    assert entry["version"] == plugin["version"]
    assert re.fullmatch(r"\d+\.\d+\.\d+", plugin["version"])


def test_changelog_tem_a_versao_atual():
    version = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())["version"]
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{version}]" in changelog, "CHANGELOG.md sem entrada para a versão do plugin.json"


@pytest.mark.parametrize("skill_dir", SKILLS, ids=lambda p: p.name)
def test_skill_tem_frontmatter_valido(skill_dir):
    fm, _ = frontmatter(skill_dir / "SKILL.md")
    assert fm.get("name") == skill_dir.name
    assert fm.get("model") in MODELS
    desc = fm.get("description", "").replace(">-", "").strip()
    assert 40 <= len(desc) <= 1024


@pytest.mark.parametrize("skill_dir", SKILLS, ids=lambda p: p.name)
def test_assets_referenciados_existem(skill_dir):
    _, text = frontmatter(skill_dir / "SKILL.md")
    for ref in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text):
        ref = ref.rstrip(".")
        assert (ROOT / ref).exists(), f"{skill_dir.name} cita {ref}, que não existe"


def test_readme_lista_todas_as_skills():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for s in SKILLS:
        short = s.name.removeprefix("sdd-")
        assert short in readme, f"README não menciona {s.name}"


def test_hooks_apontam_para_scripts_existentes():
    hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text())["hooks"]
    for groups in hooks.values():
        for g in groups:
            for h in g["hooks"]:
                for ref in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", h["command"]):
                    assert (ROOT / ref).is_file(), ref


def test_guidelines_citadas_existem():
    names = {p.stem for p in (ROOT / "sdd" / "guidelines").glob("*.md")}
    design = (ROOT / "skills" / "sdd-design" / "SKILL.md").read_text(encoding="utf-8")
    cited = set(re.findall(r"`([a-z-]+)`", design.split("Citar as guidelines")[1].split("\n\n")[0]))
    assert cited <= names, cited - names
