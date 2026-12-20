"""算例输入。

B1 / B2 对应 VDI 2230-1:2015 附录 B 的算例 B1、B2（输入参数按原文），
逐步结果在 tests/test_vdi_examples.py 中与原文数值核对。
demo_* 为程序自带演示算例。
"""
from ..schemas import JointInput, Plate

EXAMPLES = {
    # 算例 B1：液压缸活塞与活塞杆的中心螺钉连接（同心夹紧、同心加载，ESV）
    "B1_液压缸活塞": JointInput(
        joint_type="ESV", thread="M12", head_type="socket", strength_class="10.9",
        l_shank=24,                      # 光杆长 l_1
        plates=[Plate(thickness=42, material="16MnCr5")],   # l_K = l − t = 60 − 13
        D_A=80, d_h=13.5, d_w=17.23,
        d_w_cone=21.11,                  # d_Wm = (d_W + D_St)/2
        cone_w=1,                        # 被夹活塞按 DSV 近似计算变形锥
        E_M=205000, Rm_M=700, tauB_M=460, m_ges=18,          # 活塞杆 C45，m_ges = 60 − 42
        FA_max=24900, FA_min=0, F_K_seal=1000,
        n=0.35, alpha_A=1.8, mu_G_min=0.10, mu_K_min=0.10, mu_G_max=0.14, mu_K_max=0.14,
        Rz_class="10<=Rz<40", embed_load="tension",
        F_Mzul_override=64800,           # 表 A1：M12-10.9，μ_G = 0.10
    ),
    # 算例 B2：刚性凸缘联轴器，横向载荷（DSV，12 个 M16 六角螺栓）
    "B2_凸缘联轴器": JointInput(
        joint_type="DSV", thread="M16", head_type="hex", strength_class="10.9",
        l_shank=42,
        plates=[Plate(thickness=30, material="GJL-250"), Plate(thickness=30, material="GJL-250")],
        D_A=99,                          # D'_Am = (80 + 118)/2
        d_h=17, d_w=22.5, d_ha=17.7,
        E_M=205000,
        FQ_max=8400, q_F=1, mu_T_min=0.15,   # F_Q = 2·M_T/(i·D_t)
        alpha_A=1.6, mu_G_min=0.12, mu_K_min=0.12, mu_G_max=0.18, mu_K_max=0.18,
        Rz_class="Rz<10", embed_load="shear",
        F_Mzul_override=118800,          # 表 A1：M16-10.9，μ_G = 0.12
        A_tau_mode="shank",
    ),
    "demo_DSV": JointInput(
        joint_type="DSV", thread="M12", head_type="hex", strength_class="8.8",
        plates=[Plate(thickness=15, material="C45"), Plate(thickness=15, material="C45")],
        D_A=36, FA_max=8000, FA_min=0, FQ_max=1500, q_F=1, mu_T_min=0.15,
        alpha_A=1.6, mu_G_min=0.10, mu_G_max=0.16, mu_K_min=0.10, mu_K_max=0.16,
        Rz_class="10<=Rz<40", n=0.5,
    ),
}
