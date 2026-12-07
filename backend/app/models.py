from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

OS = Literal["windows", "macos", "linux", "other"]
Status = Literal["pass", "fail", "unknown"]
Verdict = Literal["runs-well", "runs", "might-run", "wont-run"]


class CamelModel(BaseModel):
    """snake_case in Python, camelCase in JSON."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class Specs(CamelModel):
    """The visitor's PC. None means unknown."""

    cpu: Annotated[str, Field(max_length=200)] | None = None
    threads: Annotated[int, Field(ge=1, le=1024)] | None = None
    ram: Annotated[float, Field(gt=0, le=4096)] | None = None
    # True when the browser reported `ram`: it rounds and caps the real value.
    ram_estimated: bool = False
    gpu: Annotated[str, Field(max_length=500)] | None = None  # "A + B" for several
    vram: Annotated[float, Field(gt=0, le=1024)] | None = None
    os: OS = "other"


class Requirements(CamelModel):
    """Steam's text, plus what we could read from it."""

    cpu: str | None = None
    cpu_level: float | None = None
    ram: float | None = None
    gpu: str | None = None
    gpu_tier: int | None = None
    vram: float | None = None


class GameSummary(CamelModel):
    id: int
    title: str
    description: str
    image: str | None
    url: str
    genres: list[str]
    price: str | None
    metacritic: int | None
    reviews: int
    positive: int
    score: float
    platforms: list[OS]


class Game(GameSummary):
    minimum: dict[OS, Requirements] = {}
    recommended: dict[OS, Requirements] = {}


class Check(CamelModel):
    name: str
    actual: str
    minimum: str
    minimum_status: Status
    recommended: str | None = None
    recommended_status: Status | None = None


class Recommendation(CamelModel):
    rank: int = 0
    game: GameSummary
    verdict: Verdict
    checks: list[Check]


class Query(CamelModel):
    specs: Specs
    verdict: Literal["playable"] | Verdict = "playable"
    genre: str | None = None
    search: Annotated[str, Field(max_length=100)] = ""
    min_score: Annotated[float, Field(ge=0, le=100)] = 70
    offset: Annotated[int, Field(ge=0)] = 0
    limit: Annotated[int, Field(ge=1, le=100)] = 24


class Results(CamelModel):
    catalog_size: int
    total: int
    counts: dict[str, int]
    genres: list[str]
    items: list[Recommendation]
