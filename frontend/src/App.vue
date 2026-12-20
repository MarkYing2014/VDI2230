<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { getTables, getExamples, calculate } from './api.js'

const tables = ref(null)
const examples = ref({})
const input = reactive({})
const result = ref(null)
const error = ref('')
const loading = ref(false)
const openSteps = ref(new Set())

const groups = [
  { title: '连接型式与螺栓', fields: [
    ['joint_type', '连接型式', 'select', [['DSV', 'DSV 穿透螺栓+螺母'], ['ESV', 'ESV 螺钉+螺纹孔']]],
    ['thread', '螺纹规格', 'thread'],
    ['d', '自定义公称直径 d [mm]', 'number'],
    ['P', '自定义螺距 P [mm]', 'number'],
    ['head_type', '头部型式', 'select', [['hex', '六角头'], ['socket', '内六角圆柱头']]],
    ['strength_class', '强度等级', 'select', [['8.8', '8.8'], ['10.9', '10.9'], ['12.9', '12.9']]],
    ['l_shank', '夹紧长度内光杆长 l₁ [mm]', 'number'],
    ['d_shank', '光杆/细腰直径 [mm] (空=d)', 'number'],
    ['d_bore', '空心螺栓内孔 d_b [mm]', 'number'],
    ['E_S', '螺栓弹性模量 E_S [N/mm²]', 'number'],
    ['rolled', '螺纹滚压', 'select', [['before_HT', '热处理前'], ['after_HT', '热处理后']]],
  ]},
  { title: '被连接件', fields: [
    ['D_A', '替代外径 D_A [mm]', 'number'],
    ['d_h', '通孔直径 d_h [mm] (空=标准)', 'number'],
    ['d_w', '支承面外径 d_W [mm] (空=标准)', 'number'],
    ['d_ha', '支承面内径 d_ha [mm] (空=d_h)', 'number'],
    ['d_w_cone', '变形锥支承直径 [mm] (空=d_W)', 'number'],
    ['D_A_prime', "基体外径 D'_A [mm] (空=D_A)", 'number'],
    ['cone_w', '变形锥模型', 'select', [[null, '按连接型式'], [1, '按 DSV 近似 (w=1)'], [2, '按 ESV (w=2)']]],
  ]},
  { title: '螺母 / 内螺纹件', fields: [
    ['E_M', '弹性模量 E_M [N/mm²]', 'number'],
    ['Rm_M', '抗拉强度 R_m,M [N/mm²]', 'number'],
    ['tauB_M', '抗剪强度 τ_BM [N/mm²]', 'number'],
    ['m_ges', '实际总旋合长度 m_ges [mm]', 'number'],
    ['Rm_max_factor', '螺栓 R_m 放大系数 (式210 用 1.2)', 'number'],
    ['s_nut', '螺母对边/等效外径 s [mm]', 'number'],
    ['d_w_nut', '螺母支承外径 d_W,Mu [mm]', 'number'],
    ['F_mS_override', 'R11 破断力 F_mS [N] (空=自动)', 'number'],
    ['d_min', 'd_min [mm] (公差下限)', 'number'],
    ['d2_min', 'd2_min [mm]', 'number'],
    ['D1_max', 'D1_max [mm]', 'number'],
    ['D2_max', 'D2_max [mm]', 'number'],
    ['m_z_factor', '旋合附加量系数 (m_z = 系数·P)', 'number'],
  ]},
  { title: '载荷', fields: [
    ['FA_max', 'F_A,max [N]', 'number'], ['FA_min', 'F_A,min [N]', 'number'],
    ['FQ_max', 'F_Q,max [N]', 'number'], ['q_F', '传递横向力接合面数 q_F', 'number'],
    ['MY_max', '接合面扭矩 M_Y [N·mm]', 'number'], ['r_a', '摩擦半径 r_a [mm]', 'number'],
    ['F_K_seal', '密封夹紧力 F_KP [N]', 'number'],
    ['A_tau_mode', '剪切面位置', 'select', [['shank', '光杆'], ['thread', '螺纹']]],
    ['alternating_shear', '横向载荷交变', 'checkbox'],
  ]},
  { title: '偏心 (同心留 0)', fields: [
    ['s_sym', 's_sym [mm]', 'number'], ['a', 'a [mm]', 'number'], ['u', 'u [mm]', 'number'],
    ['I_Bers', 'I_Bers [mm⁴] (空=自动)', 'number'], ['I_BT', 'I_BT [mm⁴]', 'number'], ['I_H_Bers', 'I^H_Bers [mm⁴] (空=I_BT)', 'number'], ['A_D', 'A_D [mm²]', 'number'],
    ['MB_max', 'M_B,max [N·mm]', 'number'],
  ]},
  { title: '系数', fields: [
    ['overelastic', '超弹性拧紧(转角/屈服点控制)', 'checkbox'],
    ['F_MTab_muGmax', '超弹性：μ_Gmax 时 F_MTab [N]', 'number'],
    ['k_v', '超弹性：k_v', 'number'],
    ['alpha_A', '拧紧系数 α_A', 'number'], ['F_Mzul_override', 'F_Mzul 取表值 F_MTab [N] (空=公式)', 'number'], ['nu', '利用率 ν', 'number'], ['n', '载荷导入系数 n', 'number'],
    ['mu_G_min', 'μ_G,min', 'number'], ['mu_G_max', 'μ_G,max', 'number'],
    ['mu_K_min', 'μ_K,min', 'number'], ['mu_K_max', 'μ_K,max', 'number'],
    ['mu_T_min', '接合面 μ_T,min', 'number'],
    ['Rz_class', '粗糙度 Rz [µm]', 'select', [['Rz<10', '< 10'], ['10<=Rz<40', '10 – 40'], ['40<=Rz<160', '40 – 160']]],
    ['embed_load', '嵌入载荷类型', 'select', [['tension', '拉/压'], ['shear', '剪切']]],
    ['f_Z_override', '嵌入量覆盖 f_Z [µm]', 'number'],
  ]},
  { title: '温度', fields: [
    ['alpha_S', 'α_S [1/K]', 'number'], ['alpha_P', 'α_P [1/K]', 'number'],
    ['dT_S', 'ΔT_S [K]', 'number'], ['dT_P', 'ΔT_P [K]', 'number'],
  ]},
]

