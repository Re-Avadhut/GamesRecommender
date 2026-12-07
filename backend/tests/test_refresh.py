from contextlib import closing

import pytest

from app.catalog import refresh, store


class Steam:
    """Fake SteamSpy and Steam store."""

    def __init__(self, fail=()):
        self.fail, self.fetched = list(fail), []

    def __call__(self, url):
        if "steamspy" in url:
            return {str(i): {"appid": i, "name": f"g{i}", "positive": 9, "negative": 1} for i in (1, 2, 3)}
        if self.fail:
            error = self.fail.pop(0)
            if error is None:
                return None
            raise error
        appid = url.split("appids=")[1].split("&")[0]
        self.fetched.append(int(appid))
        if appid == "3":
            return {appid: {"success": False}}
        return {appid: {"success": True, "data": {"name": f"g{appid}", "junk": 1}}}


@pytest.fixture
def path(tmp_path):
    return tmp_path / "games.db"


def run(path, steam, **kw):
    sleeps = []
    with closing(store.connect(path)) as db:
        refresh.refresh(db, 3, get=steam, sleep=sleeps.append, **kw)
    return sleeps


def test_saves_pages_and_skips_fresh_ones(path):
    steam = Steam()
    run(path, steam)
    assert steam.fetched == [1, 2, 3]
    assert [(r[0], r[4]) for r in store.load(path)] == [(1, {"name": "g1"}), (2, {"name": "g2"})]
    run(path, steam)
    assert steam.fetched == [1, 2, 3]


def test_refetches_after_a_week(path):
    import time
    steam = Steam()
    run(path, steam)
    run(path, steam, now=lambda: time.time() + refresh.WEEK + 1)
    assert len(steam.fetched) == 6


def test_waits_out_rate_limits(path):
    sleeps = run(path, Steam([refresh.RateLimited(), None]))
    assert sleeps[:2] == [60, 120]
    assert len(store.load(path)) == 2


def test_stops_when_rate_limits_persist(path):
    run(path, Steam([refresh.RateLimited()] * 5))
    assert store.load(path) == []


def test_network_error_skips_one_game(path):
    run(path, Steam([OSError("down")]))
    assert [r[0] for r in store.load(path)] == [2]
