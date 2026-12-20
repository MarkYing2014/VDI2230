"""算例输入。

B1 / B2 对应 VDI 2230-1:2015 附录 B 的算例 B1、B2（输入参数按原文），
逐步结果在 tests/test_vdi_examples.py 中与原文数值核对。
demo_* 为程序自带演示算例。
"""
from ..schemas import JointInput, Plate, Section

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
    # 算例 B3：飞轮中心空心螺栓，扭矩摩擦传递（ESV，M27×2，8.8）
    "B3_飞轮中心螺栓": JointInput(
        joint_type="ESV", thread="M27x2", d=27, P=2, head_type="hex", strength_class="8.8",
        sections=[Section(length=16, diameter=24)], d_bore=16,       # l_1+l_2+l_3 = 16，d_0 = 24，d_b = 16
        plates=[Plate(thickness=1.5, material="E295"), Plate(thickness=14.5, material="16MnCr5")],
        D_A=48, D_A_prime=72, d_w=36, d_h=29, d_ha=28,
        E_M=205000, Rm_M=1000, s_nut=50,                            # 曲轴 16MnCr5，s = D_W
        d_min=26.682, d2_min=25.493, D1_max=25.21, m_z_factor=1.2, m_ges=18.5,
        MY_max=110000, r_a=19.5, q_M=1, mu_T_min=0.10,              # r_a = (D_A + D_ha,max)/4
        n=1.0, alpha_A=1.6, mu_G_min=0.12, mu_K_min=0.10, mu_G_max=0.18, mu_K_max=0.16,
        Rz_class="10<=Rz<40", embed_load="shear",
    ),
    # 算例 B4：连杆盖螺栓（偏心夹紧、偏心加载，细腰螺栓，转角控制超弹性拧紧）
    "B4_连杆盖": JointInput(
        joint_type="DSV", thread="M8", head_type="hex", strength_class="12.9",
        sections=[Section(length=22, diameter=5.82), Section(length=6, diameter=9), Section(length=15, diameter=5.82)],
        E_S=210000, E_M=210000,
        plates=[Plate(thickness=25, material="C45", pG=990), Plate(thickness=20, material="C45", pG=990)],
        D_A=18.6, d_w=12.3, d_h=9, d_ha=9, d_w_nut=11.6,        # D_A = √(A_ges·4/π)，A_ges = 272 mm²
        s_sym=0.5, a=9.6, u=6, A_D=208.4, I_BT=3600,              # a = M_b/F_Amax，I_BT = b·c_T³/12
        FA_max=5000, FA_min=0, FQ_max=2440, q_F=1, mu_T_min=0.15,
        n=0.58, alpha_A=1.0, overelastic=True,
        mu_G_min=0.08, mu_G_max=0.14, mu_K_min=0.08, mu_K_max=0.14,
        F_Mzul_override=23800, F_MTab_muGmax=21500,              # 表 A2：M8-12.9 细腰螺栓，μ_G = 0.08 / 0.14
        Rz_class="10<=Rz<40", embed_load="tension",
    ),
    # 算例 B5：缸盖螺钉（偏心夹紧、偏心加载，ESV，M20，最终方案 10.9）
    "B5_缸盖": JointInput(
        joint_type="ESV", thread="M20", head_type="socket", strength_class="10.9",
        l_shank=7.5,                                              # l_1 = l_S − b = 60 − 52.5
        plates=[Plate(thickness=35, material="E295")],
        D_A=39.1, D_A_prime=87.1, d_w=28.87, d_h=22, d_ha=22,     # D_A、D'_A 为原文的平均替代直径
        s_sym=-1.7, a=24, u=13.8, A_D=843, I_BT=109875, I_H_Bers=153930,
        FA_max=20530, FA_min=6160,                                # F_A = π/(4·i)·D_Zi²·p_i
        Rm_M=470, tauB_M=380, m_ges=25,                           # 缸体 E295，m_ges = l_S − l_K
        n=0.28, alpha_A=1.7, mu_G_min=0.10, mu_K_min=0.10, mu_G_max=0.16, mu_K_max=0.16,
        F_Mzul_override=190000,                                   # 表 A1：M20-10.9，μ_G = 0.10
        Rz_class="10<=Rz<40", embed_load="tension",
    ),
    "demo_DSV": JointInput(
        joint_type="DSV", thread="M12", head_type="hex", strength_class="8.8",
        plates=[Plate(thickness=15, material="C45"), Plate(thickness=15, material="C45")],
        D_A=36, FA_max=8000, FA_min=0, FQ_max=1500, q_F=1, mu_T_min=0.15,
        alpha_A=1.6, mu_G_min=0.10, mu_G_max=0.16, mu_K_min=0.10, mu_K_max=0.16,
        Rz_class="10<=Rz<40", n=0.5,
    ),
}
