"""VDI 2230 Blatt 1 (2015) 计算步骤 R0–R13。

每一步返回一个 Step，包含公式、数值和校核项，前端按步骤逐项显示。
单位：长度 mm，力 N，应力 N/mm²，力矩 N·mm（R13 另给出 N·m）。
"""
from __future__ import annotations

import math

from ..schemas import Check, Item, JointInput, Step, CalcResult
from . import tables as T

TAN30 = math.tan(math.radians(30))


class Recorder:
    def __init__(self, sid: str, title: str):
        self.step = Step(id=sid, title=title)

    def item(self, symbol, name, value, unit="", formula=""):
        if isinstance(value, float):
            value = float(f"{value:.6g}")
        self.step.items.append(Item(symbol=symbol, name=name, formula=formula, value=value, unit=unit))
        return value

    def check(self, name, value, limit, relation=">="):
        ok = value >= limit if relation == ">=" else value <= limit
        self.step.checks.append(Check(name=name, value=float(f"{value:.6g}"), limit=limit, relation=relation, ok=ok))
        return ok

    def note(self, text):
        self.step.notes.append(text)


def thread_geometry(d: float, P: float) -> dict:
    d2 = d - 0.649519 * P
    d3 = d - 1.226869 * P
    D1 = d - 1.082532 * P
    ds = (d2 + d3) / 2
    return {
        "d2": d2, "d3": d3, "D1": D1, "D2": d2, "ds": ds,
        "As": math.pi / 4 * ds ** 2,
        "Ad3": math.pi / 4 * d3 ** 2,
        "AN": math.pi / 4 * d ** 2,
    }


def plate_resilience(dW, dh, DA, lK, EP, w, DA_prime=None):
    """VDI 2230-1 5.1.2：被连接件柔度（式 39–45，变形锥/套筒）。"""
    bL = lK / dW
    y = (DA_prime or DA) / dW
    if w == 1:
        tanphi = 0.362 + 0.032 * math.log(bL / 2) + 0.153 * math.log(y)
    else:
        tanphi = 0.348 + 0.013 * math.log(bL) + 0.193 * math.log(y)
    DAGr = dW + w * lK * tanphi
    if DA <= dW:
        mode = "套筒"
        dP = 4 * lK / (EP * math.pi * (DA ** 2 - dh ** 2))
    elif DA >= DAGr:
        mode = "完整变形锥"
        num = (dW + dh) * (dW + w * lK * tanphi - dh)
        den = (dW - dh) * (dW + w * lK * tanphi + dh)
        dP = 2 * math.log(num / den) / (w * EP * math.pi * dh * tanphi)
    else:
        mode = "变形锥 + 套筒"
        cone = 2 / (w * dh * tanphi) * math.log((dW + dh) * (DA - dh) / ((dW - dh) * (DA + dh)))
        sleeve = 4 / (DA ** 2 - dh ** 2) * (lK - (DA - dW) / (w * tanphi))
        dP = (cone + sleeve) / (EP * math.pi)
    return {"betaL": bL, "y": y, "tanphi": tanphi, "DAGr": DAGr, "deltaP": dP, "mode": mode}


