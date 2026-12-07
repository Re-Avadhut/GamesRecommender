"""Rough performance estimates from hardware names. These are not benchmarks.

GPU tiers:
  0  old integrated or pre-2010 cards (Intel HD, GeForce 8800)
  1  modern integrated / entry level (Iris Xe, UHD, GTX 750, GTX 1050)
  2  GTX 1050 Ti, GTX 1650, RX 570, Radeon 780M, Apple M1
  3  GTX 1060, RX 580, Arc A380
  4  GTX 1660, RX 5500 XT, Arc A580
  5  GTX 1070, RTX 2060, RTX 3050, RX 6600
  6  RTX 2070, RTX 3060, RX 5700 XT, RX 7600
  7  RTX 3070, RTX 4060, RX 6700 XT, Arc B580
  8  RTX 3080, RTX 4070, RX 6800 XT, RX 7800 XT
  9  RTX 4080, RTX 5080, RX 7900 XTX, RX 9070
"""

import re

# Model number -> (tier, tier with a Ti / Super / XT suffix)
RTX = {
    2050: (4, 4), 2060: (5, 5), 2070: (6, 6), 2080: (6, 7),
    3050: (5, 5), 3060: (6, 7), 3070: (7, 7), 3080: (8, 8), 3090: (8, 9),
    4050: (6, 6), 4060: (7, 7), 4070: (8, 9), 4080: (9, 9), 4090: (9, 9),
    5050: (6, 6), 5060: (7, 8), 5070: (8, 9), 5080: (9, 9), 5090: (9, 9),
}
GTX = {
    1050: (1, 2), 1060: (3, 3), 1070: (5, 5), 1080: (5, 6),
    1630: (2, 2), 1650: (2, 3), 1660: (4, 4),
}
RX = {
    5300: (2, 2), 5500: (4, 4), 5600: (5, 5), 5700: (6, 6),
    6300: (2, 2), 6400: (3, 3), 6500: (3, 3), 6600: (5, 6), 6650: (6, 6), 6700: (6, 7),
    6750: (7, 7), 6800: (8, 8), 6900: (8, 8), 6950: (8, 8),
    7600: (6, 6), 7700: (7, 8), 7800: (8, 8), 7900: (9, 9),
    9060: (7, 7), 9070: (9, 9),
}


def _clean(name: str) -> str:
    name = re.sub(r"\((?:r|tm|c|0x[0-9a-f]+)\)|[®™©]", " ", name.lower())
    # Hyphens join model numbers ("i5-8400", "R9-280").
    return re.sub(r"[\s\-\u2010-\u2013_]+", " ", name)


def _nvidia(n: str) -> int | None:
    if m := re.search(r"\b(?:rtx|gtx|geforce|nvidia) ?(\d{4})(?!\d) ?(ti|super)?", n):
        num = int(m[1])
        tiers = RTX.get(num) or GTX.get(num)
        if tiers:
            tier = tiers[bool(m[2])]
            # Laptop versions of recent cards are about a tier slower.
            return tier - 1 if "laptop" in n and num >= 3060 else tier
        if "rtx" in n:
            return 5
    if m := re.search(r"\bmx ?(\d{3})\b", n):
        return 2 if int(m[1]) >= 450 else 1
    if re.search(r"\bgt ?10[13]0\b", n):
        return 1
    # "GeForce 780" and "780 GTX" are common ways to write GTX 780.
    n = re.sub(r"\b([4-9]\d\d) ?gtx\b", r"gtx \1", n)
    if m := re.search(r"\b(?:gtx|geforce|nvidia) ?([2-9]\d\d)(m)?(?: ?(ti))?\b(?! ?gts?\b)", n):
        num = int(m[1])
        ladder = [(980, 4), (970, 3), (950, 2), (900, 1), (780, 3), (760, 2),
                  (750, 1), (670, 2), (660, 1), (600, 0), (570, 1), (500, 0), (470, 1)]
        if num == 560 and m[3]:
            return 1
        tier = next((t for floor, t in ladder if num >= floor), 0)
        return max(tier - 1, 0) if m[2] else tier
    if re.search(r"\b(gt|gts|gs) ?\d{3}m?\b|\b(geforce|nvidia) ?(fx ?|g ?)?\d{2,4}"
                 r"|\b[6-9]\d00 ?(gt|gs|gtx|gts|gso)\b|\bgeforce ?[2-4]\b", n):
        return 0
    return None


