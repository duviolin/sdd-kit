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
    # --- v2.0 ---
    # Onde o fluxo completo para: "task" (a cada task, como na v1), "phase" (no fim de cada
    # fase) ou "acceptance" (só no veredito). A aprovação dos requisitos é sempre obrigatória.
    "autonomy": "task",
    # Autonomia do modo leve (sdd-quick): por padrão roda até a prova verde e para no aceite.
    "quick_autonomy": "acceptance",
    # Limite de features em paralelo (uma por worktree). null = sem limite.
    "max_parallel": None,
    # Modelo por fase: um perfil pronto + override por fase por cima dele.
    # "equilibrado" (padrão) = o melhor custo-benefício: Opus decide, Sonnet executa, Haiku anota.
    # Ex.: {"model_profile": "economico", "models": {"design": "opus"}}. Quando o modelo efetivo
    # difere do frontmatter da skill, a fase roda num subagente com o modelo escolhido.
    "model_profile": "equilibrado",
    "models": {},
    # Garantia da troca de modelo. "block" (padrão): com uma feature ativa, se a sessão está num
    # modelo diferente do da fase, o hook nega edição/leitura de código e subagentes no modelo
    # errado — o trabalho só anda num subagente com o modelo certo. "warn": só avisa. "off".
    "model_enforce": "block",
    # Spec viva: pasta onde o aceite atualiza a descrição do comportamento atual. null = desligado.
    "living_docs": None,
    # Pasta dos gates do projeto (checklists extras por fase).
    "gates_dir": ".sdd/gates",
    # Registra eventos em .sdd/events.jsonl para o painel ao vivo (sddctl.py dashboard).
    "events": True,
    # Como você paga o Claude: "plan" (Pro/Max/Team — o que pesa é o consumo do limite) ou
    # "api" (por token — aí o valor em US$ é custo de verdade). Muda como painel e relatório falam.
    "billing": "plan",
}


# Modelo de cada fase por perfil. "equilibrado" é igual ao `model:` do frontmatter das skills.
MODEL_PROFILES = {
    "equilibrado": {
        "constitution": "opus", "discovery": "opus", "requirements": "opus", "design": "opus",
        "backlog": "sonnet", "analyze": "sonnet", "delivery": "sonnet", "acceptance": "opus",
        "state": "haiku", "report": "sonnet", "quick": "sonnet",
    },
    "economico": {
        "constitution": "sonnet", "discovery": "sonnet", "requirements": "sonnet", "design": "sonnet",
        "backlog": "haiku", "analyze": "haiku", "delivery": "sonnet", "acceptance": "sonnet",
        "state": "haiku", "report": "haiku", "quick": "sonnet",
    },
    "maximo": {
        "constitution": "opus", "discovery": "opus", "requirements": "opus", "design": "opus",
        "backlog": "opus", "analyze": "opus", "delivery": "opus", "acceptance": "opus",
        "state": "haiku", "report": "sonnet", "quick": "opus",
    },
}
DEFAULT_PROFILE = "equilibrado"


def effective_model(cfg, phase):
    """(modelo, origem) da fase: override em `models` > perfil > equilibrado."""
    phase = phase.removeprefix("sdd-")
    override = (cfg.get("models") or {}).get(phase)
    if override:
        return override, "override"
    profile = cfg.get("model_profile") or DEFAULT_PROFILE
    table = MODEL_PROFILES.get(profile, MODEL_PROFILES[DEFAULT_PROFILE])
    return table.get(phase, "inherit"), f"perfil {profile if profile in MODEL_PROFILES else DEFAULT_PROFILE}"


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

def merge_commands(cmd, current, protected):
    """Lista os trechos do comando que fazem merge/push em branch protegida.

    Acompanha `git checkout/switch <branch>` dentro do próprio comando: `git checkout main &&
    git merge feat/x`, disparado de uma branch de feature, também conta como merge na main.
    """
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
            if sub in ("checkout", "switch") and len(plain) >= 2 and not any(
                    a in ("-b", "-B", "-c", "-C", "--orphan") for a in args):
                current = plain[1]  # a partir daqui, o comando está nessa branch
                continue
            if sub in ("merge", "pull", "rebase", "cherry-pick", "am") and current in protected:
                hits.append(seg)
            elif sub == "push":
                refs = plain[2:] if len(plain) > 2 else []
                targets = [r.split(":")[-1].removeprefix("refs/heads/").lstrip("+") for r in refs]
                if any(t in protected for t in targets) or (not refs and current in protected):
                    hits.append(seg)
    return hits


