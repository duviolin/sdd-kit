"""Testes da spec 001 — criar e listar tarefas (CA1..CA4)."""
import json

import pytest

from todo.api import App


@pytest.fixture
def app():
    return App()


def post(app, body):
    return app.handle("POST", "/tasks", json.dumps(body).encode())


def test_ca1_cria_tarefa_e_devolve_201(app):
    status, body = post(app, {"title": "Comprar pão"})
    assert status == 201
    assert body == {"id": 1, "title": "Comprar pão", "done": False}


def test_ca2_lista_tarefas_na_ordem_de_criacao(app):
    post(app, {"title": "A"})
    post(app, {"title": "B"})
    status, body = app.handle("GET", "/tasks", b"")
    assert status == 200
    assert [t["title"] for t in body] == ["A", "B"]


def test_ca2_lista_vazia(app):
    assert app.handle("GET", "/tasks", b"") == (200, [])


@pytest.mark.parametrize("title", ["", "   ", None, 42])
def test_ca3_titulo_invalido_devolve_400(app, title):
    status, body = post(app, {"title": title})
    assert status == 400
    assert body["error"] == "title_required"
    assert app.handle("GET", "/tasks", b"")[1] == []


def test_ca3_titulo_no_limite_de_120_passa(app):
    assert post(app, {"title": "x" * 120})[0] == 201


def test_ca3_titulo_acima_de_120_devolve_400(app):
    status, body = post(app, {"title": "x" * 121})
    assert (status, body["error"]) == (400, "title_too_long")


def test_ca4_json_invalido_devolve_400(app):
    status, body = app.handle("POST", "/tasks", b"{nao json")
    assert (status, body["error"]) == (400, "invalid_json")


def test_rota_desconhecida_devolve_404(app):
    assert app.handle("GET", "/nada", b"")[0] == 404


# ---- quick 002: barra final na rota ------------------------------------------------------------

def test_q002_barra_final_e_query_string_sao_aceitas(app):
    post(app, {"title": "A"})
    assert app.handle("GET", "/tasks/", b"") == (200, [{"id": 1, "title": "A", "done": False}])
    assert app.handle("GET", "/tasks?x=1", b"")[0] == 200
    assert app.handle("POST", "/tasks/", b'{"title": "B"}')[0] == 201
