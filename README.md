# VDI 2230 螺栓连接计算程序（前后端分离）

按 VDI 2230 Blatt 1 (2015) 的计算步骤 R0–R13 逐步计算，每一步输出公式、数值和校核结果。

## 目录
- `backend/`  Python FastAPI 后端
  - `app/calc/engine.py`  R0–R13 计算核心（每步一个区块，公式写在注释与输出里）
  - `app/calc/tables.py`  附表数据（螺纹尺寸、强度等级、材料 p_G、嵌入量表 5、拧紧系数表 A8）
  - `app/calc/examples.py` 算例
  - `tests/`  测试
- `frontend/`  Vue 3 + Vite 前端

## 运行
后端：
```
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000     # 接口文档 http://localhost:8000/docs
pytest -q                                     # 运行测试
```
前端：
```
cd frontend
npm install
npm run dev        # http://localhost:5173 ，/api 自动代理到 8000
npm run build      # 生成 dist/，可放到 nginx，/api 反代到后端
```

## API
- `GET  /api/tables`     附表数据
- `GET  /api/examples`   算例输入
- `POST /api/calculate`  输入 JointInput（见 /docs），返回 steps[R0..R13] + summary

## 已实现
- R0 螺纹几何 (ISO 724)、A_S、细腰杆 d_0
- R1 拧紧系数 α_A
- R2 F_KQ（横向力+扭矩）、F_KP（密封）、F_KA（偏心开缝）
- R3 螺栓柔度（多段光杆/细腰、空心螺栓）；被连接件变形锥/套筒模型（DSV/ESV）；同心 Φ_n 与偏心 Φ_en*，I_Bers 自动计算
- R4 嵌入量表 5、温度预紧力变化
- R5/R6 F_Mmin、F_Mmax
- R7 F_Mzul（ν·R_p0.2 等效应力；超弹性拧紧 F_MTab/ν）
- R8 工作等效应力 S_F（k_τ=0.5）；超弹性拧紧时 F_V1、F_KR1min（式 163/179/181）
- R9 疲劳 σ_ASV / σ_ASG、S_D；偏心时含弯曲 σ_SAb（式 188）
- R10 表面压力 S_P（头部侧/螺母侧；超弹性拧紧 1.4·F_MTab/A_p）
- R11 最小旋合长度（R_S、C_1、C_2/C_3，可输入螺纹公差极限尺寸）
- R12 残余夹紧力、防滑 S_G、剪切 S_A、密封/开缝校核
- R13 拧紧力矩 M_A

## 与 VDI 2230-1:2015 原文核对情况
- 计算步骤 R0–R13 的公式已按 2015 版原文逐条核对（ESV 的 δ_PZu=(w−1)·δ_M、F_Kerf=max(F_KQ; F_KP+F_KA)、温度项在各步的取舍、R10 的 F_Vmax=F_Mzul−F_Z、R11 式 199/207/210/213、表 5 嵌入量、表 7 剪切比）。
- 附录 B 的 5 个算例全部录入 `examples.py`，`tests/test_vdi_examples.py` 对每一步的中间值和结果与原文数值逐项比对（共约 180 项）：
  - B1 液压缸活塞（ESV，同心）
  - B2 凸缘联轴器（DSV，横向载荷）
  - B3 飞轮中心空心螺栓（扭矩摩擦传递，空心螺栓，螺纹公差尺寸）
  - B4 连杆盖（偏心夹紧与加载，细腰螺栓，转角控制超弹性拧紧；原文结论 S_G=1.12<1.2 程序同样判为不满足）
  - B5 缸盖螺钉（偏心夹紧与加载，ESV，弯曲附加应力 σ_SAb）
- 原文 R7/R13 直接查表 A1/A2，程序可通过 `F_Mzul_override`（= F_MTab）输入表值；不输入时按式 R7/2 计算，与表值相差 < 0.3%。拧紧力矩按式 R13/1 计算，与表 A1 相差 < 1%。
- 原文本身有两处算术出入，测试中已注明：B3 的 δ_P（原文 0.1055e-6，按原文公式和数值复算为 0.1081e-6）；B4 的 l_ers（原文 65.98 mm，复算 67.06 mm）。
- B1、B5 的 R11 原文由图 37 查得 m_eff/d；程序按式 207/210 计算，结论一致。
- 尚未实现：表 2 载荷导入系数 n 的自动查取（n 手动输入）、多层不同材料分层计算、开缝后的近似计算（附录 D）、几何辅助量（D_A、s_sym、I_BT 等）需按原文方法自行确定后输入。

## 材料数据
`tables.py` 只预置算例用到的材料。其余材料请在 `backend/data/materials.json` 按格式补充
（E、Rm、Rp02、tauB、pG），启动时自动合并。VDI 原文的表格不随代码分发。

## 实际使用时需要的企业数据
1. 常用螺栓规格/头型/垫圈的实际支承面尺寸 d_W、d_ha、通孔 d_h
2. 拧紧工艺与实测摩擦系数 μ_G、μ_K 范围（表面处理、润滑），以确定 α_A
3. 被连接件材料实测 E、R_m、极限表面压力 p_G
4. 接合面粗糙度 Rz（嵌入量）、接合面摩擦系数 μ_T
5. 典型工况载荷谱：F_A 最大/最小、F_Q、扭矩、弯矩、温度
6. 内螺纹件材料与旋合长度（铝件、铸铁件螺纹孔）
7. 公司内部安全系数要求（S_G、S_D 等是否高于 VDI 推荐值）