# ---------------------------------------------------------------- travas por feature (v2) -----
#
# Desde a v2.0 cada feature tem a sua trava, guardada no diretório COMUM do git
# (`git rev-parse --git-common-dir`/sdd-locks/<feature>.json). Esse diretório é compartilhado
# por todas as worktrees do mesmo clone e nunca é versionado — é o que deixa várias features
# rodarem em paralelo, uma por worktree, sem uma sessão atropelar a outra.
# O `.sdd/lock` antigo (v1) continua valendo como trava da worktree onde está.

LOCK_TTL = 8 * 3600


def locks_dir(root):
    common = git(root, "rev-parse", "--git-common-dir")
    if not common:
        return os.path.join(root, ".sdd", "locks")  # sem git: guarda no próprio projeto
    if not os.path.isabs(common):
        common = os.path.join(root, common)
    return os.path.join(os.path.abspath(common), "sdd-locks")


def _same_path(a, b):
    try:
        return os.path.realpath(a) == os.path.realpath(b)
    except Exception:
        return a == b


def all_locks(root):
    """Todas as travas vivas: as por feature (v2) e a .sdd/lock legada desta worktree."""
    out = []
    d = locks_dir(root)
    if os.path.isdir(d):
        for name in sorted(os.listdir(d)):
            if name.endswith(".json"):
                lk = read_json(os.path.join(d, name))
                if isinstance(lk, dict):
                    lk.setdefault("_path", os.path.join(d, name))
                    out.append(lk)
    legacy = read_json(os.path.join(root, ".sdd", "lock"))
    if isinstance(legacy, dict):
        legacy.setdefault("worktree", root)
        legacy["_path"] = os.path.join(root, ".sdd", "lock")
        legacy["_legacy"] = True
        out.append(legacy)
    return out


def is_expired(lock, now=None):
    import time as _t
    ts = lock.get("ts", 0) or 0
    return bool(ts) and ((now or _t.time()) - float(ts)) > LOCK_TTL


def locks_for_worktree(root):
    return [lk for lk in all_locks(root) if _same_path(lk.get("worktree") or root, root)]


def active_lock_for_branch(root, branch):
    """A trava viva desta worktree que pertence à branch atual, ou None."""
    if not branch:
        return None
    for lk in locks_for_worktree(root):
        if lk.get("branch") == branch and not is_expired(lk):
            return lk
    return None


# ---------------------------------------------------------------- eventos (painel) ------------

EVENTS_REL = os.path.join(".sdd", "events.jsonl")
EVENTS_MAX_BYTES = 2_000_000  # acima disso o arquivo é girado (events.jsonl.1)


_MACHINE_PROMPT = re.compile(r"^\s*<[a-zA-Z][\w-]*[\s>]")


def is_machine_prompt(text):
    """True se o "prompt" não foi digitado por uma pessoa: relatório de subagente em segundo
    plano (<agent-message …>), notificação de tarefa, lembrete do sistema etc. Esses textos
    chegam pelo mesmo UserPromptSubmit, mas nunca podem contar como palavra do humano."""
    text = text or ""
    return bool(_MACHINE_PROMPT.match(text)) or "[Subagent hand-back]" in text


def is_background_launch(tool_response):
    """True se o Agent foi lançado em segundo plano (o PostToolUse volta na hora, antes do fim)."""
    try:
        blob = json.dumps(tool_response, ensure_ascii=False).lower()
    except Exception:
        blob = str(tool_response).lower()
    return any(k in blob for k in ("background", "async_launched", "running in the background",
                                   "\"async\"", "is_async"))


# ---------------------------------------------------------------- modelo da sessão ------------

FEATURE_PHASES = {"discovery", "requirements", "design", "backlog", "analyze", "delivery",
                  "acceptance", "quick"}


def model_family(name):
    """'claude-haiku-5-5' / 'haiku' → 'haiku'. None se não der para saber (ex.: 'inherit')."""
    n = str(name or "").lower()
    for fam in ("haiku", "sonnet", "opus", "fable"):
        if fam in n:
            return fam
    return None


