"""Testes do agregador sdd/report/usage.py."""
import json
import subprocess
import sys

from conftest import REPORT


def turn(uuid, sid, branch, model, ts, usage, content=None):
    return {"type": "assistant", "uuid": uuid, "sessionId": sid, "gitBranch": branch,
            "timestamp": ts, "message": {"model": model, "usage": usage, "content": content or []}}


def skill_call(sid, skill, ts):
    return {"type": "assistant", "sessionId": sid, "timestamp": ts,
            "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": skill}}]}}


def run_usage(tdir, project, *extra):
    p = subprocess.run([sys.executable, str(REPORT / "usage.py"), "--project-dir", str(project),
                        "--transcripts-dir", str(tdir), *extra],
                       capture_output=True, text=True, check=True)
    return json.loads(p.stdout)


def write_jsonl(path, entries):
    path.write_text("\n".join(json.dumps(e) for e in entries) + "\n")


def fixture(tmp_path):
    tdir = tmp_path / "transcripts"
    tdir.mkdir()
    u1 = {"input_tokens": 1000, "output_tokens": 500, "cache_read_input_tokens": 10000,
          "cache_creation": {"ephemeral_5m_input_tokens": 2000, "ephemeral_1h_input_tokens": 0}}
    u2 = {"input_tokens": 200, "output_tokens": 100, "cache_creation_input_tokens": 400}
    entries = [
        skill_call("s1", "sdd-requirements", "2026-12-01T10:00:00Z"),
        turn("a", "s1", "feat/x", "claude-opus-4-8", "2026-12-01T10:00:10Z", u1,
             [{"type": "tool_use", "name": "Read", "input": {}}]),
        skill_call("s1", "sdd-delivery", "2026-12-01T10:01:00Z"),
        turn("b", "s1", "feat/x", "claude-sonnet-5", "2026-12-01T10:02:00Z", u2),
        # duplicado (mesmo uuid) não pode contar duas vezes
        turn("b", "s1", "feat/x", "claude-sonnet-5", "2026-12-01T10:02:00Z", u2),
        # ociosidade > 5 min não soma no tempo ativo
        turn("c", "s1", "feat/x", "claude-sonnet-5", "2026-12-01T11:00:00Z", u2),
        turn("d", "s2", "main", "modelo-sem-preco", "2026-12-01T12:00:00Z", u2),
    ]
    write_jsonl(tdir / "s.jsonl", entries)
    (tdir / "lixo.jsonl").write_text("não é json\n\n")
    return tdir


def test_agrega_por_branch_modelo_e_fase(tmp_path):
    out = run_usage(fixture(tmp_path), tmp_path)
    fx = out["branches"]["feat/x"]
    assert fx["turns"] == 3
    assert fx["tool_calls"] == 1
    assert set(fx["by_phase"]) == {"requirements", "delivery"}
    assert fx["by_phase"]["delivery"]["turns"] == 2
    assert set(fx["by_phase"]["delivery"]["models"]) == {"claude-sonnet-5"}
    assert set(fx["by_phase"]["requirements"]["models"]) == {"claude-opus-4-8"}
    assert set(fx["by_model"]) == {"claude-opus-4-8", "claude-sonnet-5"}
    assert fx["tokens"]["input"] == 1400
    assert fx["tokens"]["cache_write_5m"] == 2000 + 400 * 2


def test_tempo_ativo_ignora_ocio(tmp_path):
    fx = run_usage(fixture(tmp_path), tmp_path)["branches"]["feat/x"]
    assert fx["time"]["active_seconds"] == 110.0
    assert fx["time"]["elapsed_seconds"] == 3590.0


def test_custo_usa_pricing_e_marca_modelo_sem_preco(tmp_path):
    out = run_usage(fixture(tmp_path), tmp_path)
    assert out["branches"]["feat/x"]["cost_usd"] > 0
    assert out["branches"]["main"]["has_unpriced_turns"] is True
    assert out["branches"]["main"]["cost_usd"] == 0


def test_filtro_por_branch(tmp_path):
    out = run_usage(fixture(tmp_path), tmp_path, "--branch", "main")
    assert list(out["branches"]) == ["main"]
    assert out["totals"]["turns"] == 1


def test_pricing_customizado(tmp_path):
    pricing = tmp_path / "p.json"
    pricing.write_text(json.dumps({"models": {"claude-opus*": {"input": 1_000_000}}}))
    out = run_usage(fixture(tmp_path), tmp_path, "--pricing", str(pricing))
    by_model = out["branches"]["feat/x"]["by_model"]
    assert by_model["claude-opus-4-8"]["cost_usd"] == 1000.0  # 1000 tokens x US$1/token
    assert by_model["claude-sonnet-5"]["cost_usd"] == 0


def test_sem_transcripts_avisa(tmp_path):
    empty = tmp_path / "vazio"
    empty.mkdir()
    out = run_usage(empty, tmp_path)
    assert out["meta"]["transcript_files"] == 0
    assert "warning" in out["meta"]
    assert out["totals"]["turns"] == 0


def test_inclui_subagentes_e_skill_com_prefixo_do_plugin(tmp_path):
    tdir = tmp_path / "t"
    (tdir / "s1" / "subagents").mkdir(parents=True)
    u = {"input_tokens": 10, "output_tokens": 5}
    write_jsonl(tdir / "s1.jsonl", [skill_call("s1", "sdd-kit:sdd-quick", "2026-12-01T10:00:00Z"),
                                     turn("a", "s1", "fix/x", "claude-sonnet-5", "2026-12-01T10:00:01Z", u)])
    write_jsonl(tdir / "s1" / "subagents" / "agent-1.jsonl",
                [turn("b", "s1", "fix/x", "claude-opus-5", "2026-12-01T10:00:05Z", u)])
    fx = run_usage(tdir, tmp_path)["branches"]["fix/x"]
    assert fx["turns"] == 2
    assert fx["by_phase"]["quick"]["turns"] == 2
    assert "claude-opus-5" in fx["by_model"]


def test_subagente_cai_na_fase_da_hora_em_que_rodou(tmp_path):
    # no teste real o haiku do backlog/analyze (subagente) aparecia sob delivery
    tdir = tmp_path / "t"
    (tdir / "s1" / "subagents").mkdir(parents=True)
    u = {"input_tokens": 10, "output_tokens": 5}
    write_jsonl(tdir / "s1.jsonl", [
        skill_call("s1", "sdd-kit:sdd-analyze", "2026-12-01T10:00:00Z"),
        turn("a", "s1", "feat/x", "claude-sonnet-5", "2026-12-01T10:00:01Z", u),
        skill_call("s1", "sdd-kit:sdd-delivery", "2026-12-01T11:00:00Z"),
        turn("b", "s1", "feat/x", "claude-sonnet-5", "2026-12-01T11:00:01Z", u)])
    write_jsonl(tdir / "s1" / "subagents" / "agent-1.jsonl",
                [turn("c", "s1", "feat/x", "claude-haiku-5", "2026-12-01T10:00:30Z", u)])
    fx = run_usage(tdir, tmp_path)["branches"]["feat/x"]["by_phase"]
    assert "claude-haiku-5" in fx["analyze"]["models"]
    assert "claude-haiku-5" not in fx["delivery"]["models"]
