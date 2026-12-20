"""与 VDI 2230-1:2015 附录 B 算例 B1、B2 逐步核对。

期望值为原文给出的数值（原文多为 3 位有效数字，故相对容差 0.5–1%）。
"""
import pytest

from app.calc.engine import calculate
from app.calc.examples import EXAMPLES


def val(res, sid, sym):
    for s in res.steps:
        if s.id == sid:
            for it in s.items:
                if it.symbol == sym:
                    return it.value
    raise KeyError((sid, sym))


B1 = [
    ("R0", "A_d3", 76.25, 0.001), ("R0", "A_N", 113.1, 0.001), ("R0", "A_S", 84.3, 0.001),
    ("R2", "F_Kerf", 1000, 0.0),
    ("R3", "δ_SK", 0.207e-6, 0.005), ("R3", "δ_1", 1.035e-6, 0.005), ("R3", "δ_Gew", 1.152e-6, 0.005),
    ("R3", "δ_G", 0.384e-6, 0.005), ("R3", "δ_M", 0.171e-6, 0.005), ("R3", "δ_S", 2.95e-6, 0.005),
    ("R3", "β_L", 1.99, 0.005), ("R3", "y", 3.79, 0.005), ("R3", "tanφ", 0.566, 0.002),
    ("R3", "D_A,Gr", 44.9, 0.002), ("R3", "δ_P", 0.363e-6, 0.005), ("R3", "Φ_K", 0.161, 0.005),
    ("R3", "Φ_n", 0.056, 0.01),
    ("R4", "f_Z", 8.0, 0.0), ("R4", "F_Z", 2415, 0.001),
    ("R5", "F_Mmin", 26921, 0.001), ("R6", "F_Mmax", 48458, 0.001),
    ("R8", "F_Smax", 66194, 0.001), ("R8", "σ_zmax", 785.2, 0.001), ("R8", "M_G", 58700, 0.001),
    ("R8", "W_P", 218, 0.002), ("R8", "τ_max", 269.3, 0.002), ("R8", "σ_red,B", 819, 0.002),
    ("R8", "S_F", 1.15, 0.005),
    ("R9", "σ_a", 8.3, 0.01), ("R9", "σ_ASV", 48.9, 0.001),
    ("R10", "A_pmin", 90, 0.001), ("R10", "p_Mmax", 720, 0.001), ("R10", "S_P", 1.8, 0.005),
    ("R11", "R_S", 0.93, 0.005), ("R11", "m_eff,vorh", 14.5, 0.0),
    ("R13", "M_A", 108, 0.01),
]

B2 = [
    ("R0", "d3", 13.546, 0.0005), ("R0", "A_N", 201.06, 0.0005), ("R0", "A_d3", 144, 0.002),
    ("R2", "F_Kerf", 56000, 0.0),
    ("R3", "δ_SK", 0.194e-6, 0.005), ("R3", "δ_1", 1.019e-6, 0.005), ("R3", "δ_Gew", 0.61e-6, 0.005),
    ("R3", "δ_S", 2.249e-6, 0.002), ("R3", "β_L", 2.67, 0.002), ("R3", "y", 4.4, 0.001),
    ("R3", "tanφ", 0.598, 0.001), ("R3", "D_A,Gr", 58.4, 0.001), ("R3", "δ_P", 0.781e-6, 0.002),
    ("R4", "f_Z", 11.0, 0.0), ("R4", "F_Z", 3630, 0.001),
    ("R5", "F_Mmin", 59630, 0.001), ("R6", "F_Mmax", 95408, 0.001),
    ("R10", "A_pmin", 151.5, 0.001), ("R10", "p_Mmax", 784, 0.001),
    ("R12", "F_KRmin", 70620, 0.001), ("R12", "S_G", 1.26, 0.005),
    ("R12", "τ_Qmax", 41.8, 0.002), ("R12", "τ_B", 620, 0.0),
    ("R13", "M_A", 302, 0.01),
]


@pytest.mark.parametrize("sid,sym,expected,rel", B1)
def test_example_B1(sid, sym, expected, rel):
    res = calculate(EXAMPLES["B1_液压缸活塞"])
    assert val(res, sid, sym) == pytest.approx(expected, rel=rel, abs=1e-12)


@pytest.mark.parametrize("sid,sym,expected,rel", B2)
def test_example_B2(sid, sym, expected, rel):
    res = calculate(EXAMPLES["B2_凸缘联轴器"])
    assert val(res, sid, sym) == pytest.approx(expected, rel=rel, abs=1e-12)


def test_examples_pass_all_checks():
    assert calculate(EXAMPLES["B1_液压缸活塞"]).ok
    assert calculate(EXAMPLES["B2_凸缘联轴器"]).ok


@pytest.mark.parametrize("name,table", [("B1_液压缸活塞", 64800), ("B2_凸缘联轴器", 118800)])
def test_fmzul_formula_close_to_table_A1(name, table):
    """不覆盖 F_Mzul 时，按式 R7/2 计算的值与表 A1 相差 < 0.3%。"""
    inp = EXAMPLES[name].model_copy(update={"F_Mzul_override": None})
    assert calculate(inp).summary["F_Mzul"] == pytest.approx(table, rel=0.003)