def calculate(inp: JointInput) -> CalcResult:
    steps: list[Step] = []

    # ------------------------------------------------------------------ R0
    r = Recorder("R0", "确定公称直径、几何尺寸和夹紧长度")
    std = T.METRIC_COARSE.get(inp.thread, {})
    d = inp.d or std.get("d")
    P = inp.P or std.get("P")
    if d is None or P is None:
        raise ValueError(f"未知螺纹规格 {inp.thread}，请填写 d 与 P")
    g = thread_geometry(d, P)
    dW = inp.d_w or std.get("dw_socket" if inp.head_type == "socket" else "dw_hex")
    dh = inp.d_h or std.get("dh")
    if dW is None or dh is None:
        raise ValueError("非标准螺纹需填写 d_w 与 d_h")
    dha = inp.d_ha or dh
    lK = sum(p.thickness for p in inp.plates)
    Rp02, Rm_S = T.bolt_strength(inp.strength_class, d)
    if inp.Rp02_override:
        Rp02 = inp.Rp02_override
    db = inp.d_bore
    Ab = math.pi / 4 * db ** 2
    if inp.sections:
        secs = [(s_.length, s_.diameter) for s_ in inp.sections]
    elif inp.l_shank > 0:
        secs = [(inp.l_shank, inp.d_shank or d)]
    else:
        secs = []
    d1 = min((di for _, di in secs), default=d)
    waisted = d1 < g["ds"]
    d0 = d1 if waisted else g["ds"]
    A0 = math.pi / 4 * d0 ** 2 - Ab

    r.item("d", "公称直径", d, "mm")
    r.item("P", "螺距", P, "mm")
    r.item("d2", "中径", g["d2"], "mm", "d − 0.649519·P")
    r.item("d3", "小径", g["d3"], "mm", "d − 1.226869·P")
    r.item("D1", "内螺纹小径", g["D1"], "mm", "d − 1.082532·P")
    r.item("A_N", "公称截面积", g["AN"], "mm²", "π/4·d²")
    r.item("A_d3", "小径截面积", g["Ad3"], "mm²", "π/4·d3²")
    r.item("A_S", "应力截面积", g["As"], "mm²", "π/4·((d2+d3)/2)²")
    r.item("d_0", "计算截面直径", d0, "mm", "细腰杆取 d_T，否则 d_S=(d2+d3)/2")
    r.item("A_0", "计算截面积", A0, "mm²", "π/4·(d0² − d_b²)" if db else "π/4·d0²")
    if db:
        r.item("d_b", "空心螺栓内孔直径", db, "mm")
    r.item("d_W", "头部支承面外径", dW, "mm")
    r.item("d_h", "通孔直径", dh, "mm")
    r.item("l_K", "夹紧长度", lK, "mm", "Σ h_i")
    r.item("R_p0.2min", f"螺栓屈服强度 ({inp.strength_class})", Rp02, "N/mm²")
    r.item("R_m", "螺栓抗拉强度", Rm_S, "N/mm²")
    r.item("l_K/d", "夹紧长度比", lK / d, "")
    if lK / d < 1:
        r.note("l_K/d < 1：夹紧长度很短，嵌入和预紧力损失影响大，建议加长螺栓或用垫套。")
    if sum(l for l, _ in secs) > lK:
        raise ValueError("光杆长度 l_shank 不能大于夹紧长度 l_K")
    steps.append(r.step)

    # ------------------------------------------------------------------ R1
    r = Recorder("R1", "确定拧紧系数 α_A")
    r.item("α_A", "拧紧系数 (表 A8)", inp.alpha_A, "")
    r.note("参考表 A8：转角/屈服点控制 1.0–1.2，液压拉伸 1.2–1.6，扭矩扳手 1.4–1.6 (测摩擦) / 1.6–2.0，冲击扳手 2.5–4.0。")
    steps.append(r.step)

    # ------------------------------------------------------------------ R2
    r = Recorder("R2", "确定所需最小夹紧力 F_Kerf")
    FKQ = 0.0
    if inp.FQ_max > 0:
        FKQ += inp.FQ_max / (inp.q_F * inp.mu_T_min)
    if inp.MY_max > 0 and inp.r_a > 0:
        FKQ += inp.MY_max / (inp.q_M * inp.r_a * inp.mu_T_min)
    r.item("F_KQ", "防滑所需夹紧力", FKQ, "N", "F_Qmax/(q_F·μ_Tmin) + M_Ymax/(q_M·r_a·μ_Tmin)")
    FKP = inp.F_K_seal
    r.item("F_KP", "密封所需夹紧力", FKP, "N")
    FKA = 0.0
    if inp.u > 0 and inp.I_BT and inp.A_D:
        den = inp.I_BT + inp.s_sym * inp.u * inp.A_D
        FKA = (inp.FA_max * (inp.a * inp.u - inp.s_sym * inp.u) * inp.A_D + inp.MB_max * inp.u * inp.A_D) / den
        FKA = max(FKA, 0.0)
        r.item("F_KA", "防止接合面开缝所需夹紧力", FKA, "N",
               "[F_Amax·(a·u − s_sym·u) + M_Bmax·u]·A_D / (I_BT + s_sym·u·A_D)")
    FKerf = max(FKQ, FKP + FKA)
    r.item("F_Kerf", "所需最小夹紧力", FKerf, "N", "max(F_KQ; F_KP + F_KA)  (R2/4)")
    steps.append(r.step)

    # ------------------------------------------------------------------ R3
    r = Recorder("R3", "载荷系数 Φ 与螺栓、被连接件柔度")
    ES = inp.E_S
    w = 1 if inp.joint_type == "DSV" else 2
    lSK = (0.5 if inp.head_type == "hex" else 0.4) * d
    dSK = lSK / (ES * (g["AN"] - Ab))
    l1 = sum(l for l, _ in secs)
    d_1 = sum(l / (ES * (math.pi / 4 * di ** 2 - Ab)) for l, di in secs)
    lGew = lK - l1
    dGew = lGew / (ES * (g["Ad3"] - Ab))
    lG = 0.5 * d
    dG = lG / (ES * (g["Ad3"] - Ab))
    lM = (0.4 if inp.joint_type == "DSV" else 0.33) * d
    EM = inp.E_M or ES
    dM = lM / (EM * g["AN"])
    dS = dSK + d_1 + dGew + dG + dM
    r.item("l_SK", "头部替代变形长度", lSK, "mm", "0.5·d (六角头) / 0.4·d (内六角)")
    r.item("δ_SK", "头部柔度", dSK, "mm/N", "l_SK/(E_S·A_N)")
    r.item("δ_i", "光杆/细腰各段柔度之和", d_1, "mm/N", "Σ l_i/(E_S·A_i)")
    r.item("l_Gew", "夹紧长度内自由螺纹长度", lGew, "mm", "l_K − Σl_i")
    r.item("δ_Gew", "自由螺纹柔度", dGew, "mm/N", "l_Gew/(E_S·A_d3)")
    r.item("δ_G", "旋合螺纹柔度", dG, "mm/N", "0.5·d/(E_S·A_d3)")
    r.item("δ_M", "螺母/内螺纹区柔度", dM, "mm/N", f"{lM / d:.2f}·d/(E_M·A_N)")
    r.item("δ_S", "螺栓总柔度", dS, "mm/N", "δ_SK + Σδ_i + δ_Gew + δ_G + δ_M")

    EP = _plate_E(inp.plates[0])
    w_cone = inp.cone_w or w
    dWc = inp.d_w_cone or dW
    DAp = inp.D_A_prime or inp.D_A
    pr = plate_resilience(dWc, dh, inp.D_A, lK, EP, w_cone, DAp)
    dP = pr["deltaP"]
    r.item("w", "连接型式系数", w, "", "DSV=1, ESV=2")
    if w_cone != w:
        r.item("w_锥", "变形锥按 DSV 近似计算", w_cone, "", "如算例 B1：ESV 被夹件按 DSV 近似")
    r.item("d_W(锥)", "变形锥支承直径", dWc, "mm")
    r.item("E_P", "被连接件弹性模量", EP, "N/mm²")
    r.item("β_L", "", pr["betaL"], "", "l_K/d_W")
    r.item("y", "", pr["y"], "", "D'_A/d_W")
    r.item("tanφ", "变形锥角正切", pr["tanphi"], "",
           "DSV: 0.362+0.032·ln(β_L/2)+0.153·ln y; ESV: 0.348+0.013·ln β_L+0.193·ln y")
    r.item("D_A,Gr", "变形锥极限外径", pr["DAGr"], "mm", "d_W + w·l_K·tanφ  (式 39)")
    r.item("模型", "被连接件变形体", pr["mode"])
    r.item("δ_P", "被连接件柔度", dP, "mm/N")
    if len({_plate_E(p) for p in inp.plates}) > 1:
        r.note("多层板材料弹性模量不同：当前按第一层 E_P 计算；精确计算需按 VDI 5.1.2.2 分层计算。")
    dPZu = (w - 1) * dM
    r.item("δ_PZu", "ESV 被夹件柔度附加项", dPZu, "mm/N", "(w − 1)·δ_M")

    eccentric = (inp.s_sym != 0 or inp.a != 0)
    I_Bers = inp.I_Bers
    if eccentric:
        if not I_Bers:
            IH = inp.I_H_Bers or inp.I_BT
            if not IH:
                raise ValueError("偏心载荷需填写 I_Bers，或填写 I_BT / I_H_Bers 以自动计算")
            DA_ = inp.D_A
            IV = 0.147 * (DA_ - dWc) * dWc ** 3 * DA_ ** 3 / (DA_ ** 3 - dWc ** 3)
            IVe = IV + inp.s_sym ** 2 * math.pi / 4 * DA_ ** 2
            if DA_ < pr["DAGr"]:
                lV = (DA_ - dWc) / (2 * pr["tanphi"])
            else:
                lV = w_cone * lK / 2
            lH = max(lK - 2 * lV / w_cone, 0.0)
            I_Bers = lK / (2 * lV / (w_cone * IVe) + (lH / IH if lH > 0 else 0.0))
            r.item("I^V_Bers", "替代变形锥惯性矩", IV, "mm⁴", "0.147·(D_A − d_W)·d_W³·D_A³/(D_A³ − d_W³)")
            r.item("I^Ve_Bers", "", IVe, "mm⁴", "I^V_Bers + s_sym²·π/4·D_A²")
            r.item("I^H_Bers", "替代套筒惯性矩", IH, "mm⁴", "b·c_T³/12")
            r.item("l_V / l_H", "变形锥/套筒长度", f"{lV:.4g} / {lH:.4g}", "mm", "l_V=(D_A − d_W)/(2·tanφ)，l_H=l_K − 2·l_V/w")
            r.item("I_Bers", "替代弯曲惯性矩", I_Bers, "mm⁴", "l_K / (2·l_V/(w·I^Ve_Bers) + l_H/I^H_Bers)")
        dPs = dP + inp.s_sym ** 2 * lK / (EP * I_Bers)
        dPss = dP + inp.a * inp.s_sym * lK / (EP * I_Bers)
        r.item("δ_P*", "偏心夹紧柔度", dPs, "mm/N", "δ_P + s_sym²·l_K/(E_P·I_Bers)")
        r.item("δ_P**", "偏心加载柔度", dPss, "mm/N", "δ_P + a·s_sym·l_K/(E_P·I_Bers)")
        Phi = inp.n * (dPss + dPZu) / (dS + dPs)
        r.item("Φ_en*", "载荷系数(偏心)", Phi, "", "n·(δ_P** + δ_PZu)/(δ_S + δ_P*)  (R3/4)")
    else:
        dPs = dP
        PhiK = (dP + dPZu) / (dS + dP)
        r.item("Φ_K", "载荷系数(头部下加载)", PhiK, "", "(δ_P + δ_PZu)/(δ_S + δ_P)")
        Phi = inp.n * PhiK
        r.item("Φ_n", "载荷系数", Phi, "", "n·Φ_K  (R3/3)")
    r.item("n", "载荷导入系数", inp.n, "")
    steps.append(r.step)

    # ------------------------------------------------------------------ R4
    r = Recorder("R4", "预紧力变化：嵌入损失 F_Z 与温度变化 ΔF'_Vth")
    th, bearing, inner = T.EMBEDDING[inp.Rz_class][inp.embed_load]
    n_bearing = 2 if inp.joint_type == "DSV" else 1
    n_inner = len(inp.plates) - 1 if inp.joint_type == "DSV" else len(inp.plates)
    fZ = inp.f_Z_override if inp.f_Z_override is not None else th + n_bearing * bearing + n_inner * inner
    r.item("f_Z", "总嵌入量 (表 5)", fZ, "µm",
           f"螺纹 {th} + {n_bearing}×支承面 {bearing} + {n_inner}×内接合面 {inner}")
    FZ = fZ * 1e-3 / (dS + dP)
    r.item("F_Z", "嵌入引起的预紧力损失", FZ, "N", "f_Z/(δ_S + δ_P)")
    dFVth = lK * (inp.alpha_S * inp.dT_S - inp.alpha_P * inp.dT_P) / (dS + dP)
    r.item("ΔF'_Vth", "温度引起的预紧力变化(正=损失)", dFVth, "N",
           "l_K·(α_S·ΔT_S − α_P·ΔT_P)/(δ_S + δ_P)")
    steps.append(r.step)
    dFVth_loss = max(dFVth, 0.0)

    # ------------------------------------------------------------------ R5
    r = Recorder("R5", "最小装配预紧力 F_Mmin")
    FMmin = FKerf + (1 - Phi) * inp.FA_max + FZ + dFVth_loss
    r.item("F_Mmin", "最小装配预紧力", FMmin, "N", "F_Kerf + (1 − Φ)·F_Amax + F_Z + ΔF'_Vth")
    steps.append(r.step)

    # ------------------------------------------------------------------ R6
    r = Recorder("R6", "最大装配预紧力 F_Mmax")
    FMmax = inp.alpha_A * FMmin
    r.item("F_Mmax", "最大装配预紧力", FMmax, "N", "α_A·F_Mmin")
    steps.append(r.step)

    # ------------------------------------------------------------------ R7
    r = Recorder("R7", "装配应力与允许装配预紧力 F_Mzul")
    kG = P / (math.pi * g["d2"]) + 1.155 * inp.mu_G_min
    k = 3 * g["d2"] * (d0 ** 2 - db ** 2) / (2 * (d0 ** 3 - db ** 3)) * kG  # db=0 时即 3/2·d2/d0·(...)
    FMzul_calc = A0 * inp.nu * Rp02 / math.sqrt(1 + 3 * k ** 2)
    r.item("ν", "屈服强度利用率", inp.nu, "")
    r.item("μ_Gmin", "螺纹最小摩擦系数", inp.mu_G_min, "")
    r.item("F_Mzul,calc", "允许装配预紧力(公式)", FMzul_calc, "N",
           "A_0·ν·R_p0.2min / √(1 + 3·[3/2·d2/d0·(P/(π·d2) + 1.155·μ_Gmin)]²)  (R7/2；空心螺栓用 W_Ppl=π/12·(d0³−d_b³))")
    FMTab = inp.F_Mzul_override or FMzul_calc
    if inp.F_Mzul_override:
        r.item("F_MTab", "表 A1–A4 预紧力值", FMTab, "N")
    if inp.overelastic:
        FMzul = FMTab / inp.nu
        r.item("F_Mzul", "允许装配预紧力(超弹性拧紧)", FMzul, "N", "F_MTab/ν")
    else:
        FMzul = FMTab
        r.item("F_Mzul", "允许装配预紧力", FMzul, "N")
    sigM = FMzul / A0
    tauM = FMzul * g["d2"] / 2 * kG / (math.pi / 16 * (d0 ** 4 - db ** 4) / d0)
    r.item("σ_M,zul", "装配拉应力", sigM, "N/mm²", "F_Mzul/A_0")
    r.item("τ_M", "装配扭转应力", tauM, "N/mm²", "M_G/W_P")
    r.item("σ_red,M", "装配等效应力", math.sqrt(sigM ** 2 + 3 * tauM ** 2), "N/mm²", "√(σ_M² + 3·τ_M²) = ν·R_p0.2min")
    r.check("F_Mmax ≤ F_Mzul  (R7/3)", FMmax, FMzul, "<=")
    if FMmax > FMzul:
        r.note("F_Mmax 超过允许值：可选更大规格/更高强度等级、降低 α_A（改进拧紧方法）或减少所需夹紧力。")
    steps.append(r.step)

    # ------------------------------------------------------------------ R8
    r = Recorder("R8", "工作应力校核")
    FSAmax = Phi * inp.FA_max
    dFVth_gain = min(dFVth, 0.0)  # R8/R10: ΔF_Vth > 0 时取 0
    FSmax = FMzul + FSAmax - dFVth_gain
    r.item("F_SAmax", "螺栓附加载荷", FSAmax, "N", "Φ·F_Amax")
    r.item("F_Smax", "螺栓最大载荷", FSmax, "N", "F_Mzul + Φ·F_Amax − ΔF_Vth  (R8/1，ΔF_Vth>0 取 0)")
    sigz = FSmax / A0
    MG = FMzul * g["d2"] / 2 * (P / (math.pi * g["d2"]) + 1.155 * inp.mu_G_min)
    WP = math.pi / 16 * (d0 ** 4 - db ** 4) / d0
    tau = MG / WP
    kt = 0.5
    sred = math.sqrt(sigz ** 2 + 3 * (kt * tau) ** 2)
    r.item("σ_zmax", "最大拉应力", sigz, "N/mm²", "F_Smax/A_0")
    r.item("M_G", "螺纹力矩", MG, "N·mm", "F_Mzul·d2/2·(P/(π·d2) + 1.155·μ_Gmin)")
    r.item("W_P", "抗扭截面系数", WP, "mm³", "π/16·(d0⁴ − d_b⁴)/d0" if db else "π·d0³/16")
    r.item("τ_max", "最大扭转应力", tau, "N/mm²", "M_G/W_P")
    r.item("k_τ", "扭转应力折减系数", kt, "")
    r.item("σ_red,B", "工作等效应力", sred, "N/mm²", "√(σ_zmax² + 3·(k_τ·τ_max)²)")
    SF = Rp02 / sred
    r.item("S_F", "屈服安全系数", SF, "", "R_p0.2min/σ_red,B")
    r.check("S_F ≥ 1.0  (R8/5-2)", SF, T.S_F_MIN)
    SF0 = Rp02 / sigz
    r.item("S_F(无扭转)", "扭转应力完全消失/无扭拧紧时", SF0, "", "R_p0.2min/σ_zmax  (R8/6-2)")
    FKR1min = None
    if inp.overelastic:
        # 超弹性拧紧：屈服后首次加载，按式 (163)/(179)/(181) 校核残余预紧力与夹紧力
        r.step.items.clear(); r.step.checks.clear()
        SF = None
        FPAmax = (1 - Phi) * inp.FA_max
        WPpl = math.pi / 12 * (d0 ** 3 - db ** 3)
        def FV1_of(FMz, muG):
            MG_ = FMz * g["d2"] / 2 * (P / (math.pi * g["d2"]) + 1.155 * muG)
            return MG_, A0 * math.sqrt((Rp02 * inp.k_v) ** 2 - 3 * (kt * MG_ / WPpl) ** 2) - FSAmax - dFVth - FZ
        MG1, FV1 = FV1_of(FMzul, inp.mu_G_min)
        r.item("F_SAmax / F_PAmax", "附加载荷 / 被夹件卸载力", f"{FSAmax:.6g} / {FPAmax:.6g}", "N", "Φ·F_Amax / (1 − Φ)·F_Amax")
        r.item("W_Ppl", "全塑性抗扭截面系数", WPpl, "mm³", "π/12·(d0³ − d_b³)")
        r.item("M_G", "螺纹力矩 (μ_Gmin)", MG1, "N·mm", "F_Mzul·d2/2·(P/(π·d2) + 1.155·μ_Gmin)")
        r.item("k_v / k_τ", "", f"{inp.k_v} / {kt}", "")
        r.item("F_V1", "首次加载后的预紧力", FV1, "N",
               "A_0·√((R_p0.2min·k_v)² − 3·(k_τ·M_G/W_Ppl)²) − F_SAmax − ΔF_Vth − F_Z  (式 163)")
        r.check("F_V1 > F_Mmin", FV1, round(FMmin, 3))
        if inp.F_MTab_muGmax:
            FMTab_max = inp.F_MTab_muGmax
        else:
            kmax = 3 * g["d2"] * (d0 ** 2 - db ** 2) / (2 * (d0 ** 3 - db ** 3)) * (P / (math.pi * g["d2"]) + 1.155 * inp.mu_G_max)
            FMTab_max = A0 * inp.nu * Rp02 / math.sqrt(1 + 3 * kmax ** 2)
        FMzul_min = FMTab_max / inp.nu
        r.item("F_Mzul,min", "μ_Gmax 时的允许装配预紧力", FMzul_min, "N", "F_MTab(μ_Gmax)/ν")
        MG2, FV1mu = FV1_of(FMzul_min, inp.mu_G_max)
        r.item("M_G(μmax)", "螺纹力矩 (μ_Gmax)", MG2, "N·mm")
        r.item("F_V1(μmax)", "μ_Gmax 时首次加载后的预紧力", FV1mu, "N")
        FV1min = min(FV1mu, FMzul_min - FZ - dFVth_loss)
        r.item("F_V1min", "最小残余预紧力", FV1min, "N", "min{F_V1(μmax); F_M0.2min − F_Z − ΔF_Vth}  (式 181)")
        FKR1min = FV1min - FPAmax
        r.item("F_KR1min", "最小残余夹紧力", FKR1min, "N", "F_V1min − F_PAmax  (式 179)")
        r.check("F_KR1min > F_Kerf", FKR1min, round(FKerf, 3))
    steps.append(r.step)

    # ------------------------------------------------------------------ R9
    r = Recorder("R9", "交变应力（疲劳）校核")
    FSAo = Phi * inp.FA_max
    FSAu = Phi * inp.FA_min
    sig_a = (FSAo - FSAu) / (2 * g["As"])
    r.item("F_SAo / F_SAu", "附加载荷上/下限", f"{FSAo:.6g} / {FSAu:.6g}", "N", "Φ·F_Amax / Φ·F_Amin")
    r.item("σ_a", "交变应力幅", sig_a, "N/mm²", "(F_SAo − F_SAu)/(2·A_S)")
    sASV = 0.85 * (150 / d + 45)
    if inp.rolled == "before_HT":
        sAS = sASV
        r.item("σ_ASV", "疲劳极限(热处理前滚压)", sASV, "N/mm²", "0.85·(150/d + 45)")
    else:
        F02 = g["As"] * Rp02
        FSm = (FSAo + FSAu) / 2 + FMzul
        sAS = (2 - FSm / F02) * sASV
        r.item("σ_ASG", "疲劳极限(热处理后滚压)", sAS, "N/mm²", "(2 − F_Sm/F_0.2min)·σ_ASV")
    SD = sAS / sig_a if sig_a > 1e-9 else float("inf")
    if math.isinf(SD):
        r.note("无交变载荷，不需要疲劳校核。")
    else:
        r.item("S_D", "疲劳安全系数", SD, "", "σ_AS/σ_a")
        r.check("S_D ≥ 1.0", SD, T.S_D_MIN)
    if eccentric and inp.a > 0 and inp.FA_max != 0:
        r.step.items = [it for it in r.step.items if it.symbol not in ("σ_a", "S_D")]
        r.step.checks.clear()
        lSKf = 0.5 if inp.head_type == "hex" else 0.4
        lers = g["d3"] ** 4 * (lSKf * d / d ** 4 + sum(l / di ** 4 for l, di in secs) + lGew / g["d3"] ** 4
                               + lM / d ** 4 + 0.5 * d / g["d3"] ** 4)
        Ibar = I_Bers - math.pi / 64 * dh ** 4
        fac = 1 + (1 / Phi - inp.s_sym / inp.a) * (lK / lers) * (ES / EP) * (math.pi * inp.a * g["ds"] ** 3) / (8 * Ibar)
        sSAbo = fac * Phi * inp.FA_max / g["As"]
        sSAbu = fac * Phi * inp.FA_min / g["As"]
        sab = (sSAbo - sSAbu) / 2
        r.item("Ī_Bers", "扣除孔后的替代惯性矩", Ibar, "mm⁴", "I_Bers − π/64·d_h⁴")
        r.item("l_ers", "螺栓弯曲替代长度", lers, "mm", "d3⁴·[l_SK/d⁴ + Σl_i/d_i⁴ + l_Gew/d3⁴ + l_M/d⁴ + 0.5d/d3⁴]")
        r.item("σ_SAbo", "附加拉弯应力(上)", sSAbo, "N/mm²",
               "[1 + (1/Φ_en* − s_sym/a)·(l_K/l_ers)·(E_S/E_P)·π·a·d_S³/(8·Ī_Bers)]·Φ_en*·F_Amax/A_S  (式 188)")
        r.item("σ_SAbu", "附加拉弯应力(下)", sSAbu, "N/mm²")
        r.item("σ_ab", "交变应力幅(含弯曲)", sab, "N/mm²", "(σ_SAbo − σ_SAbu)/2  (R9/2)")
        SD = sAS / sab if sab > 1e-9 else float("inf")
        if not math.isinf(SD):
            r.item("S_D", "疲劳安全系数", SD, "", "σ_AS/σ_ab  (R9/4)")
            r.check("S_D ≥ 1.0", SD, T.S_D_MIN)
    steps.append(r.step)

    # ------------------------------------------------------------------ R10
    r = Recorder("R10", "表面压力校核")
    Apmin = math.pi / 4 * (dW ** 2 - dha ** 2)
    Ap_nut = math.pi / 4 * ((inp.d_w_nut or dW) ** 2 - dha ** 2)
    pM = FMzul / Apmin
    FVmax = FMzul - FZ
    pB = (FVmax + FSAmax - dFVth_gain) / Apmin
    pG_head = _plate_pG(inp.plates[0])
    r.item("A_pmin", "最小支承面积", Apmin, "mm²", "π/4·(d_W² − d_ha²)")
    r.item("p_Mmax", "装配状态表面压力", pM, "N/mm²", "F_Mzul/A_pmin")
    r.item("F_Vmax", "工作状态最大预紧力", FVmax, "N", "F_Mzul − F_Z")
    r.item("p_Bmax", "工作状态表面压力", pB, "N/mm²", "(F_Vmax + F_SAmax − ΔF_Vth)/A_pmin  (R10/2)")
    if pB <= pM and not inp.overelastic:
        r.note("F_Z > Φ·F_Amax，p_Bmax < p_Mmax，工作状态无需另行校核（同算例 B1）。")
    r.item("p_G", "头部侧极限表面压力 (表 A9)", pG_head, "N/mm²")
    if inp.overelastic:
        r.step.items.clear()
        pmax_h = 1.4 * FMTab / Apmin
        r.item("A_pmin", "头部侧最小支承面积", Apmin, "mm²", "π/4·(d_W² − d_ha²)")
        r.item("p_max", "头部侧最大表面压力", pmax_h, "N/mm²", "1.4·F_MTab/A_pmin  (R10/3)")
        r.item("p_G", "头部侧极限表面压力", pG_head, "N/mm²")
        p_head = pmax_h
    else:
        r.item("p_G", "头部侧极限表面压力 (表 A9)", pG_head, "N/mm²")
        p_head = max(pM, pB)
    SP = pG_head / p_head
    r.item("S_P", "表面压力安全系数(头部侧)", SP, "", "p_G/p_max  (R10/4)")
    r.check("S_P ≥ 1.0 (头部侧)", SP, T.S_P_MIN)
    SP_min = SP
    if inp.joint_type == "DSV" and len(inp.plates) > 1:
        pG_nut = _plate_pG(inp.plates[-1])
        if inp.overelastic:
            p_nut = 1.4 * FMTab / Ap_nut
        else:
            p_nut = max(FMzul, FVmax + FSAmax - dFVth_gain) / Ap_nut
        if inp.d_w_nut:
            r.item("A_pMu,min", "螺母侧最小支承面积", Ap_nut, "mm²", "π/4·(d_W,Mu² − d_ha²)")
        r.item("p_Mu,max", "螺母侧最大表面压力", p_nut, "N/mm²")
        SPn = pG_nut / p_nut
        r.item("S_P,M", "螺母侧表面压力安全系数", SPn, "", "p_G,M/p_max")
        r.check("S_P ≥ 1.0 (螺母侧)", SPn, T.S_P_MIN)
        SP_min = min(SP, SPn)
    steps.append(r.step)

    # ------------------------------------------------------------------ R11
    r = Recorder("R11", "最小旋合长度 m_ges,min")
    m_eff_min = None
    m_ges_min = None
    if inp.joint_type == "DSV" and not inp.Rm_M:
        r.note("采用与螺栓强度等级匹配的标准螺母，可不计算（同算例 B2）。")
    else:
        mat_M = T.PLATE_MATERIALS.get(inp.plates[-1].material, {})
        Rm_M = inp.Rm_M or mat_M.get("Rm", 340)
        tBM = inp.tauB_M or mat_M.get("tauB", 0.6 * Rm_M)
        # 强度比用公称尺寸 (式 199)
        Rs = d * (P / 2 + (d - g["D2"]) * TAN30) / (g["D1"] * (P / 2 + (g["d2"] - g["D1"]) * TAN30)) * Rm_M / Rm_S
        if inp.s_nut and 1.4 <= inp.s_nut / d <= 1.9:
            sd = inp.s_nut / d
            C1 = 3.8 * sd - sd ** 2 - 2.61
        else:
            C1 = 1.0
        dmin = inp.d_min or d
        d2min = inp.d2_min or g["d2"]
        D1max = inp.D1_max or g["D1"]
        D2max = inp.D2_max or g["D2"]
        if inp.F_mS_override:
            FmS = inp.F_mS_override
            FmS_txt = "F_mS（输入值）"
        elif db > 0:
            FmS = FMzul
            FmS_txt = "空心螺栓取 F_mS = F_Mzul（同算例 B3）"
        else:
            FmS = inp.Rm_max_factor * Rm_S * g["As"]
            FmS_txt = f"{inp.Rm_max_factor}·R_m,min·A_S"
        r.item("R_m,M", "内螺纹件抗拉强度", Rm_M, "N/mm²")
        r.item("R_S", "强度比", Rs, "",
               "d·[P/2 + (d − D2)·tan30°] / (D1·[P/2 + (d2 − D1)·tan30°]) · R_mM/R_mS  (式 199)")
        r.item("C_1", "螺母胀大系数", C1, "", "3.8·s/d − (s/d)² − 2.61 (1.4≤s/d≤1.9)，否则 1  (式 201)")
        r.item("F_mS", "螺栓破断力", FmS, "N", FmS_txt)
        if (inp.d_min, inp.d2_min, inp.D1_max, inp.D2_max) != (None, None, None, None):
            r.item("d_min / d2_min / D1_max / D2_max", "螺纹公差极限尺寸",
                   f"{dmin} / {d2min:.4g} / {D1max:.4g} / {D2max:.4g}", "mm")
        if Rs < 1:
            Rsc = max(Rs, 0.4)
            C3 = 0.728 + 1.769 * Rsc - 2.896 * Rsc ** 2 + 1.296 * Rsc ** 3
            r.item("τ_BM", "内螺纹件抗剪强度", tBM, "N/mm²")
            r.item("C_3", "内螺纹弯曲变形系数", C3, "", "0.728 + 1.769R_S − 2.896R_S² + 1.296R_S³  (式 202/203)")
            r.note("R_S < 1：内螺纹（螺母/螺纹孔）为危险侧。")
            m_eff_min = FmS * P / (C1 * C3 * tBM * (P / 2 + (dmin - D2max) * TAN30) * math.pi * dmin)
            r.item("m_eff,min", "最小有效旋合长度", m_eff_min, "mm",
                   "F_mS·P / (C_1·C_3·τ_BM·[P/2 + (d − D2)·tan30°]·π·d)  (式 207/210)")
        else:
            tBS = T.SHEAR_RATIO[inp.strength_class] * Rm_S
            C2 = 1.187 if Rs >= 2.2 else (5.594 - 13.682 * Rs + 14.107 * Rs ** 2 - 6.057 * Rs ** 3 + 0.9353 * Rs ** 4)
            r.item("τ_BS", "螺栓抗剪强度", tBS, "N/mm²", "(τ_B/R_m)·R_m,min  (表 7)")
            r.item("C_2", "外螺纹弯曲变形系数", C2, "", "5.594 − 13.682R_S + 14.107R_S² − 6.057R_S³ + 0.9353R_S⁴  (式 211/212)")
            r.note("R_S ≥ 1：螺栓外螺纹为危险侧。")
            m_eff_min = FmS * P / (C1 * C2 * tBS * (P / 2 + (d2min - D1max) * TAN30) * math.pi * dmin)
            r.item("m_eff,min", "最小有效旋合长度", m_eff_min, "mm",
                   "F_mS·P / (C_1·C_2·τ_BS·[P/2 + (d2 − D1)·tan30°]·π·d)  (式 213)")
        m_ges_min = m_eff_min + inp.m_z_factor * P
        r.item("m_ges,min", "所需总旋合长度", m_ges_min, "mm", f"m_eff,min + {inp.m_z_factor}·P  (式 208)")
        if inp.m_ges:
            r.item("m_ges,vorh", "现有总旋合长度", inp.m_ges, "mm")
            r.item("m_eff,vorh", "现有有效旋合长度", inp.m_ges - inp.m_z_factor * P, "mm", f"m_ges,vorh − {inp.m_z_factor}·P")
            r.check("m_ges,vorh ≥ m_ges,min", inp.m_ges, round(m_ges_min, 3))
    steps.append(r.step)

    # ------------------------------------------------------------------ R12
    r = Recorder("R12", "防滑安全系数 S_G 与剪切应力 τ_Qmax")
    if inp.overelastic:
        FKRmin = FKR1min
        r.item("F_KRmin", "最小残余夹紧力 (取 R8 的 F_KR1min)", FKRmin, "N")
    else:
        FKRmin = FMzul / inp.alpha_A - (1 - Phi) * inp.FA_max - FZ - dFVth_loss
        r.item("F_KRmin", "最小残余夹紧力", FKRmin, "N", "F_Mzul/α_A − (1 − Φ)·F_Amax − F_Z − ΔF_Vth  (R12/1，ΔF_Vth<0 取 0)")
    SG = None
    if FKQ > 0:
        r.item("F_KQerf", "防滑所需夹紧力", FKQ, "N", "(R12/2)")
        SG = FKRmin / FKQ
        sg_min = T.S_G_MIN_DYNAMIC if inp.alternating_shear else T.S_G_MIN_STATIC
        r.item("S_G", "防滑安全系数", SG, "", "F_KRmin/F_KQerf  (R12/4)")
        r.check(f"S_G ≥ {sg_min}", SG, sg_min)
    if inp.FQ_max > 0:
        if inp.A_tau_mode == "shank":
            Atau = math.pi / 4 * d1 ** 2 - Ab
            r.item("A_τ", "剪切面积(光杆)", Atau, "mm²", "π/4·d_τ²，d_τ = d 或 d_i  (式 219)")
        else:
            Atau = g["As"]
            r.item("A_τ", "剪切面积(螺纹)", Atau, "mm²", "π/4·d_S²  (式 219)")
        tQ = inp.FQ_max / Atau
        RmN = T.STRENGTH_CLASSES[inp.strength_class]["Rm_nom"]
        tauB = T.SHEAR_RATIO[inp.strength_class] * RmN
        r.item("τ_Qmax", "最大剪切应力", tQ, "N/mm²", "F_Qmax/A_τ  (R12/5)")
        r.item("τ_B", "螺栓抗剪强度", tauB, "N/mm²", f"(τ_B/R_m)·R_m = {T.SHEAR_RATIO[inp.strength_class]}·{RmN}  (表 7)")
        SA = tauB / tQ
        r.item("S_A", "抗剪安全系数", SA, "", "τ_B/τ_Qmax  (R12/7)")
        r.check("S_A ≥ 1.1", SA, T.S_A_MIN)
    if FKP > 0:
        r.check("F_KRmin ≥ F_KP (密封)", FKRmin, FKP)
    if FKA > 0:
        r.check("F_KRmin ≥ F_KA (不开缝)", FKRmin, round(FKA, 3))
    if FKQ == 0 and FKP == 0 and FKA == 0:
        r.check("F_KRmin ≥ 0", FKRmin, 0.0)
    steps.append(r.step)

    # ------------------------------------------------------------------ R13
    r = Recorder("R13", "拧紧力矩 M_A")
    DKm = (dW + dha) / 2
    MA = FMzul * (0.16 * P + 0.58 * g["d2"] * inp.mu_G_min + DKm / 2 * inp.mu_K_min)
    r.item("D_Km", "头部摩擦有效直径", DKm, "mm", "(d_W + d_ha)/2，d_ha 缺省 = d_h")
    r.item("M_A", "拧紧力矩", MA / 1000, "N·m", "F_Mzul·(0.16·P + 0.58·d2·μ_Gmin + D_Km/2·μ_Kmin)  (R13/1)")
    MA_max_mu = FMzul * (0.16 * P + 0.58 * g["d2"] * inp.mu_G_max + DKm / 2 * inp.mu_K_max)
    r.item("F_M(μmax)", "按 M_A 拧紧、μ 取最大时的预紧力", FMzul * MA / MA_max_mu, "N")
    if inp.overelastic:
        r.step.items.clear()
        r.note("超弹性拧紧（转角/屈服点控制），不按扭矩确定 M_A（同算例 B4）。")
        MA = None
    steps.append(r.step)

    all_ok = all(c.ok for s in steps for c in s.checks)
    summary = {
        "F_Kerf": FKerf, "Phi": Phi, "F_Z": FZ, "F_Mmin": FMmin, "F_Mmax": FMmax,
        "F_Mzul": FMzul, "S_F": SF, "S_D": None if math.isinf(SD) else SD, "S_P": SP_min,
        "m_eff_min": m_eff_min, "m_ges_min": m_ges_min, "F_KRmin": FKRmin, "S_G": SG,
        "M_A_Nm": None if MA is None else MA / 1000,
        "delta_S": dS, "delta_P": dP,
    }
    return CalcResult(ok=all_ok, steps=steps, summary=summary)


def _plate_E(p) -> float:
    return p.E or T.PLATE_MATERIALS.get(p.material, {}).get("E", 205000)


def _plate_pG(p) -> float:
    return p.pG or T.PLATE_MATERIALS.get(p.material, {}).get("pG", 490)


def _plate_Rm(p) -> float:
    return T.PLATE_MATERIALS.get(p.material, {}).get("Rm", 340)
