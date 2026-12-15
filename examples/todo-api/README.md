# todo-api — exemplo de uma trilha SDD completa

Projeto pequeno para quem chega ao sdd-kit **ver o resultado** antes de instalar: uma API de
tarefas em Python puro e a trilha inteira de uma feature, do pedido ao veredito.

## O que olhar, na ordem

1. [`constitution.md`](constitution.md) — as regras que toda feature herda.
2. [`architecture.md`](architecture.md) — o que o sistema é hoje.
3. [`specs/001-criar-e-listar-tarefas/requirements.md`](specs/001-criar-e-listar-tarefas/requirements.md) — o pedido em EARS, aprovado por um humano.
4. [`design.md`](specs/001-criar-e-listar-tarefas/design.md) — como fazer, arquivo a arquivo.
5. [`tasks.md`](specs/001-criar-e-listar-tarefas/tasks.md) — cada task com o vermelho e o verde colados.
6. [`acceptance.md`](specs/001-criar-e-listar-tarefas/acceptance.md) — o veredito contra o diff.
7. [`state.md`](state.md) — onde o trabalho está agora (curto); o passado fica em
   [`specs/HISTORY.md`](specs/HISTORY.md).
8. [`.sdd/config.json`](.sdd/config.json) — este projeto liga "use o kit" (`require_sdd`),
   "merge só com palavra do humano" (`merge_guard`) e a spec viva (`living_docs`).
9. [`specs/002-rota-com-barra-final/quick.md`](specs/002-rota-com-barra-final/quick.md) — um bug
   pelo **modo leve**: um parágrafo, vermelho, correção, verde e o gate de segurança.
10. [`.sdd/gates/seguranca.md`](.sdd/gates/seguranca.md) — um gate do projeto (extensão sem
    editar o kit).
11. [`docs/features/tarefas.md`](docs/features/tarefas.md) — a spec viva: como a capacidade
    funciona hoje, atualizada a cada aceite.

## Rodar

```bash
cd examples/todo-api
python3 -m pytest -q          # os testes que provam a spec 001
python3 -m todo.api           # sobe em http://127.0.0.1:8000/tasks
curl -s -XPOST localhost:8000/tasks -d '{"title":"Comprar pão"}'
```

## Refazer a trilha você mesmo

Abra o Claude Code nesta pasta com o sdd-kit instalado e peça, por exemplo:
"quero marcar uma tarefa como concluída". O `sdd-requirements` vai criar a spec `002` e parar
para a sua aprovação.
