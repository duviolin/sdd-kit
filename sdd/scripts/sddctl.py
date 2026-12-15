#!/usr/bin/env python3
"""sddctl — utilitário determinístico do sdd-kit, chamado pelas skills.

Faz o que não deve depender do julgamento do modelo: numerar specs sem colisão, registrar o
histórico, enxugar o state.md e ler a configuração do projeto. Só biblioteca padrão.

Uso (a partir da raiz do projeto-alvo):
  python3 sddctl.py init                          # cria .sdd/config.json e ajusta .gitignore
  python3 sddctl.py config [chave]                # mostra a config efetiva (padrões + projeto)
  python3 sddctl.py set <chave> <valor>           # ex.: set model_profile economico
  python3 sddctl.py set models.delivery opus      # override de uma fase (--unset remove)
  python3 sddctl.py models                        # perfil ativo + modelo efetivo por fase
  python3 sddctl.py next-id <slug> [--fetch]      # próximo id livre: 067-slug ou 20261215-slug
  python3 sddctl.py log <feature> <etapa> <evento...>   # acrescenta 1 linha em specs/HISTORY.md
  python3 sddctl.py compact-state                 # move o histórico do state.md p/ specs/HISTORY.md
  python3 sddctl.py lock acquire <feature> [--branch b] [--owner o] [--phase p]
  python3 sddctl.py lock update <feature> [--phase p] [--task "T2 de 5"] [--next "..."]
  python3 sddctl.py lock release <feature>
  python3 sddctl.py status [--json]               # features ativas em TODAS as worktrees
  python3 sddctl.py worktree <feature> --branch feat/x [--base main]   # worktree paralela
  python3 sddctl.py model <fase>                  # modelo em que a fase deve rodar: "<modelo> (<origem>)"
  python3 sddctl.py autonomy [quick]              # task | phase | acceptance
  python3 sddctl.py gates <fase>                  # gates do projeto que valem nesta fase
  python3 sddctl.py dashboard [--port 8765] [--demo]   # painel ao vivo no navegador
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hooks"))
import _sddlib as L  # noqa: E402

KIT = os.path.abspath(os.path.join(HERE, ".."))
HISTORY_REL = os.path.join("specs", "HISTORY.md")
GITIGNORE_LINES = [".sdd/lock", ".sdd/locks/", ".sdd/merge-approval", ".sdd/events.jsonl"]
ID_RE = re.compile(r"^(\d{3,})-")


def now():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- init / config --------------

def cmd_init(root, args):
    os.makedirs(os.path.join(root, ".sdd"), exist_ok=True)
    cfg_path = os.path.join(root, L.CONFIG_REL)
    if os.path.exists(cfg_path):
        print(f"já existe: {L.CONFIG_REL} (nada alterado)")
    else:
        with open(cfg_path, "w", encoding="utf-8") as fh:
            json.dump(L.DEFAULT_CONFIG, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        print(f"criado: {L.CONFIG_REL}")
    gi = os.path.join(root, ".gitignore")
    existing = open(gi, encoding="utf-8").read().splitlines() if os.path.exists(gi) else []
    missing = [x for x in GITIGNORE_LINES if x not in existing]
    if missing:
        with open(gi, "a", encoding="utf-8") as fh:
            if existing and existing[-1].strip():
                fh.write("\n")
            fh.write("# sdd-kit (estado local, não versionar)\n" + "\n".join(missing) + "\n")
        print("adicionado ao .gitignore: " + ", ".join(missing))
    return 0


def cmd_config(root, args):
    cfg = L.load_config(root)
    if args.key:
        val = cfg
        for part in args.key.split("."):
            val = val.get(part) if isinstance(val, dict) else None
        print(json.dumps(val, ensure_ascii=False))
    else:
        print(json.dumps(cfg, ensure_ascii=False, indent=2))
    return 0


def _parse_value(raw):
    try:
        return json.loads(raw)
    except ValueError:
        return raw  # texto puro: "economico", "opus"…


def cmd_set(root, args):
    """Grava uma chave em .sdd/config.json (cria o arquivo se faltar). Aceita chave.aninhada."""
    path = os.path.join(root, L.CONFIG_REL)
    data = L.read_json(path)
    if not isinstance(data, dict):
        data = {}
    keys = args.key.split(".")
    if keys[0] not in L.DEFAULT_CONFIG:
        print(f"erro: chave desconhecida '{keys[0]}'. Válidas: {', '.join(L.DEFAULT_CONFIG)}",
              file=sys.stderr)
        return 2
    value = None if args.unset else _parse_value(args.value)
    if keys[0] == "model_profile" and value not in L.MODEL_PROFILES:
        print(f"erro: perfil '{value}' não existe. Use: {', '.join(L.MODEL_PROFILES)}", file=sys.stderr)
        return 2
    if keys[0] == "models" and len(keys) == 2:
        if keys[1] not in L.MODEL_PROFILES[L.DEFAULT_PROFILE]:
            print(f"erro: fase '{keys[1]}' não existe.", file=sys.stderr)
            return 2
    node = data
    for k in keys[:-1]:
        node = node.setdefault(k, {})
    if args.unset:
        node.pop(keys[-1], None)
    else:
        node[keys[-1]] = value
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(f"{args.key} = {json.dumps(None if args.unset else value, ensure_ascii=False)}")
    return 0


def cmd_models(root, args):
    """Tabela: fase → modelo efetivo, de onde veio, e o perfil ativo."""
    cfg = L.load_config(root)
    profile = cfg.get("model_profile") or L.DEFAULT_PROFILE
    print(f"perfil: {profile}  (opções: {', '.join(L.MODEL_PROFILES)})")
    for phase in L.MODEL_PROFILES[L.DEFAULT_PROFILE]:
        model, origin = L.effective_model(cfg, phase)
        print(f"  {phase:<13} {model:<7} {origin}")
    return 0


# ---------------------------------------------------------------- numeração ------------------

def spec_numbers(root):
    """Números já usados em specs/ — na árvore atual e em TODAS as branches locais e remotas."""
    nums = set()
    specs = os.path.join(root, "specs")
    if os.path.isdir(specs):
        for name in os.listdir(specs):
            m = ID_RE.match(name)
            if m:
                nums.add(int(m.group(1)))
    refs = L.git(root, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes")
    for ref in refs.splitlines():
        if ref.endswith("/HEAD"):
            continue
        listing = L.git(root, "ls-tree", "-d", "--name-only", f"{ref}:specs")
        for name in listing.splitlines():
            m = ID_RE.match(name)
            if m:
                nums.add(int(m.group(1)))
    return nums


def slugify(text):
    import unicodedata
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return re.sub(r"-{2,}", "-", text)[:48].strip("-") or "feature"


def cmd_next_id(root, args):
    cfg = L.load_config(root)
    slug = slugify(args.slug)
    if cfg.get("numbering") == "date":
        base = dt.date.today().strftime("%Y%m%d")
        cand, n = f"{base}-{slug}", 2
        while os.path.exists(os.path.join(root, "specs", cand)):
            cand, n = f"{base}-{slug}-{n}", n + 1
        print(cand)
        return 0
    if args.fetch:
        L.git(root, "fetch", "--quiet", "--all")
    nums = spec_numbers(root)
    print(f"{(max(nums) + 1 if nums else 1):03d}-{slug}")
    return 0


# ---------------------------------------------------------------- histórico ------------------

HISTORY_HEADER = """# HISTORY — histórico do SDD

