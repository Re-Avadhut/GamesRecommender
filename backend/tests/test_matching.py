import pytest

from app.matching import evaluate, evaluate_all
from app.models import Game, Requirements, Specs
from app.ranking import worth


def game(**changes):
    base = dict(
        id=1, title="G", description="", image=None, url="", genres=[], price=None, metacritic=None,
        reviews=1, positive=1, score=80, platforms=["windows"],
        minimum={"windows": Requirements(cpu="i5-2400", cpu_level=3, ram=8, gpu="GTX 1060", gpu_tier=3, vram=6)},
        recommended={"windows": Requirements(ram=16, gpu="RTX 3060", gpu_tier=6)},
    )
    return Game(**(base | changes))


def specs(**changes):
    base = dict(cpu="Intel Core i5-2400", threads=4, ram=8, gpu="GTX 1060", vram=6, os="windows")
    return Specs(**(base | changes))


@pytest.mark.parametrize("changes, verdict", [
    ({}, "runs"),  # exactly the minimum
    ({"ram": 16, "gpu": "RTX 3060"}, "runs-well"),
    ({"ram": 16}, "runs"),  # only part of recommended
    ({"gpu": "Intel UHD + RTX 3060", "ram": 16}, "runs-well"),
    ({"cpu": "Core 2 Duo E6600"}, "wont-run"), ({"ram": 4}, "wont-run"),
    ({"gpu": "GTX 1050"}, "wont-run"), ({"vram": 3}, "wont-run"), ({"os": "linux"}, "wont-run"),
    ({"vram": None}, "runs"),
    ({"cpu": None}, "runs"), ({"cpu": None, "threads": 2}, "wont-run"),
    ({"cpu": None, "threads": None}, "might-run"), ({"ram": None}, "might-run"),
    ({"gpu": None}, "might-run"), ({"gpu": "potato"}, "might-run"),
    ({"gpu": None, "ram": 2}, "wont-run"),  # a failure outranks an unknown
    ({"ram": 4, "ram_estimated": True}, "wont-run"),
])
def test_verdict(changes, verdict):
    assert evaluate(game(), specs(**changes)).verdict == verdict


def test_estimated_ram_shortfall_is_unknown():
    g = game(minimum={"windows": Requirements(ram=12)})
    assert evaluate(g, specs(ram=8, ram_estimated=True)).verdict == "might-run"
    assert evaluate(g, specs(ram=8)).verdict == "wont-run"


def test_integrated_graphics_skip_the_video_memory_check():
    g = game(minimum={"windows": Requirements(ram=4, gpu="Iris Xe", gpu_tier=1, vram=2)})
    r = evaluate(g, specs(gpu="Intel(R) Iris(R) Xe Graphics", vram=0.5))
    assert r.verdict == "runs"


def test_no_requirements_might_run():
    assert evaluate(game(minimum={}, recommended={}), specs()).verdict == "might-run"


def test_unreadable_requirement_might_run():
    g = game(minimum={"windows": Requirements(ram=4, gpu="a nice one")})
    assert evaluate(g, specs()).verdict == "might-run"


def test_sorted_by_score():
    games = [game(id=i, title=t, score=s) for i, (t, s) in enumerate([("B", 80), ("C", 95), ("A", 80)])]
    assert [r.game.title for r in evaluate_all(games, specs())] == ["C", "A", "B"]


def test_worth_prefers_many_reviews():
    assert worth(194_000, 6_000) > worth(30, 0) > worth(1, 0)
    assert worth(0, 0) == 50
    assert worth(90_000, 10_000) > worth(70_000, 30_000)
