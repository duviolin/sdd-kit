#!/usr/bin/env python3
"""sdd-prompt — UserPromptSubmit hook do sdd-kit.

Com `merge_guard: true` em `.sdd/config.json`, quando o HUMANO escreve uma das `merge_words`
("mergeia", "pode mergear"…), grava `.sdd/merge-approval` com a hora. O sdd-guard libera o
merge por `merge_approval_minutes` a partir daí. Como o hook roda sobre o texto que a pessoa
digitou, o modelo não consegue produzir essa autorização sozinho.

Nunca bloqueia o prompt: sai sempre com 0.
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _sddlib as L  # noqa: E402


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    root = L.project_root(data.get("cwd"))
    cfg = L.load_config(root)
    if not cfg.get("merge_guard"):
        sys.exit(0)
    if L.is_machine_prompt(data.get("prompt") or ""):
        sys.exit(0)  # relatório de subagente / notificação: não é palavra do humano
    prompt = (data.get("prompt") or "").lower()
    for word in cfg.get("merge_words") or []:
        if re.search(r"(?<!\w)" + re.escape(word.lower()) + r"(?!\w)", prompt):
            try:
                os.makedirs(os.path.join(root, ".sdd"), exist_ok=True)
                with open(os.path.join(root, ".sdd", "merge-approval"), "w", encoding="utf-8") as fh:
                    json.dump({"ts": time.time(), "word": word}, fh)
                print(f"[sdd-kit] autorização de merge registrada (\"{word}\"), "
                      f"válida por {cfg.get('merge_approval_minutes', 30)} min.")
            except OSError:
                pass
            break
    sys.exit(0)


if __name__ == "__main__":
    main()
