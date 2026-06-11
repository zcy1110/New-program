<script setup>
import { computed, onMounted, reactive, ref } from 'vue'

const pages = [
  { key: 'home', label: '首页', icon: '⌂' },
  { key: 'auth', label: '医生注册登录', icon: '+' },
  { key: 'process', label: '报告处理', icon: '◎' },
  { key: 'history', label: '历史病例', icon: '▦' },
  { key: 'dictionary', label: '词典词库', icon: '◇' }
]

const fallbackPatients = [
  {
    id: 'P20260608001',
    name: '李明',
    age: 48,
    sex: '男',
    lastVisit: '2026-06-08',
    diagnosis: '肺部感染待排',
    risk: '中风险',
    records: [
      { date: '2026-06-08', title: '胸部CT报告', note: '右肺下叶感染性病变可能，建议结合炎症指标复查。' },
      { date: '2026-05-24', title: '门诊随访', note: '咳嗽较前减轻，继续观察体温和痰液变化。' },
      { date: '2026-04-16', title: '初次建档', note: '完成基础病史、过敏史、用药史采集。' }
    ]
  },
  {
    id: 'P20260530007',
    name: '王琴',
    age: 61,
    sex: '女',
    lastVisit: '2026-05-30',
    diagnosis: '冠心病术后随访',
    risk: '高风险',
    records: [
      { date: '2026-05-30', title: '心电图复查', note: 'ST-T改变，建议结合临床症状及用药调整。' },
      { date: '2026-04-28', title: '用药评估', note: '记录抗血小板药物和降压药服用情况。' }
    ]
  },
  {
    id: 'P20260519012',
    name: '陈宇',
    age: 36,
    sex: '男',
    lastVisit: '2026-05-19',
    diagnosis: '慢性胃炎',
    risk: '低风险',
    records: [
      { date: '2026-05-19', title: '胃镜报告', note: '胃窦黏膜充血水肿，建议规范治疗及饮食调整。' },
      { date: '2026-03-11', title: '幽门螺杆菌检测', note: '结果阳性，已记录根除治疗方案。' }
    ]
  }
]

const fallbackDictionary = [
  { plain: '喘不上气', academic: '呼吸困难', category: '症状', scene: '呼吸系统问诊' },
  { plain: '心口疼', academic: '胸痛', category: '症状', scene: '急诊分诊、心内科' },
  { plain: '烧得厉害', academic: '高热', category: '体征', scene: '感染评估' },
  { plain: '胃里反酸', academic: '反酸', category: '症状', scene: '消化系统问诊' },
  { plain: '腿肿', academic: '下肢水肿', category: '体征', scene: '心肾功能评估' },
  { plain: '脑袋发晕', academic: '头晕', category: '症状', scene: '神经系统问诊' },
  { plain: '咳黄痰', academic: '咳黄色脓痰', category: '症状', scene: '呼吸道感染' }
]

const activePage = ref('home')
const authMode = ref('login')
const selectedPatientId = ref('P20260608001')
const dictionaryKeyword = ref('')
const loading = ref(false)
const authMessage = ref('')
const processMessage = ref('')
const dictionaryMessage = ref('')
const listeningField = ref('')

const stats = reactive({
  todayReports: 128,
  reviewFields: 17,
  dictionaryTerms: fallbackDictionary.length,
  patients: fallbackPatients.length
})

const doctorForm = reactive({
  name: '周医生',
  phone: '13800002168',
  hospital: '华东医学中心',
  department: '呼吸与危重症医学科',
  password: ''
})

const reportForm = reactive({
  patientId: 'P20260608001',
  patientName: '李明',
  patientNarration: '我发烧3天了，一直39度，后来开始咳嗽，浑身没劲，对青霉素过敏。',
  chiefComplaint: '',
  presentIllness: '',
  diagnosis: ''
})

const dictionaryForm = reactive({
  plain: '',
  academic: '',
  category: '症状',
  scene: '通用'
})

const structuredFields = ref([
  { name: '病人口述', value: reportForm.patientNarration, confidence: '原始输入', status: '可编辑' },
  { name: '主诉', value: '待提取', confidence: '后端生成', status: '待处理' },
  { name: '发病史', value: '待提取', confidence: '后端生成', status: '待处理' },
  { name: '诊断', value: '由医生填写', confidence: '医生录入', status: '待填写' }
])

