from typing import Literal, Optional
from pydantic import BaseModel, Field


class Plate(BaseModel):
    thickness: float = Field(..., gt=0, description="板厚 h_i [mm]")
    material: str = Field("S235", description="材料牌号 (表 A9)")
    E: Optional[float] = Field(None, description="弹性模量覆盖值 [N/mm²]")
    pG: Optional[float] = Field(None, description="极限表面压力覆盖值 [N/mm²]")


class Section(BaseModel):
    length: float = Field(..., ge=0, description="螺栓分段长度 l_i [mm]")
    diameter: float = Field(..., gt=0, description="分段直径 d_i [mm]")


class JointInput(BaseModel):
    # ---- 连接型式与螺栓 ----
    joint_type: Literal["DSV", "ESV"] = Field("DSV", description="DSV=穿透螺栓连接(带螺母), ESV=螺钉连接(螺纹孔)")
    thread: str = Field("M10", description="螺纹规格, 例如 M10")
    d: Optional[float] = Field(None, description="自定义公称直径 [mm]")
    P: Optional[float] = Field(None, description="自定义螺距 [mm]")
    head_type: Literal["hex", "socket"] = "hex"
    strength_class: Literal["8.8", "10.9", "12.9"] = "8.8"
    Rp02_override: Optional[float] = None
    E_S: float = Field(205000, description="螺栓弹性模量 [N/mm²]")
    l_shank: float = Field(0.0, ge=0, description="夹紧长度内光杆长度 l_1 [mm]")
    d_shank: Optional[float] = Field(None, description="光杆直径 d_1 (默认=d, 细腰杆填细腰直径)")
    sections: list[Section] = Field(default_factory=list, description="夹紧长度内各光杆/细腰分段 (填写后替代 l_shank/d_shank)")
    d_bore: float = Field(0.0, ge=0, description="空心螺栓内孔直径 d_b [mm]")
    rolled: Literal["before_HT", "after_HT"] = Field("before_HT", description="螺纹滚压在热处理前/后")

    # ---- 被连接件 ----
    plates: list[Plate] = Field(default_factory=lambda: [Plate(thickness=20)])
    D_A: float = Field(..., gt=0, description="被连接件替代外径 D_A [mm]")
    d_h: Optional[float] = Field(None, description="通孔直径 d_h [mm]")
    d_w: Optional[float] = Field(None, description="头部支承面外径 d_W [mm]")
    d_ha: Optional[float] = Field(None, description="支承面内径(倒角) d_ha [mm]")
    d_w_cone: Optional[float] = Field(None, description="计算变形锥用支承直径 (默认=d_W；B1 用 d_Wm=(d_W+D_St)/2)")
    D_A_prime: Optional[float] = Field(None, description="基体外径 D'_A，用于 y=D'_A/d_W (默认=D_A)")
    cone_w: Optional[Literal[1, 2]] = Field(None, description="变形锥模型 w 覆盖：1=按 DSV，2=按 ESV (默认按连接型式)")

    # ---- 螺母 / 内螺纹件 ----
    E_M: Optional[float] = Field(None, description="螺母/内螺纹件弹性模量")
    Rm_M: Optional[float] = Field(None, description="内螺纹件抗拉强度 [N/mm²]")
    tauB_M: Optional[float] = Field(None, description="内螺纹件抗剪强度 τ_BM [N/mm²] (默认取材料库)")
    m_ges: Optional[float] = Field(None, description="实际总旋合长度 m_ges [mm] (有效长度 = m_ges − 2P)")
    Rm_max_factor: float = Field(1.0, description="R11 中螺栓抗拉强度放大系数 (式 210 用 1.2)")
    F_mS_override: Optional[float] = Field(None, description="R11 螺栓破断力 F_mS 覆盖值 [N]（空心螺栓取 F_Mzul，同算例 B3）")
    d_min: Optional[float] = Field(None, description="R11 外螺纹大径下限 d_min [mm] (空=公称)")
    d2_min: Optional[float] = Field(None, description="R11 外螺纹中径下限 d2_min [mm]")
    D1_max: Optional[float] = Field(None, description="R11 内螺纹小径上限 D1_max [mm]")
    D2_max: Optional[float] = Field(None, description="R11 内螺纹中径上限 D2_max [mm]")
    m_z_factor: float = Field(2.0, description="旋合长度附加量 m_z = 系数·P (式 208–213 为 2)")
    s_nut: Optional[float] = Field(None, description="螺母对边宽度 s [mm]")

    # ---- 载荷 ----
    FA_max: float = Field(0.0, description="最大轴向工作载荷 F_A,max [N]")
    FA_min: float = Field(0.0, description="最小轴向工作载荷 F_A,min [N]")
    FQ_max: float = Field(0.0, ge=0, description="最大横向载荷 F_Q,max [N]")
    MY_max: float = Field(0.0, ge=0, description="接合面扭矩 M_Y,max [N·mm]")
    r_a: float = Field(0.0, ge=0, description="扭矩摩擦半径 r_a [mm]")
    q_F: int = Field(1, ge=1, description="传递横向力的接合面数")
    q_M: int = Field(1, ge=1, description="传递扭矩的接合面数")
    F_K_seal: float = Field(0.0, ge=0, description="密封所需夹紧力 F_KP [N]")
    A_tau_mode: Literal["shank", "thread"] = Field("shank", description="剪切面在光杆(A_N/A_1)还是螺纹(A_S)")
    alternating_shear: bool = Field(False, description="横向载荷是否交变 (影响 S_G 要求)")

    # ---- 偏心 (留空为同心) ----
    s_sym: float = Field(0.0, description="螺栓轴到对称轴距离 s_sym [mm]")
    a: float = Field(0.0, description="载荷作用线到对称轴距离 a [mm]")
    u: float = Field(0.0, description="开缝边缘到对称轴距离 u [mm]")
    I_Bers: Optional[float] = Field(None, description="替代弯曲惯性矩 I_Bers [mm^4]")
    I_BT: Optional[float] = Field(None, description="接合面惯性矩 I_BT [mm^4]")
    A_D: Optional[float] = Field(None, description="接合面面积 A_D [mm²]")
    MB_max: float = Field(0.0, description="工作弯矩 M_B,max [N·mm]")
    I_H_Bers: Optional[float] = Field(None, description="替代套筒部分惯性矩 I^H_Bers [mm^4] (默认=I_BT)，用于自动计算 I_Bers")

    # ---- 系数 ----
    n: float = Field(0.5, gt=0, le=1, description="载荷导入系数 n")
    alpha_A: float = Field(1.6, ge=1, description="拧紧系数 α_A")
    overelastic: bool = Field(False, description="超弹性拧紧（屈服点/转角控制拧紧超过屈服点）")
    F_MTab_muGmax: Optional[float] = Field(None, description="超弹性拧紧：μ_G,max 时的表值 F_MTab [N] (空=按式计算)")
    k_v: float = Field(1.15, description="超弹性拧紧：应变硬化系数 k_v")
    d_w_nut: Optional[float] = Field(None, description="螺母支承面外径 d_W,Mu [mm] (空=d_W)")
    F_Mzul_override: Optional[float] = Field(None, description="F_Mzul 取表 A1–A4 的 F_MTab [N] (空=按式 R7/2 计算)")
    nu: float = Field(0.9, gt=0, le=1, description="拧紧时屈服强度利用率 ν")
    mu_G_min: float = Field(0.10, gt=0)
    mu_G_max: float = Field(0.16, gt=0)
    mu_K_min: float = Field(0.10, gt=0)
    mu_K_max: float = Field(0.16, gt=0)
    mu_T_min: float = Field(0.15, gt=0, description="接合面摩擦系数 μ_T,min")
    Rz_class: Literal["Rz<10", "10<=Rz<40", "40<=Rz<160"] = "10<=Rz<40"
    embed_load: Literal["tension", "shear"] = "tension"
    f_Z_override: Optional[float] = Field(None, description="嵌入量覆盖值 [µm]")

    # ---- 温度 ----
    alpha_S: float = Field(11.5e-6, description="螺栓线膨胀系数 [1/K]")
    alpha_P: float = Field(11.5e-6, description="被连接件线膨胀系数 [1/K]")
    dT_S: float = Field(0.0, description="螺栓温升 [K]")
    dT_P: float = Field(0.0, description="被连接件温升 [K]")


class Item(BaseModel):
    symbol: str
    name: str
    formula: str = ""
    value: float | str
    unit: str = ""


class Check(BaseModel):
    name: str
    value: float
    limit: float
    relation: str = ">="
    ok: bool


class Step(BaseModel):
    id: str
    title: str
    items: list[Item] = []
    checks: list[Check] = []
    notes: list[str] = []


class CalcResult(BaseModel):
    ok: bool
    steps: list[Step]
    summary: dict
