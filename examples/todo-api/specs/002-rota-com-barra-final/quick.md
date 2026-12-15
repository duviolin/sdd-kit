# QUICK — Rota com barra final devolve 404

- **ID:** 002-rota-com-barra-final
- **Modo:** leve (sdd-quick)
- **Branch:** fix/rota-com-barra-final
- **Data:** 2026-12-15
- **Veredito:** pronto

## Problema

`GET /tasks/` (com barra no fim) e `GET /tasks?x=1` devolvem `404 not_found`, mas deviam se
comportar como `/tasks`. Clientes HTTP e proxies acrescentam a barra ou query string com
frequência. Reproduz com `curl -s localhost:8000/tasks/`.

**Pronto quando:** `/tasks/` e `/tasks?…` respondem igual a `/tasks` em `GET` e `POST`.

## Vermelho (antes)

```
$ python3 -m pytest -q -k q002
E       AssertionError: assert (404, {'error': 'not_found'}) == (200, [{'id':...one': False}])
1 failed, 11 deselected in 0.04s
```

## Correção

| Arquivo | Mudança |
|---------|---------|
| `todo/api.py` | normaliza o caminho (tira query string e barra final) antes de rotear |

## Verde (depois)

```
$ python3 -m pytest -q -k q002
1 passed, 11 deselected in 0.03s
$ python3 -m pytest -q
12 passed in 0.04s
```

## Gates do projeto

- Segurança (`.sdd/gates/seguranca.md`): entrada externa validada → ok, o caminho só é
  normalizado e comparado com uma rota fixa; nenhum dado novo chega ao domínio. Segredo no
  código → n/a. Erro sem detalhe interno → ok, continua `404 not_found`.

## Registro

- Triagem: bug, 1 arquivo de código, sem mudança de contrato (só passa a aceitar variações da
  mesma rota), provado por um teste.
- Achados fora do escopo: nenhum.