const patients = ref([...fallbackPatients])
const dictionary = ref([...fallbackDictionary])

const selectedPatient = computed(() =>
  patients.value.find((patient) => patient.id === selectedPatientId.value)
)

const filteredDictionary = computed(() => {
  const keyword = dictionaryKeyword.value.trim()
  if (!keyword) return dictionary.value
  return dictionary.value.filter((item) =>
    [item.plain, item.academic, item.category, item.scene].some((value) => value.includes(keyword))
  )
})

function openPage(key) {
  activePage.value = key
}

function refreshClinicalPreview() {
  structuredFields.value = [
    { name: '病人口述', value: reportForm.patientNarration || '未填写', confidence: '原始输入', status: '可编辑' },
    { name: '主诉', value: reportForm.chiefComplaint || '待提取', confidence: '后端生成', status: reportForm.chiefComplaint ? '已生成' : '待处理' },
    { name: '发病史', value: reportForm.presentIllness || '待提取', confidence: '后端生成', status: reportForm.presentIllness ? '已生成' : '待处理' },
    { name: '诊断', value: reportForm.diagnosis || '由医生填写', confidence: '医生录入', status: reportForm.diagnosis ? '已填写' : '待填写' }
  ]
}

function clearClinicalText() {
  reportForm.patientNarration = ''
  reportForm.chiefComplaint = ''
  reportForm.presentIllness = ''
  reportForm.diagnosis = ''
  processMessage.value = '已清空当前病历文字。'
  refreshClinicalPreview()
}

async function loadBackendData() {
  try {
    const response = await fetch('/api/bootstrap')
    if (!response.ok) return
    const data = await response.json()
    if (data.doctor) Object.assign(doctorForm, data.doctor)
    if (data.stats) Object.assign(stats, data.stats)
    if (Array.isArray(data.patients)) {
      patients.value = data.patients
      selectedPatientId.value = data.patients[0]?.id || selectedPatientId.value
    }
    if (Array.isArray(data.dictionary)) dictionary.value = data.dictionary
  } catch {
    // Frontend stays usable when the Flask API is not running.
  }
}

async function submitDoctor() {
  authMessage.value = ''
  const endpoint = authMode.value === 'login' ? '/api/doctors/login' : '/api/doctors/register'
  try {
    const response = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(doctorForm)
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '操作失败')
    if (data.doctor) Object.assign(doctorForm, data.doctor)
    authMessage.value = data.message || '操作成功'
  } catch (error) {
    authMessage.value = error.message || '后端暂不可用，已保留前端表单'
  }
}

async function extractClinicalNote() {
  loading.value = true
  processMessage.value = ''
  try {
    const response = await fetch('/api/reports/clinical-note', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(reportForm)
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '提取失败')
    reportForm.chiefComplaint = data.chiefComplaint || reportForm.chiefComplaint
    reportForm.presentIllness = data.presentIllness || reportForm.presentIllness
    reportForm.diagnosis = data.diagnosis || reportForm.diagnosis
    refreshClinicalPreview()
    processMessage.value = '已根据病人口述生成主诉和发病史，医生可继续编辑。'
  } catch (error) {
    processMessage.value = error.message || '后端暂不可用'
  } finally {
    loading.value = false
  }
}

async function saveClinicalRecord() {
  loading.value = true
  processMessage.value = ''
  try {
    const response = await fetch('/api/reports/structure', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(reportForm)
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '保存失败')
    refreshClinicalPreview()
    processMessage.value = `病历记录已保存，编号：${data.id}`
  } catch (error) {
    processMessage.value = error.message || '后端暂不可用'
  } finally {
    loading.value = false
  }
}

function startVoiceInput(field) {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SpeechRecognition) {
    listeningField.value = field
    processMessage.value = '当前浏览器不支持语音识别，已保留语音输入按钮位置。'
    return
  }

  const recognition = new SpeechRecognition()
  recognition.lang = 'zh-CN'
  recognition.interimResults = false
  recognition.continuous = false
  listeningField.value = field
  recognition.onresult = (event) => {
    const transcript = event.results?.[0]?.[0]?.transcript || ''
    reportForm[field] = `${reportForm[field] ? `${reportForm[field]}\n` : ''}${transcript}`
    refreshClinicalPreview()
  }
  recognition.onerror = () => {
    processMessage.value = '语音识别未完成，请重新点击语音输入。'
  }
  recognition.onend = () => {
    listeningField.value = ''
  }
  recognition.start()
}

