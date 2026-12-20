"""与 VDI 2230-1:2015 附录 B 算例 B1–B5 逐步核对。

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
    ("R3", "δ_SK", 0.207e-6, 0.005), ("R3", "δ_i", 1.035e-6, 0.005), ("R3", "δ_Gew", 1.152e-6, 0.005),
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
    ("R3", "δ_SK", 0.194e-6, 0.005), ("R3", "δ_i", 1.019e-6, 0.005), ("R3", "δ_Gew", 0.61e-6, 0.005),
    ("R3", "δ_S", 2.249e-6, 0.002), ("R3", "β_L", 2.67, 0.002), ("R3", "y", 4.4, 0.001),
    ("R3", "tanφ", 0.598, 0.001), ("R3", "D_A,Gr", 58.4, 0.001), ("R3", "δ_P", 0.781e-6, 0.002),
    ("R4", "f_Z", 11.0, 0.0), ("R4", "F_Z", 3630, 0.001),
    ("R5", "F_Mmin", 59630, 0.001), ("R6", "F_Mmax", 95408, 0.001),
    ("R10", "A_pmin", 151.5, 0.001), ("R10", "p_Mmax", 784, 0.001),
    ("R12", "F_KRmin", 70620, 0.001), ("R12", "S_G", 1.26, 0.005),
    ("R12", "τ_Qmax", 41.8, 0.002), ("R12", "τ_B", 620, 0.0),
    ("R13", "M_A", 302, 0.003),
]


B3 = [
    ("R0", "d3", 24.54, 0.001), ("R0", "A_0", 251, 0.002),
    ("R2", "F_Kerf", 56400, 0.001),
    ("R3", "δ_SK", 0.17727e-6, 0.001), ("R3", "δ_i", 0.3105e-6, 0.001), ("R3", "δ_S", 0.80566e-6, 0.001),
    ("R3", "β_L", 0.444, 0.001), ("R3", "y", 2.0, 0.0), ("R3", "tanφ", 0.4712, 0.001),
    ("R3", "D_A,Gr", 51.08, 0.001),
    # 原文 δ_P = 0.1055e-6；按原文所列式 (41) 及其代入数值复算为 0.1081e-6，原文此处的算术有约 2.4% 出入
    ("R3", "δ_P", 0.1055e-6, 0.03),
    ("R4", "f_Z", 12.5, 0.0), ("R4", "F_Z", 13700, 0.005),
    ("R5", "F_Mmin", 70100, 0.002), ("R6", "F_Mmax", 112200, 0.002),
    ("R7", "F_Mzul", 140300, 0.002),
    ("R10", "A_pmin", 402.1, 0.001), ("R10", "p_Mmax", 348.9, 0.003), ("R10", "S_P", 2.0, 0.02),
    ("R11", "C_2", 1.1, 0.015), ("R11", "τ_BS", 540, 0.001), ("R11", "m_ges,min", 7.25, 0.01),
    ("R12", "F_KRmin", 74000, 0.005), ("R12", "S_G", 1.31, 0.005),
    ("R13", "D_Km", 32, 0.0), ("R13", "M_A", 520, 0.003),
]


B4 = [
    ("R0", "A_0", 26.6, 0.001), ("R0", "A_d3", 32.84, 0.001), ("R0", "A_S", 36.6, 0.001),
    ("R2", "F_KQ", 16267, 0.001), ("R2", "F_KA", 13465, 0.001), ("R2", "F_Kerf", 16267, 0.001),
    ("R3", "δ_S", 8.62e-6, 0.002), ("R3", "β_L", 3.66, 0.001), ("R3", "y", 1.51, 0.002),
    ("R3", "tanφ", 0.444, 0.002), ("R3", "D_A,Gr", 32.3, 0.001), ("R3", "δ_P", 1.351e-6, 0.001),
    ("R3", "I^V_Bers", 2424.5, 0.001), ("R3", "I^Ve_Bers", 2492.4, 0.001), ("R3", "I_Bers", 3157.8, 0.001),
    ("R3", "δ_P*", 1.368e-6, 0.001), ("R3", "δ_P**", 1.685e-6, 0.001), ("R3", "Φ_en*", 0.098, 0.005),
    ("R4", "f_Z", 11.0, 0.0), ("R4", "F_Z", 1103, 0.001),
    ("R5", "F_Mmin", 21880, 0.001), ("R6", "F_Mmax", 21880, 0.001),
    ("R7", "F_Mzul", 26444, 0.0001),
    ("R8", "W_Ppl", 51.6, 0.002), ("R8", "M_G", 14043, 0.001), ("R8", "F_V1", 31467, 0.001),
    ("R8", "F_Mzul,min", 23889, 0.0001), ("R8", "M_G(μmax)", 18636, 0.001), ("R8", "F_V1(μmax)", 31011, 0.001),
    ("R8", "F_V1min", 22786, 0.001), ("R8", "F_KR1min", 18276, 0.001),
    ("R9", "Ī_Bers", 2837.8, 0.001), ("R9", "σ_ASV", 54, 0.005),
    # 原文 l_ers = 65.98 mm；按原文所列公式与尺寸复算为 67.06 mm（约 1.6%），σ_SAbo、S_D 随之有约 1–1.5% 出入
    ("R9", "l_ers", 65.98, 0.02), ("R9", "σ_SAbo", 53.5, 0.015), ("R9", "σ_ab", 26.8, 0.015), ("R9", "S_D", 2.02, 0.02),
    ("R10", "A_pmin", 55.2, 0.001), ("R10", "p_max", 603, 0.002), ("R10", "A_pMu,min", 42.1, 0.001),
    ("R10", "p_Mu,max", 791, 0.002), ("R10", "S_P", 1.64, 0.002), ("R10", "S_P,M", 1.25, 0.002),
    ("R12", "S_G", 1.12, 0.005),
]


B5 = [
    ("R0", "A_d3", 225.2, 0.001), ("R0", "A_S", 245, 0.002),
    ("R2", "F_Kerf", 68130, 0.001),
    ("R3", "δ_G", 0.217e-6, 0.005), ("R3", "δ_M", 0.104e-6, 0.015), ("R3", "δ_Gew", 0.598e-6, 0.005),
    ("R3", "δ_i", 0.116e-6, 0.005), ("R3", "δ_SK", 0.124e-6, 0.005), ("R3", "δ_S", 1.157e-6, 0.002),
    ("R3", "β_L", 1.212, 0.001), ("R3", "y", 3.02, 0.002), ("R3", "tanφ", 0.564, 0.001),
    ("R3", "D_A,Gr", 68.3, 0.001), ("R3", "δ_P", 0.2458e-6, 0.002),
    ("R3", "I^V_Bers", 60565, 0.0005), ("R3", "I^Ve_Bers", 64035, 0.0005), ("R3", "I_Bers", 112869, 0.001),
    ("R3", "δ_P*", 0.250e-6, 0.002), ("R3", "δ_P**", 0.184e-6, 0.003), ("R3", "Φ_en*", 0.057, 0.002),
    ("R4", "f_Z", 8.0, 0.0), ("R4", "F_Z", 5703, 0.002),
    ("R5", "F_Mmin", 93193, 0.001), ("R6", "F_Mmax", 158428, 0.001),
    ("R8", "F_Smax", 191170, 0.0005), ("R8", "σ_zmax", 780.3, 0.001), ("R8", "M_G", 277163, 0.001),
    ("R8", "W_P", 1077, 0.004), ("R8", "τ_max", 257.3, 0.004), ("R8", "σ_red,B", 811.5, 0.001),
    ("R8", "S_F", 1.16, 0.005),
    ("R9", "Ī_Bers", 101370, 0.001), ("R9", "l_ers", 48.7, 0.005), ("R9", "σ_SAbo", 35.6, 0.003),
    ("R9", "σ_SAbu", 10.7, 0.003), ("R9", "σ_ab", 12.5, 0.003), ("R9", "σ_ASV", 44.6, 0.001),
    ("R9", "S_D", 3.56, 0.005),
    ("R10", "A_pmin", 274.5, 0.001), ("R10", "p_Mmax", 692.2, 0.001), ("R10", "S_P", 1.03, 0.005),
    ("R11", "R_S", 0.61, 0.002), ("R11", "m_eff,vorh", 20, 0.0),
    ("R13", "M_A", 517, 0.007),
]


@pytest.mark.parametrize("sid,sym,expected,rel", B1)
def test_example_B1(sid, sym, expected, rel):
    res = calculate(EXAMPLES["B1_液压缸活塞"])
    assert val(res, sid, sym) == pytest.approx(expected, rel=rel, abs=1e-12)


@pytest.mark.parametrize("sid,sym,expected,rel", B2)
def test_example_B2(sid, sym, expected, rel):
    res = calculate(EXAMPLES["B2_凸缘联轴器"])
    assert val(res, sid, sym) == pytest.approx(expected, rel=rel, abs=1e-12)


@pytest.mark.parametrize("sid,sym,expected,rel", B3)
def test_example_B3(sid, sym, expected, rel):
    res = calculate(EXAMPLES["B3_飞轮中心螺栓"])
    assert val(res, sid, sym) == pytest.approx(expected, rel=rel, abs=1e-12)


@pytest.mark.parametrize("sid,sym,expected,rel", B4)
def test_example_B4(sid, sym, expected, rel):
    res = calculate(EXAMPLES["B4_连杆盖"])
    assert val(res, sid, sym) == pytest.approx(expected, rel=rel, abs=1e-12)


def test_example_B4_slip_margin_below_recommendation():
    """原文结论：S_G = 1.12 < 1.2，未达到推荐的防滑安全系数。"""
    res = calculate(EXAMPLES["B4_连杆盖"])
    r12 = next(s for s in res.steps if s.id == "R12")
    assert not next(c for c in r12.checks if c.name.startswith("S_G")).ok


@pytest.mark.parametrize("sid,sym,expected,rel", B5)
def test_example_B5(sid, sym, expected, rel):
    res = calculate(EXAMPLES["B5_缸盖"])
    assert val(res, sid, sym) == pytest.approx(expected, rel=rel, abs=1e-12)


def test_example_B5_8_8_fails_R7():
    """原文：8.8 级时 F_MTab = 134 kN < F_Mmax，螺栓不可用，因而改用 10.9。"""
    inp = EXAMPLES["B5_缸盖"].model_copy(update={"strength_class": "8.8", "F_Mzul_override": 134000})
    r7 = next(s for s in calculate(inp).steps if s.id == "R7")
    assert not r7.checks[0].ok


def test_examples_pass_all_checks():
    assert calculate(EXAMPLES["B1_液压缸活塞"]).ok
    assert calculate(EXAMPLES["B2_凸缘联轴器"]).ok
    assert calculate(EXAMPLES["B3_飞轮中心螺栓"]).ok
    assert calculate(EXAMPLES["B5_缸盖"]).ok


@pytest.mark.parametrize("name,table", [("B1_液压缸活塞", 64800), ("B2_凸缘联轴器", 118800)])
def test_fmzul_formula_close_to_table_A1(name, table):
    """不覆盖 F_Mzul 时，按式 R7/2 计算的值与表 A1 相差 < 0.3%。"""
    inp = EXAMPLES[name].model_copy(update={"F_Mzul_override": None})
    assert calculate(inp).summary["F_Mzul"] == pytest.approx(table, rel=0.003)
