import pytest

from app.catalog.parse import gpu_requirement, requirements, to_game

HADES = ('<strong>Minimum:</strong><br><ul class="bb_ul"><li>Requires a 64-bit processor and operating system<br></li>'
         '<li><strong>OS:</strong> Windows 10 64-bit<br></li><li><strong>Processor:</strong> Dual Core 2.4 GHz<br></li>'
         '<li><strong>Memory:</strong> 8 GB RAM<br></li><li><strong>Graphics:</strong> GeForce GTX 950, Radeon R7 360, '
         'or Intel HD Graphics 630<br></li><li><strong>Storage:</strong> 11 GB available space</li></ul>')


def test_structured():
    r = requirements(HADES)
    assert (r.ram, r.gpu_tier, r.cpu_level, r.vram) == (8, 0, 1.0, None)
    assert r.gpu.startswith("GeForce GTX 950")


def test_run_on_text_stops_at_recommended():
    r = requirements("<p><strong>Minimum:</strong> 500 mhz processor, 96mb ram, 16mb video card</p>"
                     "<p><strong>Recommended:</strong> 800 mhz processor, 8gb ram</p>")
    assert r.ram == pytest.approx(96 / 1024)


def test_nothing_readable():
    assert requirements(None) is None
    assert requirements("<strong>Minimum:</strong><br>") is None


@pytest.mark.parametrize("text, expected", [
    ("GeForce GTX 1660 / Radeon RX 5500 XT 8GB / Arc A580", (4, 8)),
    ("GTX 1060 / 1650", (2, None)),
    ("NVIDIA GeForce RTX 2060 or AMD Radeon RX 6600", (5, None)),
    ("256 mb video memory, shader model 3.0+", (0, 0.25)),
    ("DirectX 9 compatible", (0, None)),
    ("a nice one", (None, None)),
    (None, (None, None)),
])
def test_gpu_requirement(text, expected):
    assert gpu_requirement(text) == expected


def detail(**changes):
    base = {"type": "game", "name": "G &amp; H", "is_free": True, "platforms": {"windows": True},
            "pc_requirements": {"minimum": HADES}, "mac_requirements": [], "genres": [{"description": "RPG"}]}
    return base | changes


def test_to_game():
    g = to_game(7, 90, 10, detail())
    assert (g.title, g.price, g.positive, g.platforms) == ("G & H", "Free", 90, ["windows"])
    assert g.minimum["windows"].ram == 8


@pytest.mark.parametrize("changes", [
    {"type": "dlc"}, {"genres": [{"description": "Utilities"}]},
    {"release_date": {"coming_soon": True}}, {"content_descriptors": {"ids": [3]}},
    {"is_free": False},  # no price and no packages: not sold any more
])
def test_to_game_skips(changes):
    assert to_game(7, 90, 10, detail(**changes)) is None