async function addDictionaryItem() {
  dictionaryMessage.value = ''
  const payload = dictionaryForm.plain.trim()
    ? { ...dictionaryForm }
    : { plain: '嗓子冒烟', academic: '咽痛伴口干', category: '症状', scene: '门诊问诊' }

  try {
    const response = await fetch('/api/dictionary', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || '新增失败')
    dictionary.value = [data, ...dictionary.value]
    dictionaryMessage.value = '词条已新增'
    Object.assign(dictionaryForm, { plain: '', academic: '', category: '症状', scene: '通用' })
  } catch (error) {
    dictionaryMessage.value = error.message || '后端暂不可用'
  }
}

onMounted(() => {
  loadBackendData()
  refreshClinicalPreview()
})
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <button class="brand" type="button" @click="openPage('home')">
        <span class="brand-mark">医</span>
        <span>
          <strong>MedStruct</strong>
          <em>医学报告结构化</em>
        </span>
      </button>

      <nav class="nav-list" aria-label="主导航">
        <button
          v-for="page in pages"
          :key="page.key"
          class="nav-item"
          :class="{ active: activePage === page.key }"
          type="button"
          @click="openPage(page.key)"
        >
          <span class="nav-icon">{{ page.icon }}</span>
          <span>{{ page.label }}</span>
        </button>
      </nav>

      <div class="operator">
        <span class="status-dot"></span>
        <div>
          <strong>{{ doctorForm.name }}</strong>
          <span>{{ doctorForm.department }}</span>
        </div>
      </div>
    </aside>

    <main class="workspace">
      <header class="topbar">
        <div>
          <p class="eyebrow">临床文本智能结构化平台</p>
          <h1>{{ pages.find((page) => page.key === activePage)?.label || '首页' }}</h1>
        </div>
        <div class="topbar-actions">
          <button class="icon-button" type="button" title="打印">⎙</button>
          <button class="primary-button" type="button" @click="openPage('process')">处理新报告</button>
        </div>
      </header>

      <section v-if="activePage === 'home'" class="home-page">
        <article class="hero-panel">
          <div class="hero-copy">
            <p class="eyebrow">非结构化医学报告结构化系统</p>
            <h2>把医生文本、检查描述和病人表达转成可复核、可检索、可沉淀的结构化数据。</h2>
            <div class="button-row">
              <button class="primary-button" type="button" @click="openPage('process')">开始处理</button>
              <button class="ghost-button" type="button" @click="openPage('history')">查看病例</button>
            </div>
          </div>
          <div class="hero-stats">
            <div><span>今日处理</span><strong>{{ stats.todayReports }}</strong></div>
            <div><span>待复核字段</span><strong>{{ stats.reviewFields }}</strong></div>
            <div><span>词库条目</span><strong>{{ stats.dictionaryTerms }}</strong></div>
          </div>
        </article>

        <div class="metric-card">
          <span>报告类型覆盖</span>
          <strong>8类</strong>
          <p>影像、检验、病理、出院小结、门诊病历等。</p>
        </div>
        <div class="metric-card">
          <span>结构化字段</span>
          <strong>42项</strong>
          <p>主诉、现病史、检查指标、诊断倾向、处置建议。</p>
        </div>
        <div class="metric-card">
          <span>病例沉淀</span>
          <strong>{{ stats.patients }}例</strong>
          <p>按患者、疾病、检查、时间线快速回溯。</p>
        </div>

        <article class="wide-panel">
          <div class="section-heading">
            <h3>核心流程</h3>
          </div>
          <div class="workflow">
            <div><b>1</b><span>录入病人口述</span></div>
            <div><b>2</b><span>生成主诉和发病史</span></div>
            <div><b>3</b><span>医生编辑诊断</span></div>
            <div><b>4</b><span>归档至患者病例库</span></div>
          </div>
        </article>
      </section>

      <section v-else-if="activePage === 'auth'" class="auth-page">
        <article class="auth-panel">
          <div class="segmented">
            <button :class="{ active: authMode === 'login' }" type="button" @click="authMode = 'login'">登录</button>
            <button :class="{ active: authMode === 'register' }" type="button" @click="authMode = 'register'">注册</button>
          </div>
          <h2>{{ authMode === 'login' ? '医生账号登录' : '新医生注册' }}</h2>
          <label>
            医生姓名
            <input v-model="doctorForm.name" type="text" />
          </label>
          <label>
            手机号
            <input v-model="doctorForm.phone" type="tel" />
          </label>
          <label v-if="authMode === 'register'">
            所属医院
            <input v-model="doctorForm.hospital" type="text" />
          </label>
          <label v-if="authMode === 'register'">
            科室
            <select v-model="doctorForm.department">
              <option>呼吸与危重症医学科</option>
              <option>心血管内科</option>
              <option>消化内科</option>
              <option>放射科</option>
              <option>病理科</option>
            </select>
          </label>
          <label>
            密码
            <input v-model="doctorForm.password" type="password" placeholder="请输入密码" />
          </label>
          <button class="primary-button full" type="button" @click="submitDoctor">
            {{ authMode === 'login' ? '登录系统' : '提交注册' }}
          </button>
          <p v-if="authMessage" class="status-text">{{ authMessage }}</p>
        </article>

        <article class="side-panel">
          <h3>医生端权限</h3>
          <ul>
            <li>访问本科室报告处理队列</li>
            <li>复核结构化字段与系统置信度</li>
            <li>查看授权患者历史病例时间线</li>
            <li>维护病人表达与医学术语词库</li>
          </ul>
        </article>
      </section>

      <section v-else-if="activePage === 'process'" class="process-page">
        <article class="input-panel">
          <div class="section-heading">
            <div>
              <h2>门诊病历录入</h2>
              <p>先输入病人口述，后端会提取主诉和发病史；四个输入栏均可语音输入，也可由医生直接编辑。</p>
            </div>
            <span class="badge">可编辑病历</span>
          </div>

          <div class="form-grid patient-meta">
            <label>
              患者ID
              <input v-model="reportForm.patientId" type="text" />
            </label>
            <label>
              患者姓名
              <input v-model="reportForm.patientName" type="text" />
            </label>
          </div>

          <div class="clinical-grid">
            <label class="clinical-field">
              <span class="field-label-row">
                <span>病人口述现在症状</span>
                <button class="ghost-button compact" type="button" @click.prevent="startVoiceInput('patientNarration')">
                  {{ listeningField === 'patientNarration' ? '正在听' : '语音输入' }}
                </button>
              </span>
              <textarea v-model="reportForm.patientNarration" class="clinical-textarea" @input="refreshClinicalPreview"></textarea>
            </label>

            <label class="clinical-field">
              <span class="field-label-row">
                <span>主诉</span>
                <button class="ghost-button compact" type="button" @click.prevent="startVoiceInput('chiefComplaint')">
                  {{ listeningField === 'chiefComplaint' ? '正在听' : '语音输入' }}
                </button>
              </span>
              <textarea v-model="reportForm.chiefComplaint" class="clinical-textarea" placeholder="示例：发热3天" @input="refreshClinicalPreview"></textarea>
            </label>

            <label class="clinical-field">
              <span class="field-label-row">
                <span>发病史</span>
                <button class="ghost-button compact" type="button" @click.prevent="startVoiceInput('presentIllness')">
                  {{ listeningField === 'presentIllness' ? '正在听' : '语音输入' }}
                </button>
              </span>
              <textarea
                v-model="reportForm.presentIllness"
                class="clinical-textarea"
                placeholder="识别病症、程度、时间，并标注药物过敏情况"
                @input="refreshClinicalPreview"
              ></textarea>
            </label>

            <label class="clinical-field">
              <span class="field-label-row">
                <span>诊断</span>
                <button class="ghost-button compact" type="button" @click.prevent="startVoiceInput('diagnosis')">
                  {{ listeningField === 'diagnosis' ? '正在听' : '语音输入' }}
                </button>
              </span>
              <textarea v-model="reportForm.diagnosis" class="clinical-textarea" placeholder="由医生填写诊断" @input="refreshClinicalPreview"></textarea>
            </label>
          </div>

          <div class="button-row">
            <button class="primary-button" type="button" :disabled="loading" @click="extractClinicalNote">
              {{ loading ? '提取中' : '提取主诉/发病史' }}
            </button>
            <button class="ghost-button" type="button" :disabled="loading" @click="saveClinicalRecord">保存病历</button>
            <button class="ghost-button" type="button" @click="clearClinicalText">一键清空</button>
          </div>
          <p v-if="processMessage" class="status-text">{{ processMessage }}</p>
        </article>

        <aside class="result-panel">
          <div class="section-heading">
            <h2>病历结构预览</h2>
            <span class="confidence">字段 {{ structuredFields.length }} 项</span>
          </div>
          <div class="field-list">
            <article v-for="field in structuredFields" :key="field.name" class="field-item">
              <div>
                <span>{{ field.name }}</span>
                <strong>{{ field.value }}</strong>
              </div>
              <div class="field-meta">
                <em :class="{ warning: field.status === '待处理' || field.status === '待填写' }">{{ field.status }}</em>
                <small>{{ field.confidence }}</small>
              </div>
            </article>
          </div>
        </aside>
      </section>

      <section v-else-if="activePage === 'history'" class="history-page">
        <article class="patient-list">
          <div class="section-heading">
            <h2>患者列表</h2>
            <input class="search-input" type="search" placeholder="搜索姓名 / ID" />
          </div>
          <button
            v-for="patient in patients"
            :key="patient.id"
            class="patient-row"
            :class="{ active: selectedPatientId === patient.id }"
            type="button"
            @click="selectedPatientId = patient.id"
          >
            <strong>{{ patient.name }}</strong>
            <span>{{ patient.id }} · {{ patient.lastVisit }}</span>
          </button>
        </article>

        <article v-if="selectedPatient" class="case-detail">
          <div class="patient-profile">
            <div>
              <p class="eyebrow">患者档案</p>
              <h2>{{ selectedPatient.name }}</h2>
              <span>{{ selectedPatient.sex }} · {{ selectedPatient.age }}岁 · {{ selectedPatient.id }}</span>
            </div>
            <strong class="risk">{{ selectedPatient.risk }}</strong>
          </div>
          <div class="diagnosis-line">
            <span>当前诊断</span>
            <strong>{{ selectedPatient.diagnosis }}</strong>
          </div>
          <div class="timeline">
            <article v-for="record in selectedPatient.records" :key="record.date + record.title">
              <time>{{ record.date }}</time>
              <div>
                <strong>{{ record.title }}</strong>
                <p>{{ record.note }}</p>
              </div>
            </article>
          </div>
        </article>
      </section>

      <section v-else-if="activePage === 'dictionary'" class="dictionary-page">
        <article class="dictionary-toolbar">
          <div>
            <p class="eyebrow">病人表达标准化</p>
            <h2>非学术化表达与医学词汇对应词库</h2>
          </div>
          <div class="toolbar-actions">
            <input v-model="dictionaryKeyword" type="search" placeholder="搜索表达、术语或场景" />
            <button class="primary-button" type="button" @click="addDictionaryItem">新增词条</button>
          </div>
        </article>

        <article class="dictionary-editor">
          <input v-model="dictionaryForm.plain" type="text" placeholder="病人表达，如：嗓子冒烟" />
          <input v-model="dictionaryForm.academic" type="text" placeholder="学术词汇，如：咽痛伴口干" />
          <select v-model="dictionaryForm.category">
            <option>症状</option>
            <option>体征</option>
            <option>检查</option>
            <option>诊断</option>
          </select>
          <input v-model="dictionaryForm.scene" type="text" placeholder="使用场景" />
        </article>
        <p v-if="dictionaryMessage" class="status-text">{{ dictionaryMessage }}</p>

        <article class="dictionary-table">
          <div class="table-head">
            <span>病人表达</span>
            <span>学术词汇</span>
            <span>类别</span>
            <span>使用场景</span>
            <span>操作</span>
          </div>
          <div v-for="item in filteredDictionary" :key="item.plain" class="table-row">
            <strong>{{ item.plain }}</strong>
            <span>{{ item.academic }}</span>
            <span>{{ item.category }}</span>
            <span>{{ item.scene }}</span>
            <button class="ghost-button compact" type="button">编辑</button>
          </div>
        </article>
      </section>
    </main>
  </div>
</template>