function loadExample(name) {
  const ex = JSON.parse(JSON.stringify(examples.value[name]))
  for (const k of Object.keys(input)) delete input[k]
  Object.assign(input, ex)
  result.value = null
  run()
}

function addPlate() { input.plates.push({ thickness: 10, material: 'S235', E: null, pG: null }) }
function removePlate(i) { if (input.plates.length > 1) input.plates.splice(i, 1) }

async function run() {
  error.value = ''
  loading.value = true
  try {
    const payload = JSON.parse(JSON.stringify(input))
    for (const [k, v] of Object.entries(payload)) if (v === '') payload[k] = null
    result.value = await calculate(payload)
    openSteps.value = new Set(result.value.steps.map((s) => s.id))
  } catch (e) {
    error.value = e.message
    result.value = null
  } finally {
    loading.value = false
  }
}

function toggle(id) {
  const s = new Set(openSteps.value)
  s.has(id) ? s.delete(id) : s.add(id)
  openSteps.value = s
}

function fmt(v) {
  if (typeof v !== 'number') return v
  if (v === 0) return '0'
  const a = Math.abs(v)
  if (a < 1e-3 || a >= 1e7) return v.toExponential(4)
  return Number(v.toPrecision(5)).toString()
}

const stepOk = (s) => s.checks.every((c) => c.ok)
const summaryRows = computed(() => {
  if (!result.value) return []
  const s = result.value.summary
  return [
    ['F_Mzul 允许装配预紧力', s.F_Mzul, 'N'], ['M_A 拧紧力矩', s.M_A_Nm, 'N·m'],
    ['F_Mmax 最大装配预紧力', s.F_Mmax, 'N'], ['Φ 载荷系数', s.Phi, ''],
    ['S_F 屈服', s.S_F, ''], ['S_D 疲劳', s.S_D, ''], ['S_P 表面压力', s.S_P, ''],
    ['S_G 防滑', s.S_G, ''], ['m_ges,min', s.m_ges_min, 'mm'],
  ].filter((r) => r[1] !== null && r[1] !== undefined)
})

onMounted(async () => {
  try {
    tables.value = await getTables()
    examples.value = await getExamples()
    loadExample(Object.keys(examples.value)[0])
  } catch (e) {
    error.value = '无法连接后端：' + e.message
  }
})
</script>

