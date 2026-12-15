"""Funções compartilhadas pelos hooks e scripts do sdd-kit. Só biblioteca padrão.

Nada aqui deve lançar exceção para quem chama: um hook quebrado não pode travar o trabalho.
"""
import fnmatch
import json
import os
import re
import shlex
import subprocess

CONFIG_REL = os.path.join(".sdd", "config.json")

DEFAULT_CONFIG = {
    # Exige que haja uma feature SDD ativa na branch antes de editar código (ex-sdd-obrigatorio).
    "require_sdd": False,
    # Caminhos que podem ser editados mesmo sem feature ativa (globs relativos à raiz).
    "require_sdd_allow": ["specs/**", "docs/**", "*.md", ".sdd/**", ".github/**"],
    # Merge só com palavra do humano (P5 do Clave).
    "merge_guard": False,
    "merge_words": ["mergeia", "mergear", "pode mergear", "merge aprovado", "faz o merge"],
    "merge_approval_minutes": 30,
    "protected_branches": ["main", "master"],
    # Numeração das specs: "seq" (001, 002… sem colidir entre branches) ou "date" (20261215-slug).
    "numbering": "seq",
}


def git(root, *args):
    try:
        return subprocess.check_output(
            ["git", "-C", root, *args], stderr=subprocess.DEVNULL
        ).decode().strip()
    except Exception:
        return ""


def project_root(cwd=None):
    """Raiz do projeto: CLAUDE_PROJECT_DIR > topo do git a partir do cwd > cwd."""
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env and os.path.isdir(env):
        return os.path.abspath(env)
    cwd = cwd or os.getcwd()
    top = git(cwd, "rev-parse", "--show-toplevel")
    return top or os.path.abspath(cwd)


def current_branch(root):
    return git(root, "rev-parse", "--abbrev-ref", "HEAD")


def load_config(root):
    cfg = dict(DEFAULT_CONFIG)
    path = os.path.join(root, CONFIG_REL)
    try:
        with open(path, encoding="utf-8") as fh:
            user = json.load(fh)
        if isinstance(user, dict):
            cfg.update(user)
    except Exception:
        pass
    return cfg


def read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def rel(root, path):
    if not path:
        return ""
    ap = path if os.path.isabs(path) else os.path.join(root, path)
    return os.path.relpath(os.path.abspath(ap), root).replace(os.sep, "/")


def matches_any(relpath, globs):
    for g in globs:
        if fnmatch.fnmatch(relpath, g):
            return True
        if g.endswith("/**") and (relpath == g[:-3] or relpath.startswith(g[:-2])):
            return True
    return False


def is_sdd_bookkeeping(relpath):
    """state.md e qualquer coisa dentro de .sdd/ são gestão do próprio kit."""
    return relpath == "state.md" or relpath == ".sdd" or relpath.startswith(".sdd/")


# ---------------------------------------------------------------- Bash ------------------------

_SPLIT = re.compile(r"\|\||&&|;|\||\n|&(?!>)")
_REDIRECT = re.compile(r"(?<![0-9&])(?:[0-9]?>>?|&>>?)\s*(?!&)([^\s;&|<>]+)")

GIT_WRITE = {
    "commit", "push", "merge", "rebase", "reset", "cherry-pick", "revert", "am", "apply",
    "stash", "add", "rm", "mv", "restore", "clean", "pull", "tag",
}
FILE_WRITERS = {
    "rm", "mv", "cp", "touch", "mkdir", "rmdir", "tee", "truncate", "dd", "install", "ln",
    "chmod", "chown", "rsync", "unzip", "tar", "patch",
}
COPY_LIKE = {"cp", "install", "ln", "rsync"}  # só o destino é gravado
OPAQUE = {"dd", "tar", "unzip", "patch"}  # alvo não dá pra saber pelos argumentos
INPLACE = {"sed": ("-i", "--in-place"), "perl": ("-i", "-pi", "-pie")}


def _mask_quotes(cmd):
    """Troca o conteúdo entre aspas por 'x' (mesmo tamanho), para achar ; | > reais."""
    out, quote = [], None
    for ch in cmd:
        if quote:
            if ch == quote:
                quote = None
                out.append(ch)
            else:
                out.append("x")
        else:
            if ch in ("'", '"'):
                quote = ch
            out.append(ch)
    return "".join(out)


