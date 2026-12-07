"""Decides how well a PC meets a game's requirements."""

from .hardware import best_gpu, cpu_levels, is_integrated, threads_for
from .models import Check, Game, GameSummary, Recommendation, Requirements, Specs, Status, Verdict

OS_NAMES = {"windows": "Windows", "macos": "macOS", "linux": "Linux", "other": "Other"}
CPU_TOLERANCE = 0.9  # CPU levels are approximate, so forgive near misses


def _compare(actual: float | None, required: float | None) -> Status:
    if actual is None or required is None:
        return "unknown"
    return "pass" if actual >= required else "fail"


def _ram(specs: Specs, required: float) -> Status:
    status = _compare(specs.ram, required)
    # Browsers round to a power of two and cap (often at 8 GB), so an estimated
    # shortfall is only certain when it's well below both.
    if status == "fail" and specs.ram_estimated and (specs.ram >= 8 or required <= specs.ram * 1.5):
        return "unknown"
    return status


def _size(gb: float) -> str:
    return f"{gb:g} GB" if gb >= 1 else f"{gb * 1024:.0f} MB"


class _PC:
    def __init__(self, specs: Specs):
        self.specs = specs
        self.gpu, self.gpu_tier = best_gpu(specs.gpu)
        levels = cpu_levels(specs.cpu)
        self.cpu_level = max(levels) if levels else None
        # Integrated graphics borrow system RAM, so their own figure means little.
        self.vram = None if is_integrated(self.gpu) else specs.vram

    def check(self, req: Requirements) -> dict[str, tuple[str, Status]]:
        """Requirement text and status for each thing the game asks for."""
        out = {}
        if req.cpu:
            if self.cpu_level is not None and req.cpu_level is not None:
                status = _compare(self.cpu_level, req.cpu_level * CPU_TOLERANCE)
            else:
                status = _compare(self.specs.threads, req.cpu_level and threads_for(req.cpu_level))
            out["Processor"] = (req.cpu, status)
        if req.ram:
            out["Memory"] = (_size(req.ram), _ram(self.specs, req.ram))
        if req.gpu:
            out["Graphics"] = (req.gpu, _compare(self.gpu_tier, req.gpu_tier))
        # An older faster card can have less memory than asked, so only count a
        # clear shortfall, and only when the memory is known.
        if req.vram and self.vram:
            out["Video memory"] = (_size(req.vram), _compare(self.vram, req.vram * 0.9))
        return out

    def actual(self, name: str) -> str:
        s = self.specs
        if name == "Processor":
            return s.cpu or (f"{s.threads} threads" if s.threads else "Unknown")
        if name == "Memory":
            return _size(s.ram) + (" (estimated)" if s.ram_estimated else "") if s.ram else "Unknown"
        if name == "Graphics":
            return self.gpu or "Unknown"
        return _size(self.vram) if self.vram else "Shared"


def evaluate(game: Game, specs: Specs, pc: _PC | None = None) -> Recommendation:
    pc = pc or _PC(specs)
    supported = specs.os in game.platforms
    checks = [Check(
        name="Operating system",
        actual=OS_NAMES[specs.os],
        minimum=", ".join(OS_NAMES[o] for o in game.platforms),
        minimum_status="pass" if supported else "fail",
    )]
    low_req = game.minimum.get(specs.os)
    high_req = game.recommended.get(specs.os)
    low = pc.check(low_req) if low_req else {}
    high = pc.check(high_req) if high_req else {}
    for name in ("Processor", "Memory", "Graphics", "Video memory"):
        if name not in low and name not in high:
            continue
        text, status = low.get(name, ("Not listed", "pass"))
        rec_text, rec_status = high.get(name, (None, None))
        checks.append(Check(name=name, actual=pc.actual(name), minimum=text, minimum_status=status,
                            recommended=rec_text, recommended_status=rec_status))

    statuses = {c.minimum_status for c in checks}
    verdict: Verdict
    if "fail" in statuses:
        verdict = "wont-run"
    elif "unknown" in statuses or not ({"Memory", "Graphics"} & low.keys()):
        verdict = "might-run"
    elif {"Memory", "Graphics"} <= high.keys() and all(s == "pass" for _, s in high.values()):
        verdict = "runs-well"
    else:
        verdict = "runs"
    return Recommendation(game=GameSummary.model_validate(game.model_dump()), verdict=verdict, checks=checks)


def evaluate_all(games: list[Game], specs: Specs) -> list[Recommendation]:
    """Every game, most worth playing first."""
    pc = _PC(specs)
    results = [evaluate(game, specs, pc) for game in games]
    return sorted(results, key=lambda r: (-r.game.score, r.game.title.lower()))