> Registro append-only de tudo que aconteceu nas features (gerado por `sdd-state` via
> `sddctl.py log`). Fica fora do `state.md` para que as skills não precisem ler o passado
> inteiro antes de agir. Linha nova sempre no fim.

| Quando | Feature | Etapa | Evento |
|--------|---------|-------|--------|
"""


def _cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def append_history(root, rows):
    path = os.path.join(root, HISTORY_REL)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", encoding="utf-8") as fh:
        if new:
            fh.write(HISTORY_HEADER)
        for r in rows:
            fh.write("| " + " | ".join(_cell(c) for c in r) + " |\n")
    return path


def cmd_log(root, args):
    append_history(root, [(args.when or now(), args.feature, args.phase, " ".join(args.event))])
    L.emit_event(root, {"type": "log", "feature": args.feature, "phase": args.phase,
                        "text": " ".join(args.event), "branch": L.current_branch(root)})
    print(f"registrado em {HISTORY_REL}")
    return 0


def cmd_compact_state(root, args):
    path = os.path.join(root, "state.md")
    if not os.path.exists(path):
        print("state.md não existe — nada a fazer")
        return 0
    text = open(path, encoding="utf-8").read()
    m = re.search(r"^## Hist[óo]rico[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not m:
        print("state.md já está enxuto (sem seção Histórico)")
        return 0
    rows = []
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue  # fora da tabela ou linha separadora
        cells = [c.strip() for c in line.strip("|").split("|")]
        if cells and cells[0].lower() in ("quando", "data"):
            continue
        if len(cells) >= 4 and not cells[0].startswith("<"):
            rows.append(cells[:3] + [" | ".join(cells[3:])])
    if rows:
        append_history(root, rows)
    pointer = ("## Histórico\n\nMovido para [`specs/HISTORY.md`](specs/HISTORY.md) "
               "(append-only, via `sddctl.py log`).\n\n")
    text = text[:m.start()] + pointer + text[m.end():]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text.rstrip() + "\n")
    print(f"{len(rows)} linha(s) movida(s) para {HISTORY_REL}; state.md enxugado")
    return 0


# ---------------------------------------------------------------- travas (v2) ----------------

def _lock_path(root, feature):
    return os.path.join(L.locks_dir(root), f"{slugify(feature) if '/' in feature else feature}.json")


def _write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _public(lk):
    return {k: v for k, v in lk.items() if not k.startswith("_")}


def cmd_lock(root, args):
    import time
    feature = args.feature
    others = [lk for lk in L.all_locks(root) if lk.get("feature") != feature and not L.is_expired(lk)]
    path = _lock_path(root, feature)

    if args.action == "acquire":
        branch = args.branch or L.current_branch(root)
        if not branch or branch == "HEAD":
            print("erro: sem branch — informe --branch", file=sys.stderr)
            return 2
        if not args.branch and branch in (L.load_config(root).get("protected_branches") or []):
            # no teste real a trava ficou na main e a branch da feature foi criada depois: o
            # guard passou a negar tudo na branch nova ("não há feature ativa")
            print(f"erro: você está na '{branch}'. Informe a branch da feature: lock acquire "
                  f"{feature} --branch feat/{feature} (crie a branch antes ou logo depois).",
                  file=sys.stderr)
            return 2
        mine = L.read_json(path)
        if isinstance(mine, dict) and not L.is_expired(mine) and not args.force \
                and not L._same_path(mine.get("worktree", ""), root):
            print(f"erro: '{feature}' já está em execução na worktree {mine.get('worktree')} "
                  f"(dono {mine.get('owner')}). Use --force só se tiver certeza.", file=sys.stderr)
            return 3
        for lk in others:
            if lk.get("branch") == branch:
                print(f"erro: a branch '{branch}' já pertence à feature '{lk.get('feature')}'.",
                      file=sys.stderr)
                return 3
            if L._same_path(lk.get("worktree") or root, root) and not args.force:
                print(f"erro: esta worktree já está com a feature '{lk.get('feature')}'. Para "
                      f"trabalhar em paralelo, abra outra worktree: sddctl.py worktree {feature} "
                      f"--branch {branch}", file=sys.stderr)
                return 3
        cfg = L.load_config(root)
        limit = cfg.get("max_parallel")
        if limit and len(others) >= int(limit) and not args.force:
            print(f"erro: limite de {limit} feature(s) em paralelo atingido (max_parallel).",
                  file=sys.stderr)
            return 3
        lk = {"feature": feature, "branch": branch, "owner": args.owner or os.environ.get("USER") or os.environ.get("USERNAME") or "sessão",
              "worktree": root, "phase": args.phase or "", "task": "", "next": "",
              "ts": time.time(), "started": now()}
        if isinstance(mine, dict):
            lk["started"] = mine.get("started", lk["started"])
        _write_json(path, lk)
        L.emit_event(root, {"type": "lock", "action": "acquire", "feature": feature,
                            "branch": branch, "phase": lk["phase"]})
        print(json.dumps(_public(lk), ensure_ascii=False))
        return 0

    if args.action == "update":
        lk = L.read_json(path)
        if not isinstance(lk, dict):
            print(f"erro: '{feature}' não tem trava (use lock acquire)", file=sys.stderr)
            return 2
        for key in ("phase", "task", "next"):
            val = getattr(args, key)
            if val is not None:
                lk[key] = val
        lk["ts"] = time.time()
        _write_json(path, lk)
        L.emit_event(root, {"type": "lock", "action": "update", "feature": feature,
                            "branch": lk.get("branch"), "phase": lk.get("phase"),
                            "task": lk.get("task"), "next": lk.get("next")})
        print(json.dumps(_public(lk), ensure_ascii=False))
        return 0

    # release
    removed = False
    if os.path.exists(path):
        os.remove(path)
        removed = True
    legacy = os.path.join(root, ".sdd", "lock")
    lg = L.read_json(legacy)
    if isinstance(lg, dict) and lg.get("feature") == feature:
        os.remove(legacy)
        removed = True
    if removed:
        L.emit_event(root, {"type": "lock", "action": "release", "feature": feature})
    print("liberada" if removed else "nada a liberar")
    return 0


def cmd_status(root, args):
    locks = [dict(_public(lk), expired=L.is_expired(lk), legacy=bool(lk.get("_legacy")))
             for lk in L.all_locks(root)]
    if args.json:
        print(json.dumps(locks, ensure_ascii=False, indent=2))
        return 0
    if not locks:
        print("nenhuma feature em execução")
        return 0
    for lk in locks:
        flag = " (EXPIRADA)" if lk["expired"] else ""
        print(f"- {lk.get('feature')}{flag}: etapa {lk.get('phase') or '—'}, "
              f"task {lk.get('task') or '—'}, branch {lk.get('branch')}, "
              f"worktree {lk.get('worktree')}, dono {lk.get('owner')}"
              + (f" — próxima: {lk['next']}" if lk.get("next") else ""))
    return 0


def cmd_worktree(root, args):
    top = L.git(root, "rev-parse", "--show-toplevel") or root
    path = args.path or os.path.join(os.path.dirname(top), f"{os.path.basename(top)}-{args.feature}")
    base = args.base or "HEAD"
    exists = L.git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{args.branch}")
    cmd = ["worktree", "add", path] + ([args.branch] if exists else ["-b", args.branch, base])
    import subprocess
    p = subprocess.run(["git", "-C", root, *cmd], capture_output=True, text=True)
    if p.returncode != 0:
        print(p.stderr.strip(), file=sys.stderr)
        return p.returncode
    print(path)
    return 0


PHASES = ("constitution", "discovery", "requirements", "design", "backlog", "analyze",
          "delivery", "acceptance", "state", "report", "quick")


def _phase(name):
    return name.removeprefix("sdd-")


def cmd_model(root, args):
    """Imprime `<modelo> (<origem>)` — o modelo em que a fase deve rodar.

    A skill compara com o modelo da própria sessão: se for o mesmo, faz inline; se for outro,
    roda o trabalho num subagente (ferramenta Agent) com esse modelo. Não dá para confiar no
    `model:` do frontmatter: o Claude Code só o aplica quando a pessoa digita /skill, não quando
    o Claude dispara a skill sozinho.
    """
    model, origin = L.effective_model(L.load_config(root), _phase(args.phase))
    print(f"{model} ({origin})")
    return 0


def cmd_autonomy(root, args):
    cfg = L.load_config(root)
    val = cfg.get("quick_autonomy") if args.mode == "quick" else cfg.get("autonomy")
    print(val)
    return 0


def _gate_meta(path):
    text = open(path, encoding="utf-8").read()
    meta = {"phases": [], "blocking": True, "name": os.path.splitext(os.path.basename(path))[0]}
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            key, _, val = line.partition(":")
            key, val = key.strip(), val.strip()
            if key == "phases":
                meta["phases"] = [x.strip().strip("'\"") for x in val.strip("[]").split(",") if x.strip()]
            elif key == "blocking":
                meta["blocking"] = val.lower() not in ("false", "no", "não", "nao")
            elif key == "name" and val:
                meta["name"] = val.strip("'\"")
    return meta


def cmd_gates(root, args):
    gdir = os.path.join(root, L.load_config(root).get("gates_dir") or ".sdd/gates")
    phase = _phase(args.phase)
    found = []
    if os.path.isdir(gdir):
        for name in sorted(os.listdir(gdir)):
            if name.endswith(".md"):
                path = os.path.join(gdir, name)
                meta = _gate_meta(path)
                if not meta["phases"] or phase in meta["phases"] or "all" in meta["phases"]:
                    found.append({"name": meta["name"], "path": L.rel(root, path),
                                  "blocking": meta["blocking"]})
    if args.json:
        print(json.dumps(found, ensure_ascii=False, indent=2))
    elif not found:
        print("nenhum gate do projeto para esta fase")
    else:
        for g in found:
            print(f"{g['path']}\t{g['name']}\t{'bloqueante' if g['blocking'] else 'aviso'}")
    return 0


# ---------------------------------------------------------------- painel ---------------------

DASHBOARD_HTML = os.path.join(KIT, "dashboard", "index.html")


def read_events(root, limit=400):
    path = os.path.join(root, L.EVENTS_REL)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8", errors="ignore") as fh:
        lines = fh.readlines()[-limit:]
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def dashboard_state(root, cost=None):
    cfg = L.load_config(root)
    models = {ph: dict(zip(("model", "origin"), L.effective_model(cfg, ph)))
              for ph in L.MODEL_PROFILES[L.DEFAULT_PROFILE]}
    return {
        "project": os.path.basename(root),
        "branch": L.current_branch(root),
        "locks": [dict(_public(lk), expired=L.is_expired(lk)) for lk in L.all_locks(root)],
        "events": read_events(root),
        "config": {"profile": cfg.get("model_profile"), "models": models,
                   "billing": cfg.get("billing", "plan"),
                   "autonomy": cfg.get("autonomy"), "quick_autonomy": cfg.get("quick_autonomy")},
        "cost": cost,
    }


def summarize_usage(data):
    """Resume o JSON do usage.py para o painel: totais, por fase (com os modelos que RODARAM) e
    por modelo, somando todas as branches."""
    def tok(t):
        return sum(t.values())
    by_phase, by_model = {}, {}
    for br in data.get("branches", {}).values():
        for ph, v in br.get("by_phase", {}).items():
            d = by_phase.setdefault(ph, {"usd": 0.0, "tokens": 0, "models": {}})
            d["usd"] += v["cost_usd"]
            d["tokens"] += tok(v["tokens"])
            for m, x in (v.get("models") or {}).items():
                d["models"][m] = d["models"].get(m, 0.0) + x
        for m, v in br.get("by_model", {}).items():
            d = by_model.setdefault(m, {"usd": 0.0, "tokens": 0})
            d["usd"] += v["cost_usd"]
            d["tokens"] += tok(v["tokens"])
    return {"total_usd": data["totals"]["cost_usd"], "tokens": tok(data["totals"]["tokens"]),
            "fx_to_brl": data.get("pricing", {}).get("fx_to_brl"),
            "by_phase": by_phase, "by_model": by_model}


def _usage(root, transcripts_dir=None):
    import subprocess
    extra = ["--transcripts-dir", transcripts_dir] if transcripts_dir else []
    try:
        out = subprocess.run([sys.executable, os.path.join(KIT, "report", "usage.py"),
                              "--project-dir", root, *extra], capture_output=True, text=True, timeout=30)
        return summarize_usage(json.loads(out.stdout))
    except Exception:
        return None


def cmd_dashboard(root, args):
    import http.server
    import time
    cache = {"t": 0, "cost": None}

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path in ("/", "/index.html"):
                with open(DASHBOARD_HTML, "rb") as fh:
                    self._send(200, fh.read(), "text/html; charset=utf-8")
            elif path == "/api/state":
                if not args.no_cost and time.time() - cache["t"] > 30:
                    cache["cost"], cache["t"] = _usage(root, args.transcripts_dir), time.time()
                body = json.dumps(dashboard_state(root, cache["cost"]), ensure_ascii=False)
                self._send(200, body.encode(), "application/json; charset=utf-8")
            else:
                self._send(404, b"{}", "application/json")

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{srv.server_address[1]}/" + ("?demo=1" if args.demo else "")
    print(f"painel do sdd-kit em {url}  (Ctrl+C para parar)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


# ---------------------------------------------------------------- main -----------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="sddctl", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project-dir", default=None, help="raiz do projeto (default: topo do git)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init").set_defaults(fn=cmd_init)
    p = sub.add_parser("config")
    p.add_argument("key", nargs="?")
    p.set_defaults(fn=cmd_config)
    p = sub.add_parser("set")
    p.add_argument("key")
    p.add_argument("value", nargs="?")
    p.add_argument("--unset", action="store_true")
    p.set_defaults(fn=cmd_set)
    sub.add_parser("models").set_defaults(fn=cmd_models)
    p = sub.add_parser("next-id")
    p.add_argument("slug")
    p.add_argument("--fetch", action="store_true", help="git fetch --all antes de varrer")
    p.set_defaults(fn=cmd_next_id)
    p = sub.add_parser("log")
    p.add_argument("feature")
    p.add_argument("phase")
    p.add_argument("event", nargs="+")
    p.add_argument("--when", default=None)
    p.set_defaults(fn=cmd_log)
    sub.add_parser("compact-state").set_defaults(fn=cmd_compact_state)

    p = sub.add_parser("lock")
    p.add_argument("action", choices=["acquire", "update", "release"])
    p.add_argument("feature")
    p.add_argument("--branch")
    p.add_argument("--owner")
    p.add_argument("--phase")
    p.add_argument("--task")
    p.add_argument("--next")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_lock)
    p = sub.add_parser("status")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_status)
    p = sub.add_parser("worktree")
    p.add_argument("feature")
    p.add_argument("--branch", required=True)
    p.add_argument("--base")
    p.add_argument("--path")
    p.set_defaults(fn=cmd_worktree)
    p = sub.add_parser("model")
    p.add_argument("phase")
    p.set_defaults(fn=cmd_model)
    p = sub.add_parser("autonomy")
    p.add_argument("mode", nargs="?", default="full", choices=["full", "quick"])
    p.set_defaults(fn=cmd_autonomy)
    p = sub.add_parser("dashboard")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--demo", action="store_true", help="abre com dados simulados (para GIF/vídeo)")
    p.add_argument("--no-cost", action="store_true", help="não roda o usage.py")
    p.add_argument("--transcripts-dir", default=None, help="override do dir de transcripts")
    p.set_defaults(fn=cmd_dashboard)
    p = sub.add_parser("gates")
    p.add_argument("phase")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_gates)

    args = ap.parse_args(argv)
    root = os.path.abspath(args.project_dir) if args.project_dir else L.project_root()
    return args.fn(root, args)


if __name__ == "__main__":
    sys.exit(main())