def _sessions_dir(root):
    return os.path.join(os.path.dirname(locks_dir(root)), "sdd-sessions")


def remember_session_model(root, session_id, model):
    """Guarda o modelo da sessão (vem do SessionStart e do PostModelSwitch)."""
    if not session_id or not model:
        return
    try:
        d = _sessions_dir(root)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, re.sub(r"[^\w-]", "_", session_id) + ".json"), "w") as f:
            json.dump({"model": model}, f)
    except Exception:
        pass


def _model_from_transcript(path):
    """Modelo da última resposta do agente principal no transcript (arquivo .jsonl)."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - 512_000))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except Exception:
        return None
    for line in reversed(lines):
        if '"assistant"' not in line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        model = (msg.get("message") or {}).get("model") if isinstance(msg, dict) else None
        if model and model_family(model):
            return model
    return None


def session_model(root, data):
    """Modelo atual da sessão principal: o último SessionStart/troca de modelo; senão o transcript."""
    sid = data.get("session_id") or ""
    if sid:
        saved = read_json(os.path.join(_sessions_dir(root), re.sub(r"[^\w-]", "_", sid) + ".json"))
        if isinstance(saved, dict) and saved.get("model"):
            return saved["model"]
    if data.get("transcript_path"):
        return _model_from_transcript(data["transcript_path"])
    return None


def set_lock_phase(root, lock, phase):
    """Atualiza a fase da trava (feito pelo hook quando uma skill de fase é chamada)."""
    import time as _t
    path = lock.get("_path")
    if not path:
        return
    data = {k: v for k, v in lock.items() if not k.startswith("_")}
    data["phase"] = phase
    data["ts"] = _t.time()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def phase_reminder(cfg, skill, continuing=False):
    """Texto curto com o modelo obrigatório da fase e a autonomia. Vai para o modelo via hook:
    quando a skill carrega (PostToolUse Skill) e a cada mensagem do humano enquanto há uma
    feature ativa (UserPromptSubmit), porque num "segue" a skill não é recarregada."""
    skill = skill if skill.startswith("sdd-") else "sdd-" + skill
    if skill == "sdd-state":
        return ""
    model, origin = effective_model(cfg, skill)
    lines = [f"[sdd-kit] {'Fase em andamento' if continuing else 'Fase'}: {skill}, roda em "
             f"**{model}** ({origin}). Se você não é {model}, é OBRIGATÓRIO fazer o trabalho da "
             f"fase num subagente (ferramenta Agent, model: \"{model}\") — não faça inline."]
    if skill == "sdd-delivery":
        auto = cfg.get("autonomy", "task")
        if auto in ("phase", "acceptance"):
            lines.append(f"Autonomia \"{auto}\": feche TODAS as tasks restantes nesta resposta, "
                         f"cada uma com evidência, sem pedir \"segue\" nem perguntar \"posso "
                         f"seguir?\" entre elas"
                         + ("; depois rode o sdd-acceptance." if auto == "acceptance" else
                            "; pare só quando o delivery terminar."))
        else:
            lines.append("Autonomia \"task\": uma task por resposta, depois pare e espere o ok.")
    if skill == "sdd-backlog":
        lines.append("Ao terminar o tasks.md, chame a skill sdd-analyze (ferramenta Skill) — não "
                     "faça a análise de cabeça.")
    if skill == "sdd-quick":
        lines.append(f"Autonomia do modo leve: \"{cfg.get('quick_autonomy', 'acceptance')}\".")
    return " ".join(lines)


def uses_sdd(root):
    """Só registra eventos em projeto que usa o kit (evita sujar outros repositórios)."""
    return any(os.path.exists(os.path.join(root, p)) for p in (".sdd", "state.md", "specs"))


def emit_event(root, event):
    """Acrescenta um evento em .sdd/events.jsonl. Nunca lança exceção."""
    import time as _t
    try:
        if not uses_sdd(root) or load_config(root).get("events") is False:
            return
        path = os.path.join(root, EVENTS_REL)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path) and os.path.getsize(path) > EVENTS_MAX_BYTES:
            os.replace(path, path + ".1")
        event = dict(event)
        event.setdefault("ts", _t.time())
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")
    except Exception:
        pass


def feature_for_branch(root, branch):
    for lk in all_locks(root):
        if lk.get("branch") == branch:
            return lk.get("feature")
    return None