def _segments(cmd):
    """Divide em comandos simples respeitando aspas. Devolve pares (original, mascarado)."""
    cmd = cmd or ""
    masked = _mask_quotes(cmd)
    segs, start = [], 0
    for m in _SPLIT.finditer(masked):
        segs.append((cmd[start:m.start()], masked[start:m.start()]))
        start = m.end()
    segs.append((cmd[start:], masked[start:]))
    return [(o.strip(), mk.strip()) for o, mk in segs if o.strip()]


def _tokens(seg):
    try:
        toks = shlex.split(seg, comments=True)
    except ValueError:
        toks = seg.split()
    # pula atribuições de ambiente e wrappers comuns
    while toks and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[0]) or toks[0] in ("sudo", "env", "command", "nohup", "time")):
        toks = toks[1:]
    return toks


def bash_writes(cmd):
    """Lista o que um comando Bash grava. Cada item é (tipo, alvos).

    tipo "git" = verbo git que altera o repo; "file" = grava arquivos (alvos conhecidos ou []).
    Heurística: cobre os casos comuns (git commit, sed -i, >, tee, rm, mv…). Um script
    arbitrário (python x.py) não é detectado — a trava continua sendo cooperativa.
    """
    found = []
    for seg, masked in _segments(cmd):
        cleaned = list(seg)
        for m in _REDIRECT.finditer(masked):
            target = seg[m.start(1):m.end(1)].strip("'\"")
            if target not in ("/dev/null", "/dev/stdout", "/dev/stderr"):
                found.append(("file", [target]))
            cleaned[m.start():m.end()] = " " * (m.end() - m.start())
        toks = _tokens("".join(cleaned))
        if not toks:
            continue
        prog = os.path.basename(toks[0])
        args = toks[1:]
        if prog == "git":
            sub = next((a for a in args if not a.startswith("-")), "")
            if sub in GIT_WRITE:
                found.append(("git", [sub]))
        elif prog in FILE_WRITERS:
            plain = [a for a in args if not a.startswith("-")]
            if prog in COPY_LIKE:
                plain = plain[-1:]
            elif prog in OPAQUE:
                plain = []
            found.append(("file", plain))
        elif prog in INPLACE and any(a.startswith(INPLACE[prog]) for a in args):
            plain = [a for a in args if not a.startswith("-")]
            found.append(("file", plain[1:]))  # o 1º é a expressão (s/a/b/)
    return found


def bash_writes_outside(root, cmd, allowed):
    """True se o comando grava algo fora dos caminhos `allowed(relpath)`."""
    for kind, targets in bash_writes(cmd):
        if kind == "git":
            return True
        if not targets:
            return True
        for t in targets:
            if not allowed(rel(root, t)):
                return True
    return False


# ---------------------------------------------------------------- trava / merge ---------------

def active_lock_for_branch(root, branch):
    """Devolve o lock da feature ativa nesta branch, ou None."""
    lock = read_json(os.path.join(root, ".sdd", "lock"))
    if isinstance(lock, dict) and branch and lock.get("branch") == branch:
        return lock
    return None


def merge_commands(cmd, current, protected):
    """Lista os trechos do comando que fazem merge/push em branch protegida."""
    hits = []
    for seg, _ in _segments(cmd):
        toks = _tokens(seg)
        if len(toks) < 2:
            continue
        prog, args = os.path.basename(toks[0]), toks[1:]
        plain = [a for a in args if not a.startswith("-")]
        if prog == "gh":
            if plain[:2] == ["pr", "merge"]:
                hits.append(seg)
            elif plain[:1] == ["api"] and any(re.search(r"/pulls/\d+/merge\b", a) for a in plain):
                hits.append(seg)
        elif prog == "git" and plain:
            sub = plain[0]
            if sub == "merge" and current in protected:
                hits.append(seg)
            elif sub == "push":
                refs = plain[2:] if len(plain) > 2 else []
                targets = [r.split(":")[-1].removeprefix("refs/heads/").lstrip("+") for r in refs]
                if any(t in protected for t in targets) or (not refs and current in protected):
                    hits.append(seg)
    return hits