def _amd(n: str) -> int | None:
    if m := re.search(r"\brx ?(\d{4})(?!\d) ?(xtx?)?", n) or re.search(r"\bradeon (\d{4}) ?(xtx?)\b", n):
        if tiers := RX.get(int(m[1])):
            return tiers[bool(m[2])]
        if "rx" in n:
            return 5
    if re.search(r"\bvega ?(56|64)\b", n):
        return 5
    if re.search(r"\bradeon vii\b", n):
        return 6
    if m := re.search(r"\brx ?([45]\d0)", n):
        rank = int(m[1]) % 100
        return 3 if rank >= 80 else 2 if rank == 70 else 1 if rank >= 50 else 0
    if re.search(r"\br9 (fury|nano)\b", n):
        return 4
    if m := re.search(r"\br9 ?(m)?(\d)(\d0|\d5)x?\b", n):
        rank = int(m[3])
        tier = 3 if rank >= 90 else 2 if rank >= 80 else 1
        return tier - 1 if m[1] else tier
    if m := re.search(r"\br7 ?(\d{3})", n):
        return 1 if int(m[1]) % 100 >= 60 else 0
    if m := re.search(r"\b(?:hd|radeon) ?(\d{4})", n):
        num = int(m[1])
        if 7950 <= num <= 7990:
            return 2
        return 1 if 7750 <= num < 7950 or 6850 <= num <= 6990 or 5850 <= num <= 5990 else 0
    if m := re.search(r"\bradeon (\d{3})m\b", n):
        num = int(m[1])
        return 0 if num < 660 and num % 100 < 40 else 2 if num % 100 >= 60 else 1
    if re.search(r"\b80[56]0s\b", n):
        return 5
    if re.search(r"\bradeon (rx )?(vega|graphics)\b|\bvega ?\d{1,2}\b", n):
        return 1
    if re.search(r"\bradeon r[2-7]\b|\bradeon x\d{3,4}|\bradeon hd\b", n):
        return 0
    return None


def _intel(n: str) -> int | None:
    if m := re.search(r"\barc ?(a|b)(\d)(\d)\d", n):
        if m[1] == "b":
            return 7 if m[3] == "8" else 6
        if m[2] == "3":
            return 2 if m[3] == "1" else 3
        return 4 if m[2] == "5" else 5
    if re.search(r"\barc\b", n):
        return 2
    if re.search(r"\biris xe\b|\buhd\b|\bintel graphics\b", n):
        return 1
    if re.search(r"\biris\b|\bhd ?graphics\b|\bintel (integrated )?hd|\bhd ?\d{3,4}\b|\bgma\b", n):
        return 0
    return None


def _apple(n: str) -> int | None:
    if m := re.search(r"\b(?:apple )?m([1-9])\b( pro| max| ultra)?", n):
        if m[2]:
            return 4 if m[2] == " pro" else 6
        return 2 if int(m[1]) < 3 else 3
    return None


def gpu_tier(name: str | None) -> int | None:
    """Tier of one GPU name, or None if it isn't recognized."""
    if not name:
        return None
    n = _clean(name)
    # Firefox reports a stand-in model ("GeForce GTX 980, or similar").
    if "or similar" in n:
        return None
    for rule in (_nvidia, _apple):
        if (tier := rule(n)) is not None:
            return tier
    # "HD 4000" alone is ambiguous, so let Intel names reach only Intel rules.
    return _intel(n) if re.search(r"\bintel\b|\barc\b|\buhd\b|\biris\b", n) else _amd(n)


