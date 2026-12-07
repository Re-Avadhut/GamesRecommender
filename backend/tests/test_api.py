import pytest
from fastapi.testclient import TestClient

from app import main
from app.models import Requirements
from test_matching import game

client = TestClient(main.app)
PC = {"cpu": "i5-12400", "threads": 12, "ram": 16, "gpu": "RTX 3060", "os": "windows"}


@pytest.fixture(autouse=True)
def catalog(monkeypatch):
    c = main.Catalog()
    c.games = [
        game(id=1, title="Great", score=95, genres=["RPG"]),
        game(id=2, title="Good", score=85, genres=["Action"]),
        game(id=3, title="Bad", score=40),
        game(id=4, title="Heavy", score=99, minimum={"windows": Requirements(ram=64)}),
    ]
    monkeypatch.setattr(c, "get", lambda: c)
    monkeypatch.setattr(main, "catalog", c)
    return c


def ask(**query):
    response = client.post("/api/recommendations", json={"specs": PC} | query)
    assert response.status_code == 200, response.text
    return response.json()


def titles(result):
    return [(r["rank"], r["game"]["title"]) for r in result["items"]]


def test_default_is_playable_and_worthwhile():
    result = ask()
    assert titles(result) == [(1, "Great"), (2, "Good")]
    assert result["counts"]["playable"] == 2
    assert result["counts"]["wont-run"] == 1
    assert result["catalogSize"] == 4


def test_filters_keep_rank():
    assert titles(ask(genre="Action")) == [(2, "Good")]
    assert titles(ask(search="goo")) == [(2, "Good")]
    assert titles(ask(verdict="wont-run")) == [(1, "Heavy")]
    assert titles(ask(minScore=0))[-1] == (3, "Bad")


def test_paging():
    result = ask(offset=1, limit=1)
    assert titles(result) == [(2, "Good")] and result["total"] == 2


def test_empty_catalog(catalog):
    catalog.games = []
    assert ask()["catalogSize"] == 0


def test_simple_endpoints():
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/catalog").json()["games"] == 4
    assert [g["title"] for g in client.get("/api/games?limit=2").json()] == ["Heavy", "Great"]


def test_scanner(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "SCANNER", tmp_path / "x.exe")
    assert client.get("/api/scanner").status_code == 404
    main.SCANNER.write_bytes(b"MZ")
    assert client.get("/api/scanner").content == b"MZ"


def test_unknown_specs_are_accepted():
    ask(specs={"os": "other"})


@pytest.mark.parametrize("bad", [{"threads": 0}, {"ram": -1}, {"os": "beos"}, {"gpu": "x" * 501}, {"vram": 0}])
def test_invalid_specs_are_rejected(bad):
    assert client.post("/api/recommendations", json={"specs": PC | bad}).status_code == 422
