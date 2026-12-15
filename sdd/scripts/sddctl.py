#!/usr/bin/env python3
"""sddctl — utilitário determinístico do sdd-kit, chamado pelas skills.

Faz o que não deve depender do julgamento do modelo: numerar specs sem colisão, registrar o
histórico, enxugar o state.md e ler a configuração do projeto. Só biblioteca padrão.

Uso (a partir da raiz do projeto-alvo):
  python3 sddctl.py init                          # cria .sdd/config.json e ajusta .gitignore
  python3 sddctl.py config [chave]                # mostra a config efetiva (padrões + projeto)
  python3 sddctl.py next-id <slug> [--fetch]      # próximo id livre: 067-slug ou 20261215-slug
  python3 sddctl.py log <feature> <etapa> <evento...>   # acrescenta 1 linha em specs/HISTORY.md
  python3 sddctl.py compact-state                 # move o histórico do state.md p/ specs/HISTORY.md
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
GITIGNORE_LINES = [".sdd/lock", ".sdd/merge-approval"]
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

    args = ap.parse_args(argv)
    root = os.path.abspath(args.project_dir) if args.project_dir else L.project_root()
    return args.fn(root, args)


if __name__ == "__main__":
    sys.exit(main())