def best_gpu(names: str | None) -> tuple[str | None, int | None]:
    """The fastest GPU in a "A + B" list, as (name, tier)."""
    best = (names, None)
    for name in re.split(r"\s\+\s", names or ""):
        tier = gpu_tier(name)
        if tier is not None and (best[1] is None or tier > best[1]):
            best = (name, tier)
    return best


def is_integrated(name: str | None) -> bool:
    if not name:
        return False
    n = _clean(name)
    if re.search(r"\bintel\b|\buhd\b|\biris\b", n):
        return not re.search(r"\barc ?[ab]\d", n)
    return bool(
        re.search(r"\bapple m\d|\bradeon (rx )?(vega \d{1,2} )?graphics\b|\bradeon \d{3}m\b", n)
        or (re.search(r"\bvega ?\d{1,2}\b", n) and not re.search(r"\bvega ?(56|64)\b", n))
    )


# --- CPU -------------------------------------------------------------------

def _core_level(family: int, model: str, suffix: str) -> float:
    digits = len(model)
    if not model:
        gen = 2
    elif digits <= 3:
        gen = 1
    elif digits == 5 or model[0] == "1":
        gen = int(model[:2])
    else:
        gen = int(model[0])
    level = {3: 2, 5: 3, 7: 4, 9: 5.5}[family] * (0.76 + 0.12 * gen)
    if gen >= 8:
        level *= 1.5  # core counts went up
    if gen >= 12:
        level *= 1.3
    if suffix.startswith(("u", "y", "g")):
        return level * 0.6
    return level * 0.9 if suffix.startswith("h") else level


def _ryzen_level(family: int, model: str, suffix: str) -> float:
    gen = int(model[0]) if model else 1
    level = {3: 4.2, 5: 6, 7: 7.5, 9: 9.5}[family] * (0.86 + 0.14 * gen)
    if suffix.startswith("u"):
        return level * 0.6
    return level * 0.9 if suffix.startswith("h") else level


def cpu_levels(text: str | None) -> list[float]:
    """Estimated level of each CPU named in the text. An i5-2400 is 3, a
    Ryzen 5 1600 is 6 and an i5-12400 is about 13."""
    if not text:
        return []
    n = _clean(text)
    found = [_core_level(int(f), m, s)
             for f, m, s in re.findall(r"\bi([3579])(?: ?(\d{3,5})([a-z]*))?\b", n)]
    found += [_ryzen_level(int(f), m, s)
              for f, m, s in re.findall(r"\b(?:ryzen|r)(?: ai)? ?([3579])(?: pro)?(?: ?(\d{4})([a-z]*))?\b", n)
              if m or "ryzen" in n]
    found += [{"4": 2.5, "6": 3.0}.get(d, 3.5) for d in re.findall(r"\bfx ?(\d)\d{3}", n)]
    found += [10.0 for _ in re.findall(r"\bcore ultra\b", n)]
    found += [8.0 for _ in re.findall(r"\bapple m\d", n)]
    for pattern, level in ((r"core ?2 quad|\bq\d{4}\b", 1.6), (r"core ?2 ?duo|\be[4-8]\d{3}\b", 1.0),
                           (r"phenom", 1.6), (r"pentium|celeron|athlon|sempron", 1.0),
                           (r"\ba(8|10|12) ?\d{4}", 1.5)):
        if re.search(pattern, n):
            found.append(level)
    if found:
        return found
    if re.search(r"(octa|eight|8) ?core", n):
        return [6.0]
    if re.search(r"(hexa|six|6) ?core", n):
        return [4.0]
    if re.search(r"(quad|four|4) ?core", n):
        return [2.5]
    if re.search(r"(dual|two|2) ?core|core ?2|\d\+? ?[gm]hz|x64|64 ?bit|sse|x86|any|intel|amd", n):
        return [1.0]
    return []


def threads_for(level: float) -> int:
    """Threads a CPU of this level typically has, for when we only know threads."""
    return next((t for ceiling, t in ((1.5, 2), (2.4, 2), (5.8, 4), (8.5, 6), (11, 8)) if level < ceiling), 12)
