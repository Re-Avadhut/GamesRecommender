import pytest

from app.hardware import best_gpu, cpu_levels, gpu_tier, is_integrated


@pytest.mark.parametrize("name, tier", [
    ("ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Laptop GPU (0x00002520) Direct3D11 vs_5_0 ps_5_0, D3D11)", 5),
    ("ANGLE (NVIDIA, NVIDIA GeForce GTX 1650 (0x00001F82) Direct3D11 vs_5_0 ps_5_0, D3D11)", 2),
    ("ANGLE (Intel, Intel(R) UHD Graphics 620 (0x00005917) Direct3D11 vs_5_0 ps_5_0, D3D11)", 1),
    ("ANGLE (Intel, Intel(R) HD Graphics 4000 Direct3D11 vs_5_0 ps_5_0, D3D11)", 0),
    ("Intel(R) Iris(R) Xe Graphics", 1),
    ("ANGLE (AMD, AMD Radeon RX 6700 XT (0x000073DF) Direct3D11 vs_5_0 ps_5_0, D3D11)", 7),
    ("ANGLE (AMD, AMD Radeon(TM) Graphics (0x00001638) Direct3D11 vs_5_0 ps_5_0, D3D11)", 1),
    ("ANGLE (AMD, Radeon RX 580 Series Direct3D11 vs_5_0 ps_5_0, D3D11)", 3),
    ("ANGLE (Apple, ANGLE Metal Renderer: Apple M1, Unspecified Version)", 2),
    ("Apple M3 Pro", 4),
    ("rtx 4070", 8), ("RTX 4090", 9), ("RTX 2060", 5), ("RTX 2050", 4), ("GTX 1660 Super", 4),
    ("GTX 1650 Super", 3), ("GTX 1060 6GB", 3), ("GTX1050Ti", 2), ("GTX 1050", 1), ("GTX 970", 3),
    ("GTX 560 Ti", 1), ("GTX 560", 0), ("GT 1030", 1), ("GeForce 940M", 0), ("GeForce 8800 GT", 0),
    ("Radeon RX 470", 2), ("RX 5500 XT", 4), ("Radeon R9 280", 2), ("R9-290X", 3), ("Radeon HD7750", 1),
    ("Radeon RX Vega 8 Graphics", 1), ("RX Vega 56", 5), ("Radeon 780M Graphics", 2),
    ("Radeon 610M", 0), ("Intel Arc A380", 3), ("Intel(R) Arc(TM) A580 Graphics", 4),
    ("Intel(R) Arc(TM) B580 Graphics", 7), ("Intel(R) Arc(TM) 140V GPU", 2),
    ("GeForce GTX 980, or similar", None), ("Apple GPU", None), ("Google SwiftShader", None),
    ("Radeon 7970", 2), ("AMD Radeon 7850 2GB", 1), ("Radeon 9600", 0), ("GeForce 780", 3),
    ("NVIDIA GeForce 780 GTX", 3), ("960GTX", 2), ("GeForce 630", 0), ("Nvidia 450 GTS", 0),
    ("Radeon 500 series", None),
    ("Microsoft Basic Display Adapter", None), ("potato", None), ("", None), (None, None),
])
def test_gpu_tier(name, tier):
    assert gpu_tier(name) == tier


def test_best_gpu_picks_the_fastest():
    assert best_gpu("Intel(R) UHD Graphics + NVIDIA GeForce RTX 3050") == ("NVIDIA GeForce RTX 3050", 5)
    assert best_gpu("Parsec Virtual Display + GTX 1060") == ("GTX 1060", 3)
    assert best_gpu("potato") == ("potato", None)
    assert best_gpu(None) == (None, None)


@pytest.mark.parametrize("name, expected", [
    ("Intel(R) UHD Graphics 620", True), ("AMD Radeon(TM) Graphics", True),
    ("Radeon RX Vega 8 Graphics", True), ("Apple M1", True),
    ("Intel Arc A380", False), ("GeForce RTX 3060", False), ("RX Vega 56", False), (None, False),
])
def test_is_integrated(name, expected):
    assert is_integrated(name) is expected


def test_cpu_levels_are_ordered():
    names = ["Intel Core 2 Duo E6600", "Intel Core i3-2100", "Intel Core i5-2400", "Intel Core i7-6700",
             "Intel Core i5-8400", "12th Gen Intel(R) Core(TM) i5-12500H", "Intel Core i9-13900K"]
    levels = [cpu_levels(n)[0] for n in names]
    assert levels == sorted(levels) and len(set(levels)) == len(levels)


def test_cpu_levels_reads_alternatives_and_generic_text():
    assert len(cpu_levels("Core i5-8400 / Ryzen 5 2600")) == 2
    assert cpu_levels("2.4 GHz dual core") == [1.0]
    assert cpu_levels("a toaster") == []
