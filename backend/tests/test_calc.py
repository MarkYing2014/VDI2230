import math

import pytest
from fastapi.testclient import TestClient

from app.calc.engine import calculate, plate_resilience, thread_geometry
from app.calc.examples import EXAMPLES
from app.main import app
from app.schemas import JointInput, Plate


def item(res, sid, sym):
    for s in res.steps:
        if s.id == sid:
            for it in s.items:
                if it.symbol == sym:
                    return it.value
    raise KeyError((sid, sym))


def test_thread_geometry_iso724():
    g = thread_geometry(12, 1.75)
    assert g["d2"] == pytest.approx(10.863, abs=1e-3)
    assert g["d3"] == pytest.approx(9.853, abs=1e-3)
    assert g["As"] == pytest.approx(84.3, abs=0.1)  # ISO 898-1 表值 84.3 mm²
    g = thread_geometry(10, 1.5)
    assert g["As"] == pytest.approx(58.0, abs=0.1)
    g = thread_geometry(16, 2.0)
    assert g["As"] == pytest.approx(157, abs=0.5)


def test_fmzul_formula_hand_calc():
    inp = EXAMPLES["demo_DSV"]
    res = calculate(inp)
    g = thread_geometry(12, 1.75)
    k = 1.5 * g["d2"] / g["ds"] * (1.75 / (math.pi * g["d2"]) + 1.155 * 0.10)
    expected = g["As"] * 0.9 * 640 / math.sqrt(1 + 3 * k * k)
    assert res.summary["F_Mzul"] == pytest.approx(expected, rel=1e-9)
    assert res.summary["F_Mzul"] == pytest.approx(44190, rel=2e-3)


def test_plate_resilience_full_cone_vs_sleeve_continuity():
    # D_A 恰好等于 D_A,Gr 时两种模型应连续
    r = plate_resilience(16.6, 13.5, 1000, 30, 205000, 1)
    DAGr = r["DAGr"]
    a = plate_resilience(16.6, 13.5, DAGr * (1 + 1e-9), 30, 205000, 1)
    b = plate_resilience(16.6, 13.5, DAGr * (1 - 1e-9), 30, 205000, 1)
    assert a["deltaP"] == pytest.approx(b["deltaP"], rel=1e-5)


def test_embedding_table_dsv_two_plates():
    res = calculate(EXAMPLES["demo_DSV"])
    # 10<=Rz<40, 拉压: 螺纹3 + 2×支承面3 + 1×内接合面2 = 11 µm
    assert item(res, "R4", "f_Z") == pytest.approx(11.0)


def test_load_chain_consistency():
    inp = EXAMPLES["demo_DSV"]
    res = calculate(inp)
    s = res.summary
    assert s["F_Kerf"] == pytest.approx(1500 / 0.15)
    assert s["F_Mmin"] == pytest.approx(s["F_Kerf"] + (1 - s["Phi"]) * 8000 + s["F_Z"])
    assert s["F_Mmax"] == pytest.approx(1.6 * s["F_Mmin"])
    assert s["F_KRmin"] == pytest.approx(s["F_Mzul"] / 1.6 - (1 - s["Phi"]) * 8000 - s["F_Z"])
    assert 0 < s["Phi"] < 0.5


def test_demo_examples_pass():
    for name, inp in EXAMPLES.items():
        if name.startswith("B4"):
            continue  # 原文 B4 的 S_G 未达推荐值
        assert calculate(inp).ok, name


def test_failing_case_detected():
    inp = EXAMPLES["demo_DSV"].model_copy(update={"FQ_max": 6000})
    res = calculate(inp)
    assert not res.ok


def test_eccentric_requires_IBers():
    inp = EXAMPLES["demo_DSV"].model_copy(update={"s_sym": 5.0, "a": 20.0})
    with pytest.raises(ValueError):
        calculate(inp)
    inp = inp.model_copy(update={"I_Bers": 50000.0})
    res = calculate(inp)
    assert item(res, "R3", "Φ_en*") > 0


def test_api_roundtrip():
    c = TestClient(app)
    assert c.get("/api/health").json() == {"status": "ok"}
    ex = c.get("/api/examples").json()
    r = c.post("/api/calculate", json=ex["demo_DSV"])
    assert r.status_code == 200
    body = r.json()
    assert [s["id"] for s in body["steps"]] == [f"R{i}" for i in range(14)]
    r = c.post("/api/calculate", json={"thread": "M99", "D_A": 30})
    assert r.status_code == 422


