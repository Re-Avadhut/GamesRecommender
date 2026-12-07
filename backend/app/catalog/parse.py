"""Turns Steam's free-text requirements into numbers. Anything unreadable
becomes None, which matching treats as unknown."""

import html
import re

from ..hardware import cpu_levels, gpu_tier
from ..models import Game, Requirements
from ..ranking import worth

NOT_GAMES = {"Utilities", "Animation & Modeling", "Design & Illustration", "Video Production",
             "Audio Production", "Software Training", "Photo Editing", "Web Publishing",
             "Game Development", "Education"}
ADULT_ONLY = 3  # Steam content descriptor: "Adult Only Sexual Content"
OS_KEYS = {"windows": ("windows", "pc_requirements"), "macos": ("mac", "mac_requirements"),
           "linux": ("linux", "linux_requirements")}


def to_text(markup: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", markup))).strip()


def sizes_gb(text: str, after: str = "") -> list[float]:
    found = re.findall(r"(\d+(?:[.,]\d+)?)\s*(gb|gib|gig|go|g\b|mb|mib|mo)" + after, text.lower())
    return [float(n.replace(",", ".")) / (1024 if u.startswith("m") else 1) for n, u in found]


def gpu_requirement(text: str | None) -> tuple[int | None, float | None]:
    """(tier, video memory in GB). Listed cards are alternatives: the weakest is enough."""
    if not text:
        return None, None
    low = text.lower()
    vram = min(sizes_gb(low), default=None)
    parts = re.split(r"[/,;|()]|\bor\b|\band\b|\+|\bvs\b", re.sub(r"\((?:r|tm|c)\)|[®™]", " ", low))
    tiers = []
    prefix = ""
    for part in parts:
        part = part.strip()
        # "GTX 1060 / 1650" repeats the prefix implicitly.
        bare = re.fullmatch(r"(\d{3,4})( ?ti| ?super| ?xt)?( \d+ ?gb)?", part)
        tier = gpu_tier(f"{prefix} {part}" if bare and prefix else part)
        if m := re.search(r"\b(gtx|rtx|rx)\b", part):
            prefix = m[1]
        if tier is not None:
            tiers.append(tier)
    if tiers:
        return min(tiers), vram
    if vram is not None:
        return next((t for size, t in ((1, 0), (2, 1), (4, 2), (6, 3)) if vram <= size), 5), vram
    if re.search(r"(direct ?x|dx|d3d|direct3d|feature level)\D{0,12}12|vulkan", low):
        return 1, None
    if re.search(r"direct ?x|\bdx\s?\d|direct3d|opengl|shader|integrated|on ?board|\bany\b|intel hd|"
                 r"metal|3d|\bsm ?\d|1024|1280|compatible|(graphics|video) card", low):
        return 0, None
    return None, None


def requirements(markup: str | None) -> Requirements | None:
    if not markup:
        return None
    fields = {}
    for label, value in re.findall(r"<strong>([^<]*)</strong>(.*?)(?=<strong>|$)", markup, re.S):
        fields.setdefault(label.strip(" :*\xa0").lower(), to_text(value).lstrip(": "))
    pick = lambda *names: next((fields[n] for n in names if fields.get(n)), None)
    cpu = pick("processor", "cpu", "cpu processor", "processor speed")
    ram = pick("memory", "ram", "system ram", "system memory")
    gpu = pick("graphics", "video card", "video", "graphics card", "gpu")

    everything = to_text(markup)
    if cpu or ram or gpu:
        ram_gb = min(sizes_gb(ram), default=None) if ram else None
    else:  # older pages are one run-on sentence
        everything = re.split(r"\brecommended\b", everything, flags=re.I)[0]
        ram_gb = min(sizes_gb(everything, r"\s*(?:of\s*)?(?:system\s*)?(?:ram|memory)"), default=None)
        if m := re.search(r"\b(?:memory|ram):\s*(\S+(?:\s*[mg]b)?)", everything, re.I):
            ram_gb = min(sizes_gb(m[1]), default=ram_gb)
        if cpu_levels(everything) and re.search(r"hz|processor|cpu|core", everything, re.I):
            cpu = everything
        if re.search(r"graphics|video|directx|geforce|radeon|opengl", everything, re.I):
            # Drop RAM and disk sizes so they aren't taken for video memory.
            gpu = re.sub(r"\d+\s*[mg]b\s*(of\s*)?(system\s*)?(ram|memory|hard|disk|free|hdd)", " ", everything, flags=re.I)
            gpu = re.sub(r"(memory|hard dis[ck] space|hard drive|storage):\s*\S+(\s*[mg]b)?", " ", gpu, flags=re.I)
    tier, vram = gpu_requirement(gpu)
    if not (cpu or gpu or ram_gb):
        return None
    return Requirements(
        cpu=cpu and cpu[:160], cpu_level=min(cpu_levels(cpu), default=None), ram=ram_gb,
        gpu=gpu and gpu[:160], gpu_tier=tier, vram=vram,
    )


def price(detail: dict) -> str | None:
    if detail.get("is_free"):
        return "Free"
    return (detail.get("price_overview") or {}).get("final_formatted")


def to_game(appid: int, positive: int, negative: int, detail: dict) -> Game | None:
    """A Game, or None if it's software, unreleased, adult-only or no longer sold."""
    genres = [g["description"] for g in detail.get("genres", [])]
    descriptors = (detail.get("content_descriptors") or {}).get("ids") or []
    cost = price(detail)
    if (
        detail.get("type") != "game"
        or NOT_GAMES & set(genres)
        or (detail.get("release_date") or {}).get("coming_soon")
        or ADULT_ONLY in descriptors
        or (cost is None and not detail.get("packages"))
    ):
        return None

    minimum, recommended, platforms = {}, {}, []
    for os, (platform, key) in OS_KEYS.items():
        if not (detail.get("platforms") or {}).get(platform):
            continue
        platforms.append(os)
        # Steam sends [] instead of {} when there are none.
        raw = detail.get(key) or {}
        if found := requirements(raw.get("minimum")):
            minimum[os] = found
        if found := requirements(raw.get("recommended")):
            recommended[os] = found

    total = positive + negative
    return Game(
        id=appid,
        title=html.unescape(detail["name"]),
        description=html.unescape(detail.get("short_description", "")),
        image=detail.get("header_image"),
        url=f"https://store.steampowered.com/app/{appid}/",
        genres=genres,
        price=cost,
        metacritic=(detail.get("metacritic") or {}).get("score"),
        reviews=total,
        positive=round(100 * positive / total) if total else 0,
        score=worth(positive, negative),
        platforms=platforms,
        minimum=minimum,
        recommended=recommended,
    )
