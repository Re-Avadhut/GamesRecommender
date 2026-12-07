import time
from collections import Counter
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query as Param
from fastapi.responses import FileResponse

from .catalog import parse, store
from .matching import evaluate_all
from .models import Game, GameSummary, Query, Results

BACKEND = Path(__file__).resolve().parents[1]
DIST = BACKEND.parent / "frontend" / "dist"
SCANNER = BACKEND / "downloads" / "pc-scan.exe"

app = FastAPI(title="PC Game Recommender")


class Catalog:
    """The parsed games, reloaded at most once a minute when the database changes."""

    def __init__(self):
        self.games: list[Game] = []
        self.updated: float | None = None
        self._mtime = None
        self._checked = float("-inf")

    def get(self) -> "Catalog":
        now = time.monotonic()
        if now - self._checked < 60 and self.games:
            return self
        self._checked = now
        mtime = store.DB_PATH.stat().st_mtime if store.DB_PATH.exists() else None
        if mtime != self._mtime:
            rows = store.load(store.DB_PATH)
            parsed = (parse.to_game(a, p, n, d) for a, p, n, _, d in rows)
            self.games = [g for g in parsed if g]
            self.updated = max((t for _, _, _, t, _ in rows), default=None)
            self._mtime = mtime
        return self


catalog = Catalog()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/catalog")
def catalog_info() -> dict[str, float | None]:
    c = catalog.get()
    return {"games": len(c.games), "updated": c.updated}


@app.get("/api/games")
def games(offset: int = Param(0, ge=0), limit: int = Param(50, ge=1, le=200)) -> list[GameSummary]:
    ranked = sorted(catalog.get().games, key=lambda g: -g.score)
    return ranked[offset : offset + limit]


@app.post("/api/recommendations")
def recommendations(q: Query) -> Results:
    all_games = catalog.get().games
    results = [r for r in evaluate_all(all_games, q.specs) if r.game.score >= q.min_score]
    genres = sorted({g for r in results for g in r.game.genres})

    def wanted(r):
        return r.verdict != "wont-run" if q.verdict == "playable" else r.verdict == q.verdict

    # Ranks come before genre and search, so they mean the same thing while filtering.
    for rank, r in enumerate(filter(wanted, results), 1):
        r.rank = rank

    term = q.search.strip().lower()
    matching = [r for r in results
                if term in r.game.title.lower() and (not q.genre or q.genre in r.game.genres)]
    counts = Counter(r.verdict for r in matching)
    counts["playable"] = len(matching) - counts["wont-run"]
    shown = [r for r in matching if wanted(r)]
    return Results(catalog_size=len(all_games), total=len(shown), counts=dict(counts), genres=genres,
                   items=shown[q.offset : q.offset + q.limit])


@app.get("/api/scanner")
def scanner() -> FileResponse:
    if not SCANNER.exists():
        raise HTTPException(404, "The scanner hasn't been built. Run scanner/build.ps1.")
    return FileResponse(SCANNER, filename="pc-scan.exe", media_type="application/octet-stream")


# Only present after `npm run build`; in development Vite serves the frontend.
if DIST.is_dir():
    app.frontend("/", directory=DIST)