<template>
  <header>
    <h1>VDI 2230 螺栓连接计算</h1>
    <div class="ex" v-if="Object.keys(examples).length">
      算例：
      <button v-for="(_, name) in examples" :key="name" @click="loadExample(name)">{{ name }}</button>
    </div>
  </header>

  <main v-if="tables && input.plates">
    <section class="form">
      <fieldset v-for="g in groups" :key="g.title">
        <legend>{{ g.title }}</legend>
        <label v-for="f in g.fields" :key="f[0]">
          <span>{{ f[1] }}</span>
          <select v-if="f[2] === 'select'" v-model="input[f[0]]">
            <option v-for="o in f[3]" :key="o[0]" :value="o[0]">{{ o[1] }}</option>
          </select>
          <select v-else-if="f[2] === 'thread'" v-model="input[f[0]]">
            <option v-for="(_, t) in tables.threads" :key="t" :value="t">{{ t }}</option>
            <option v-if="input[f[0]] && !tables.threads[input[f[0]]]" :value="input[f[0]]">{{ input[f[0]] }} (自定义)</option>
          </select>
          <input v-else-if="f[2] === 'checkbox'" type="checkbox" v-model="input[f[0]]" />
          <input v-else type="number" step="any" v-model.number="input[f[0]]" />
        </label>
        <template v-if="g.title === '连接型式与螺栓'">
          <div class="plates">
            <div v-for="(sec, i) in input.sections" :key="'s' + i" class="plate">
              <b>光杆/细腰段 {{ i + 1 }}</b>
              <label><span>长度 l_i [mm]</span><input type="number" step="any" v-model.number="sec.length" /></label>
              <label><span>直径 d_i [mm]</span><input type="number" step="any" v-model.number="sec.diameter" /></label>
              <button class="small" @click="input.sections.splice(i, 1)">删除</button>
            </div>
            <button class="small" @click="input.sections.push({ length: 10, diameter: 8 })">+ 添加分段 (填写后替代上面的光杆长)</button>
          </div>
        </template>
        <template v-if="g.title === '被连接件'">
          <div class="plates">
            <div v-for="(p, i) in input.plates" :key="i" class="plate">
              <b>板 {{ i + 1 }}</b>
              <label><span>厚度 [mm]</span><input type="number" step="any" v-model.number="p.thickness" /></label>
              <label><span>材料</span>
                <select v-model="p.material">
                  <option v-for="(_, m) in tables.plate_materials" :key="m" :value="m">{{ m }}</option>
                </select>
              </label>
              <label><span>E 覆盖</span><input type="number" step="any" v-model.number="p.E" /></label>
              <label><span>p_G 覆盖</span><input type="number" step="any" v-model.number="p.pG" /></label>
              <button class="small" @click="removePlate(i)">删除</button>
            </div>
            <button class="small" @click="addPlate">+ 添加板</button>
          </div>
        </template>
      </fieldset>
      <button class="run" :disabled="loading" @click="run">{{ loading ? '计算中…' : '计算' }}</button>
    </section>

    <section class="result">
      <p v-if="error" class="err">{{ error }}</p>
      <template v-if="result">
        <div :class="['verdict', result.ok ? 'ok' : 'bad']">
          {{ result.ok ? '全部校核通过' : '存在未通过的校核项' }}
        </div>
        <table class="summary">
          <tr v-for="r in summaryRows" :key="r[0]"><td>{{ r[0] }}</td><td>{{ fmt(r[1]) }} {{ r[2] }}</td></tr>
        </table>
        <div v-for="s in result.steps" :key="s.id" class="step">
          <h3 @click="toggle(s.id)">
            <span :class="['dot', s.checks.length ? (stepOk(s) ? 'ok' : 'bad') : '']"></span>
            {{ s.id }} {{ s.title }}
          </h3>
          <div v-if="openSteps.has(s.id)">
            <table>
              <thead><tr><th>符号</th><th>名称</th><th>公式</th><th>数值</th><th>单位</th></tr></thead>
              <tbody>
                <tr v-for="it in s.items" :key="it.symbol">
                  <td class="sym">{{ it.symbol }}</td><td>{{ it.name }}</td>
                  <td class="formula">{{ it.formula }}</td><td class="num">{{ fmt(it.value) }}</td><td>{{ it.unit }}</td>
                </tr>
              </tbody>
            </table>
            <ul class="checks" v-if="s.checks.length">
              <li v-for="c in s.checks" :key="c.name" :class="c.ok ? 'ok' : 'bad'">
                {{ c.ok ? '✔' : '✘' }} {{ c.name }}：{{ fmt(c.value) }} {{ c.relation === '>=' ? '≥' : '≤' }} {{ fmt(c.limit) }}
              </li>
            </ul>
            <ul class="notes" v-if="s.notes.length"><li v-for="n in s.notes" :key="n">{{ n }}</li></ul>
          </div>
        </div>
      </template>
    </section>
  </main>
  <p v-else-if="error" class="err pad">{{ error }}</p>
</template>
