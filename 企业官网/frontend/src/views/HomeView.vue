<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import UiIcon from '@/components/UiIcon.vue'
import {
  getHomeConfig,
  getParts,
  getSensorMatrix,
  getSession,
  importLegacyHomeConfig,
  saveHomeConfig,
} from '@/api/sitecontent'
import {
  GROWTH_STAGES,
  computeGrowth,
  defaultGrowthStartDateKey,
  describeGrowthDay,
  growthDateForDay,
  isValidDateKey,
  todayDateKey,
} from '@/utils/growthStage'

const HOME_CONFIG_KEY = 'seedling-home-config'
const HOME_MIGRATION_KEY = 'seedling-home-config-server-v1'
const defaultConfig = { crop: '番茄苗', bedCount: 128, growthStartDate: defaultGrowthStartDateKey() }

function normalizeConfig(raw) {
  const crop = typeof raw?.crop === 'string' && raw.crop.trim() ? raw.crop.trim() : defaultConfig.crop
  const count = Number(raw?.bedCount)
  const growthStartDate = isValidDateKey(raw?.growthStartDate)
    ? raw.growthStartDate
    : defaultConfig.growthStartDate
  return {
    crop,
    bedCount: Number.isFinite(count) && count >= 1 && count <= 9999 ? Math.round(count) : defaultConfig.bedCount,
    growthStartDate,
  }
}

function readLegacyConfig() {
  try {
    const rawText = localStorage.getItem(HOME_CONFIG_KEY)
    if (rawText === null) return null
    const raw = JSON.parse(rawText)
    return raw && typeof raw === 'object' ? normalizeConfig(raw) : null
  } catch {
    return null
  }
}

function hasMigrationMarker() {
  try {
    return localStorage.getItem(HOME_MIGRATION_KEY) === '1'
  } catch {
    return true
  }
}

function setMigrationMarker() {
  try {
    localStorage.setItem(HOME_MIGRATION_KEY, '1')
  } catch {
    /* 本地存储不可用时忽略 */
  }
}

const config = reactive({ ...defaultConfig })
const configDraft = reactive({ ...defaultConfig })
const configEditing = ref(false)
const configError = ref('')
const configLoaded = ref(false)
const loadError = ref('')
const canEdit = ref(false)
const savingConfig = ref(false)

const growthEditing = ref(false)
const growthError = ref('')
const growthDraftDay = ref(1)
const savingGrowth = ref(false)
const todayKey = ref(todayDateKey())
const growthInfo = computed(() => computeGrowth(config.growthStartDate, todayKey.value))
const growthDraftInfo = computed(() => describeGrowthDay(growthDraftDay.value))
let dayTickId = null

const stats = [
  { label: '在监苗床', value: defaultConfig.bedCount, unit: '床', icon: 'layers', trend: '+6 本周', tone: 'up', decimals: 0 },
  { label: '在线传感器', value: 0, unit: '路', icon: 'cpu', trend: '100% 在线', tone: 'up', decimals: 0 },
  { label: '平均健康指数', value: 92.4, unit: '%', icon: 'shield', trend: '+2.1% 环比', tone: 'up', decimals: 1 },
  { label: '平均日增高', value: 1.8, unit: 'cm', icon: 'chart', trend: '稳中有升', tone: 'up', decimals: 1 },
]

const display = ref(stats.map(() => '0'))
let rafId = null
let bedRafId = null

function countUp(target, decimals, duration, setValue, isBed = false) {
  const start = performance.now()
  const step = (now) => {
    const p = Math.min((now - start) / duration, 1)
    const eased = 1 - Math.pow(1 - p, 3)
    setValue((target * eased).toFixed(decimals))
    if (p < 1) {
      const id = requestAnimationFrame(step)
      if (isBed) bedRafId = id
      else rafId = id
    }
  }
  const id = requestAnimationFrame(step)
  if (isBed) bedRafId = id
  else rafId = id
}

function applyConfig(next) {
  const normalized = normalizeConfig(next)
  config.crop = normalized.crop
  config.bedCount = normalized.bedCount
  config.growthStartDate = normalized.growthStartDate
  stats[0].value = normalized.bedCount
}

function refreshTodayKey() {
  todayKey.value = todayDateKey()
}

function startCountUp() {
  stats.forEach((s, i) => {
    countUp(s.value, s.decimals, 520 + i * 50, (v) => {
      display.value[i] = v
    }, i === 0)
  })
}

onMounted(async () => {
  refreshTodayKey()
  dayTickId = setInterval(refreshTodayKey, 30 * 1000)
  const [sessionResult, configResult, partsResult, matrixResult] = await Promise.allSettled([
    getSession(),
    getHomeConfig(),
    getParts(),
    getSensorMatrix(),
  ])
  let next = { ...defaultConfig }
  let sensorCount = 0
  if (configResult.status === 'fulfilled') {
    next = normalizeConfig(configResult.value)
  } else {
    loadError.value = configResult.reason?.message || '首页配置加载失败，已使用默认数据'
  }
  if (partsResult.status === 'fulfilled') {
    const parts = Array.isArray(partsResult.value?.items) ? partsResult.value.items : []
    sensorCount = parts.filter((part) => part?.cat === 'sensor').length
  } else if (!loadError.value) {
    loadError.value = partsResult.reason?.message || '传感器数量加载失败，请稍后重试'
  }
  canEdit.value = sessionResult.status === 'fulfilled' && Boolean(sessionResult.value?.can_edit?.home)

  if (canEdit.value && !hasMigrationMarker()) {
    const legacy = readLegacyConfig()
    if (legacy) {
      try {
        const result = await importLegacyHomeConfig({ crop: legacy.crop, bedCount: legacy.bedCount })
        next = normalizeConfig(result)
        setMigrationMarker()
      } catch {
        /* 旧浏览器数据导入失败时以后台数据为准，下次加载重试 */
      }
    } else {
      setMigrationMarker()
    }
  }

  if (matrixResult.status === 'fulfilled') {
    modalities.value = Array.isArray(matrixResult.value?.items) ? matrixResult.value.items : []
  } else {
    matrixError.value = matrixResult.reason?.message || '多模态感知矩阵加载失败，请稍后重试'
  }
  matrixLoaded.value = true

  stats[1].value = sensorCount
  applyConfig(next)
  configLoaded.value = true
  startCountUp()
})

onUnmounted(() => {
  if (rafId) cancelAnimationFrame(rafId)
  if (bedRafId) cancelAnimationFrame(bedRafId)
  if (dayTickId) clearInterval(dayTickId)
})

function openConfigEditor() {
  if (!canEdit.value) return
  growthEditing.value = false
  growthError.value = ''
  configDraft.crop = config.crop
  configDraft.bedCount = config.bedCount
  configError.value = ''
  configEditing.value = true
}

function cancelConfigEditor() {
  configEditing.value = false
  configError.value = ''
}

async function saveConfig() {
  if (savingConfig.value) return
  const crop = String(configDraft.crop || '').trim()
  const rawCount = Number(configDraft.bedCount)
  if (!crop) {
    configError.value = '请填写当前培育的苗种名称'
    return
  }
  if (crop.length > 20) {
    configError.value = '当前苗种不能超过 20 个字'
    return
  }
  if (!Number.isFinite(rawCount) || rawCount < 1 || rawCount > 9999) {
    configError.value = '在监苗床数量请输入 1–9999 之间的整数'
    return
  }
  const nextCount = Math.round(rawCount)
  savingConfig.value = true
  try {
    const saved = await saveHomeConfig({
      crop,
      bedCount: nextCount,
      growthStartDate: config.growthStartDate,
    })
    const next = normalizeConfig(saved)
    applyConfig(next)
    configDraft.crop = next.crop
    configDraft.bedCount = next.bedCount
    if (bedRafId) cancelAnimationFrame(bedRafId)
    display.value[0] = '0'
    countUp(next.bedCount, 0, 360, (v) => {
      display.value[0] = v
    }, true)
    configEditing.value = false
    configError.value = ''
  } catch (err) {
    configError.value = err?.message || '保存失败，请稍后重试'
  } finally {
    savingConfig.value = false
  }
}

function openGrowthEditor() {
  if (!canEdit.value) return
  refreshTodayKey()
  growthDraftDay.value = growthInfo.value.day
  growthError.value = ''
  configEditing.value = false
  growthEditing.value = true
}

function cancelGrowthEditor() {
  growthEditing.value = false
  growthError.value = ''
}

function chooseGrowthStage(event) {
  const stage = GROWTH_STAGES[Number(event.target.value)]
  if (stage) growthDraftDay.value = stage.startDay
}

async function saveGrowthStage() {
  if (savingGrowth.value) return
  const day = Number(growthDraftDay.value)
  if (!Number.isInteger(day) || day < 1 || day > 9999) {
    growthError.value = '当前生长天数请输入 1–9999 之间的整数'
    return
  }
  refreshTodayKey()
  const growthStartDate = growthDateForDay(day, todayKey.value)
  savingGrowth.value = true
  try {
    const saved = await saveHomeConfig({
      crop: config.crop,
      bedCount: config.bedCount,
      growthStartDate,
    })
    applyConfig(saved)
    growthEditing.value = false
    growthError.value = ''
  } catch (err) {
    growthError.value = err?.message || '生长阶段保存失败，请稍后重试'
  } finally {
    savingGrowth.value = false
  }
}

const modalities = ref([])
const matrixLoaded = ref(false)
const matrixError = ref('')

</script>

<template>
  <div class="home">
    <!-- Hero -->
    <section class="hero">
      <div class="container hero-grid">
        <div class="hero-copy">
          <p class="eyebrow rise">AI Multimodal Seedling Platform</p>
          <h1 class="rise" style="--delay: 40ms">
            让每一株幼苗<br />
            <span class="gradient-text">被看见 · 被理解 · 被预测</span>
          </h1>
          <p class="hero-lead rise" style="--delay: 80ms">
            融合可见光图像、多光谱与温湿度、光照、土壤等多源传感数据，实时感知育苗全周期生长状态，让每一次育苗决策都有据可依。
          </p>
          <div class="hero-actions rise" style="--delay: 120ms">
            <RouterLink to="/products" class="btn btn-primary">
              探索产品 <UiIcon name="arrow-right" :size="16" />
            </RouterLink>
            <RouterLink to="/control" class="btn btn-ghost">进入控制台</RouterLink>
          </div>
          <ul class="hero-meta rise" style="--delay: 160ms">
            <li><span class="dot"></span>7×24 在线监测</li>
            <li><UiIcon name="shield" :size="15" />多模态融合分析</li>
            <li><UiIcon name="spark" :size="15" />生长趋势预测</li>
          </ul>
        </div>

        <div class="hero-visual rise" style="--delay: 100ms">
          <div class="scan-card glass">
            <div class="scan-stage">
              <div class="scan-ring ring-1"></div>
              <div class="scan-ring ring-2"></div>
              <div class="scan-ring ring-3"></div>
              <div class="scan-core"><UiIcon name="camera" :size="30" /></div>
              <div class="scan-line"></div>
              <span class="scan-tag tag-1">RGB 图像</span>
              <span class="scan-tag tag-2">多光谱</span>
              <span class="scan-tag tag-3">温湿度</span>
              <span class="scan-tag tag-4">生长预测</span>
            </div>
            <div class="scan-foot">
              <div>
                <small>当前批次</small>
                <strong v-if="configLoaded">{{ config.crop }} · B-07</strong>
                <strong v-else>加载中…</strong>
              </div>
              <div class="scan-actions">
                <span class="chip chip-accent"><span class="dot"></span> 监测中</span>
                <button v-if="canEdit" type="button" class="config-btn" @click="openConfigEditor">
                  <UiIcon name="sliders" :size="14" /> 更改
                </button>
              </div>
            </div>
            <p v-if="loadError" class="config-error" role="alert">{{ loadError }}</p>
            <Transition name="edit">
              <div v-if="configEditing" class="config-editor">
                <div class="config-fields">
                  <label class="config-field">
                    <span>当前苗种</span>
                    <input
                      v-model="configDraft.crop"
                      type="text"
                      maxlength="20"
                      placeholder="例如：番茄苗、黄瓜苗"
                      @keyup.enter="saveConfig"
                    />
                  </label>
                  <label class="config-field">
                    <span>在监苗床数量</span>
                    <input v-model.number="configDraft.bedCount" type="number" min="1" max="9999" step="1" />
                  </label>
                </div>
                <p v-if="configError" class="config-error">{{ configError }}</p>
                <div class="config-actions">
                  <button type="button" class="btn btn-ghost btn-sm" :disabled="savingConfig" @click="cancelConfigEditor">取消</button>
                  <button type="button" class="btn btn-primary btn-sm" :disabled="savingConfig" @click="saveConfig">
                    {{ savingConfig ? '保存中…' : '保存更改' }}
                  </button>
                </div>
              </div>
            </Transition>
          </div>
        </div>
      </div>
    </section>

    <!-- 指标 -->
    <section class="container stats">
      <article
        v-for="(s, i) in stats"
        :key="s.label"
        class="stat glass rise"
        :style="{ '--delay': `${i * 30 + 40}ms` }"
      >
        <span class="stat-icon"><UiIcon :name="s.icon" :size="22" /></span>
        <div class="stat-body">
          <p class="stat-label">{{ s.label }}</p>
          <p class="stat-value">{{ display[i] }}<small>{{ s.unit }}</small></p>
        </div>
        <span class="stat-trend"><UiIcon name="arrow-up-right" :size="13" />{{ s.trend }}</span>
      </article>
    </section>

    <!-- 实时生长态势 -->
    <section class="section">
      <div class="container">
        <div class="section-head rise">
          <p class="eyebrow">Growth Intelligence</p>
          <h2>实时生长态势</h2>
          <p>多源数据持续汇聚，生长曲线随批次自动更新，异常波动即时推送。</p>
        </div>

        <div class="dash-grid">
          <div class="chart-card glass rise">
            <div class="chart-head">
              <div>
                <h3>株高与健康指数趋势</h3>
                <p>近 14 天 · 批次 B-07</p>
              </div>
              <div class="legend">
                <span><i class="l-dot l-a"></i>平均株高</span>
                <span><i class="l-dot l-b"></i>健康指数</span>
              </div>
            </div>
            <svg class="chart-svg" viewBox="0 0 640 240" role="img" aria-label="生长趋势图">
              <defs>
                <linearGradient id="areaHeight" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stop-color="#2563eb" stop-opacity="0.32" />
                  <stop offset="100%" stop-color="#2563eb" stop-opacity="0" />
                </linearGradient>
              </defs>
              <g stroke="rgba(37, 99, 235, 0.12)" stroke-width="1">
                <line x1="40" y1="40" x2="610" y2="40" />
                <line x1="40" y1="80" x2="610" y2="80" />
                <line x1="40" y1="120" x2="610" y2="120" />
                <line x1="40" y1="160" x2="610" y2="160" />
                <line x1="40" y1="200" x2="610" y2="200" />
              </g>
              <g fill="rgba(100, 116, 139, 0.75)" font-size="11" text-anchor="middle">
                <text x="50" y="226">1 天</text>
                <text x="170" y="226">4 天</text>
                <text x="290" y="226">7 天</text>
                <text x="410" y="226">10 天</text>
                <text x="530" y="226">13 天</text>
              </g>
              <path
                class="area-fill"
                d="M50 168 L90 160 L130 152 L170 148 L210 138 L250 128 L290 120 L330 112 L370 98 L410 88 L450 80 L490 70 L530 58 L570 48 L570 200 L50 200 Z"
                fill="url(#areaHeight)"
              />
              <path
                class="line-anim line-height"
                pathLength="1"
                d="M50 168 L90 160 L130 152 L170 148 L210 138 L250 128 L290 120 L330 112 L370 98 L410 88 L450 80 L490 70 L530 58 L570 48"
                fill="none"
                stroke="#2563eb"
                stroke-width="2.4"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
              <path
                class="line-anim line-health"
                pathLength="1"
                d="M50 172 L90 168 L130 162 L170 158 L210 152 L250 146 L290 140 L330 134 L370 128 L410 120 L450 114 L490 108 L530 100 L570 94"
                fill="none"
                stroke="#3b82f6"
                stroke-width="2"
                stroke-dasharray="5 6"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
              <circle class="pulse-dot" cx="570" cy="48" r="5" fill="#2563eb" />
              <circle class="pulse-dot" cx="570" cy="94" r="4" fill="#3b82f6" />
            </svg>
          </div>

          <aside class="modality glass rise" style="--delay: 60ms">
            <h3>多模态感知矩阵</h3>
            <p v-if="matrixError" class="matrix-state matrix-error" role="alert">{{ matrixError }}</p>
            <p v-else-if="!matrixLoaded" class="matrix-state">加载中…</p>
            <p v-else-if="!modalities.length" class="matrix-state">暂未配置感知项</p>
            <ul v-else>
              <li v-for="m in modalities" :key="m.id">
                <span class="mod-icon"><UiIcon :name="m.icon" :size="18" /></span>
                <div class="mod-body">
                  <div class="mod-top">
                    <strong>{{ m.name }}</strong>
                    <span>{{ m.value }}</span>
                  </div>
                  <div class="mod-bar">
                    <span :style="{ width: `${m.level}%` }"></span>
                  </div>
                </div>
                <span class="chip" :class="m.tone">{{ m.state }}</span>
              </li>
            </ul>
          </aside>
        </div>
      </div>
    </section>

    <!-- 生长阶段 -->
    <section class="container">
      <div class="growth glass rise">
        <div class="growth-head">
          <div>
            <h3>当前生长阶段</h3>
            <p>{{ config.crop }} · 批次 B-07 · 第 {{ growthInfo.day }} 天</p>
          </div>
          <div class="growth-head-actions">
            <span class="chip chip-accent">{{ growthInfo.stageName }} · 进度 {{ growthInfo.progress }}%</span>
            <button v-if="canEdit" type="button" class="config-btn growth-edit-btn" @click="openGrowthEditor">
              <UiIcon name="sliders" :size="14" /> 调整
            </button>
          </div>
        </div>
        <Transition name="edit">
          <div v-if="growthEditing" class="config-editor growth-editor">
            <div class="config-fields growth-fields">
              <label class="config-field">
                <span>当前生长阶段</span>
                <select :value="growthDraftInfo.stageIndex" @change="chooseGrowthStage">
                  <option v-for="(stage, i) in GROWTH_STAGES" :key="stage.name" :value="i">{{ stage.name }}</option>
                </select>
              </label>
              <label class="config-field">
                <span>当前生长天数（第几天）</span>
                <input v-model.number="growthDraftDay" type="number" min="1" max="9999" step="1" />
              </label>
            </div>
            <p class="growth-preview">
              调整后：第 {{ growthDraftInfo.day }} 天 · {{ growthDraftInfo.stageName }} · 进度 {{ growthDraftInfo.progress }}%
              <span>保存后按播种日期自动计算，并每天推进 1 天。</span>
            </p>
            <p v-if="growthError" class="config-error">{{ growthError }}</p>
            <div class="config-actions">
              <button type="button" class="btn btn-ghost btn-sm" :disabled="savingGrowth" @click="cancelGrowthEditor">取消</button>
              <button type="button" class="btn btn-primary btn-sm" :disabled="savingGrowth" @click="saveGrowthStage">
                {{ savingGrowth ? '保存中…' : '保存调整' }}
              </button>
            </div>
          </div>
        </Transition>
        <div class="stages">
          <div
            v-for="s in growthInfo.stages"
            :key="s.name"
            class="stage"
            :class="{ done: s.done, current: s.current }"
          >
            <span class="stage-node">
              <UiIcon v-if="s.done" name="check" :size="13" />
              <i v-else></i>
            </span>
            <div class="stage-text">
              <strong>{{ s.name }}</strong>
              <small>{{ s.day }}</small>
            </div>
          </div>
        </div>
        <div class="progress-track"><span :style="{ width: `${growthInfo.progress}%` }"></span></div>
      </div>
    </section>

    <!-- CTA -->
    <section class="section">
      <div class="container home-bottom">
        <div class="cta glass rise">
          <p class="eyebrow">Ready to Grow</p>
          <h2>用 AI 读懂每一株幼苗</h2>
          <p>从感知、分析到决策，一站式打造可复制的智慧育苗体系。</p>
          <RouterLink to="/feedback" class="btn btn-primary">
            获取方案咨询 <UiIcon name="arrow-right" :size="16" />
          </RouterLink>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
/* ---------- Hero ---------- */
.hero {
  position: relative;
  padding: 4.5rem 0 3rem;
  overflow: hidden;
}

.hero::before {
  content: '';
  position: absolute;
  inset: 0;
  background: radial-gradient(700px 420px at 75% 45%, rgba(37, 99, 235, 0.12), transparent 65%);
  pointer-events: none;
}

.hero-grid {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1.12fr) minmax(0, 0.88fr);
  gap: 3rem;
  align-items: center;
}

.hero-copy h1 {
  margin: 0;
  font-size: clamp(2.1rem, 4.6vw, 3.4rem);
  line-height: 1.22;
  color: var(--heading);
  letter-spacing: 0.01em;
}

.hero-lead {
  margin: 1.3rem 0 1.9rem;
  max-width: 560px;
  color: var(--muted);
  font-size: 1.04rem;
  line-height: 1.85;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.8rem;
}

.hero-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 1.4rem;
  margin: 1.9rem 0 0;
  padding: 0;
  list-style: none;
  color: var(--muted);
  font-size: 0.85rem;
}

.hero-meta li {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
}

/* ---------- 扫描视觉 ---------- */
.hero-visual {
  perspective: 1200px;
}

.scan-card {
  padding: 1rem;
  transform: rotateY(-5deg) rotateX(2deg);
  transition: transform 0.36s cubic-bezier(0.22, 0.68, 0.26, 1);
  animation: floaty 4.2s ease-in-out infinite;
}

.scan-card:hover {
  transform: rotateY(0) rotateX(0) translateY(-4px);
}

.scan-stage {
  position: relative;
  height: 300px;
  border-radius: 14px;
  overflow: hidden;
  background:
    radial-gradient(circle at 50% 46%, rgba(37, 99, 235, 0.16), transparent 55%),
    linear-gradient(180deg, #eaf3ff, #eff6ff);
  border: 1px solid var(--line);
}

.scan-stage::before {
  content: '';
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(37, 99, 235, 0.07) 1px, transparent 1px),
    linear-gradient(90deg, rgba(37, 99, 235, 0.07) 1px, transparent 1px);
  background-size: 28px 28px;
}

.scan-ring {
  position: absolute;
  left: 50%;
  top: 50%;
  border-radius: 50%;
  border: 1px solid rgba(37, 99, 235, 0.35);
  transform: translate(-50%, -50%);
}

.ring-1 {
  width: 170px;
  height: 170px;
  border-style: dashed;
  animation: spinSlow 15.6s linear infinite;
}

.ring-2 {
  width: 230px;
  height: 230px;
  border-color: rgba(59, 130, 246, 0.22);
  animation: spinSlow 22.8s linear infinite reverse;
}

.ring-3 {
  width: 110px;
  height: 110px;
  border-color: rgba(37, 99, 235, 0.5);
  box-shadow: 0 0 40px rgba(37, 99, 235, 0.18) inset;
}

.scan-core {
  position: absolute;
  left: 50%;
  top: 50%;
  transform: translate(-50%, -50%);
  display: grid;
  place-items: center;
  width: 64px;
  height: 64px;
  border-radius: 18px;
  color: #ffffff;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  box-shadow: 0 0 34px rgba(37, 99, 235, 0.45);
  animation: pulse 2.16s ease-in-out infinite;
}

.scan-line {
  position: absolute;
  left: 6%;
  right: 6%;
  height: 2px;
  background: linear-gradient(90deg, transparent, var(--accent), transparent);
  box-shadow: 0 0 14px rgba(37, 99, 235, 0.8);
  animation: scanMove 2.52s ease-in-out infinite;
}

.scan-tag {
  position: absolute;
  padding: 0.24rem 0.65rem;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: rgba(255, 255, 255, 0.9);
  color: var(--text);
  font-size: 0.72rem;
  letter-spacing: 0.04em;
  animation: floaty 3.3s ease-in-out infinite;
}

.tag-1 {
  top: 16%;
  left: 9%;
}

.tag-2 {
  top: 26%;
  right: 8%;
  animation-delay: 0.3s;
}

.tag-3 {
  bottom: 22%;
  left: 12%;
  animation-delay: 0.55s;
}

.tag-4 {
  bottom: 14%;
  right: 10%;
  animation-delay: 0.8s;
  border-color: rgba(59, 130, 246, 0.45);
  color: var(--accent-2);
}

.scan-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.9rem 0.4rem 0.2rem;
}

.scan-foot small {
  display: block;
  color: var(--muted);
  font-size: 0.7rem;
  letter-spacing: 0.08em;
}

.scan-foot strong {
  color: var(--heading);
  font-size: 0.95rem;
}

.scan-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.config-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.35rem 0.7rem;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: #ffffff;
  color: var(--accent);
  font-size: 0.76rem;
  font-weight: 600;
  transition: background-color 0.15s ease, color 0.15s ease, transform 0.15s ease;
}

.config-btn:hover {
  background: rgba(37, 99, 235, 0.08);
  transform: translateY(-1px);
}

.config-editor {
  margin-top: 0.8rem;
  padding: 0.8rem 0.9rem;
  border-radius: 12px;
  border: 1px solid var(--line);
  background: rgba(255, 255, 255, 0.85);
}

.config-fields {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.6rem;
}

.config-field {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  min-width: 0;
  color: var(--muted);
  font-size: 0.74rem;
}

.config-field input,
.config-field select {
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
  padding: 0.5rem 0.65rem;
  border-radius: 9px;
  border: 1px solid var(--line);
  background: rgba(37, 99, 235, 0.035);
  color: var(--text);
  font-size: 0.84rem;
  outline: none;
}

.config-field input:focus,
.config-field select:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}

.config-error {
  margin: 0.5rem 0 0;
  color: var(--danger);
  font-size: 0.76rem;
}

.config-actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.5rem;
  margin-top: 0.7rem;
}

.edit-enter-active,
.edit-leave-active {
  transition: opacity 0.15s ease, transform 0.15s ease;
}

.edit-enter-from,
.edit-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}

@media (max-width: 560px) {
  .config-fields {
    grid-template-columns: 1fr;
  }
}

/* ---------- 指标 ---------- */
.stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 1rem;
  margin-top: 0.6rem;
}

.stat {
  position: relative;
  display: flex;
  align-items: center;
  gap: 0.9rem;
  padding: 1.2rem 1.2rem 1.25rem;
  overflow: hidden;
  transition: transform 0.18s ease, border-color 0.18s ease;
}

.stat:hover {
  transform: translateY(-4px);
  border-color: var(--line-strong);
}

.stat::after {
  content: '';
  position: absolute;
  right: -30px;
  top: -30px;
  width: 100px;
  height: 100px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(37, 99, 235, 0.16), transparent 70%);
  pointer-events: none;
}

.stat-icon {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  flex: none;
  border-radius: 12px;
  color: var(--accent);
  background: rgba(37, 99, 235, 0.1);
  border: 1px solid rgba(37, 99, 235, 0.22);
}

.stat-body {
  min-width: 0;
}

.stat-label {
  margin: 0;
  color: var(--muted);
  font-size: 0.78rem;
  letter-spacing: 0.04em;
}

.stat-value {
  margin: 0.15rem 0 0;
  color: var(--heading);
  font-size: 1.55rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  line-height: 1.2;
}

.stat-value small {
  margin-left: 0.2rem;
  color: var(--muted);
  font-size: 0.75rem;
  font-weight: 500;
}

.stat-trend {
  position: absolute;
  right: 0.9rem;
  bottom: 0.7rem;
  display: inline-flex;
  align-items: center;
  gap: 0.15rem;
  color: var(--accent);
  font-size: 0.7rem;
  opacity: 0.85;
}

/* ---------- 走势图与矩阵 ---------- */
.dash-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr);
  gap: 1.2rem;
  align-items: stretch;
}

.chart-card {
  padding: 1.4rem 1.4rem 0.8rem;
}

.chart-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}

.chart-head h3 {
  margin: 0;
  color: var(--heading);
  font-size: 1.05rem;
}

.chart-head p {
  margin: 0.25rem 0 0;
  color: var(--muted);
  font-size: 0.8rem;
}

.legend {
  display: flex;
  gap: 1rem;
  color: var(--muted);
  font-size: 0.78rem;
  padding-top: 0.2rem;
}

.legend span {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}

.l-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.l-a {
  background: var(--accent);
  box-shadow: 0 0 8px var(--accent);
}

.l-b {
  background: var(--accent-2);
  box-shadow: 0 0 8px var(--accent-2);
}

.chart-svg {
  width: 100%;
  height: auto;
  margin-top: 0.6rem;
  overflow: visible;
}

.line-anim {
  stroke-dasharray: 1;
  stroke-dashoffset: 1;
  animation: drawLine 0.9s 0.12s cubic-bezier(0.4, 0, 0.2, 1) forwards;
}

.line-health {
  animation-delay: 0.24s;
}

.area-fill {
  animation: fadeIn 0.5s 0.24s ease both;
}

.pulse-dot {
  filter: drop-shadow(0 0 6px rgba(37, 99, 235, 0.9));
  animation: pulse 1.32s ease-in-out infinite;
}

@keyframes drawLine {
  to {
    stroke-dashoffset: 0;
  }
}

.modality {
  padding: 1.4rem 1.3rem;
}

.modality h3 {
  margin: 0 0 0.9rem;
  color: var(--heading);
  font-size: 1.05rem;
}

.matrix-state {
  margin: 0.9rem 0 0;
  color: var(--muted);
  font-size: 0.82rem;
}

.matrix-error {
  color: var(--danger);
}

.modality ul {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.modality li {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.55rem 0.65rem;
  border-radius: 12px;
  background: rgba(37, 99, 235, 0.025);
  border: 1px solid transparent;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}

.modality li:hover {
  border-color: var(--line);
  background: rgba(37, 99, 235, 0.045);
}

.mod-icon {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  flex: none;
  border-radius: 9px;
  color: var(--accent-2);
  background: rgba(59, 130, 246, 0.1);
}

.mod-body {
  flex: 1;
  min-width: 0;
}

.mod-top {
  display: flex;
  justify-content: space-between;
  gap: 0.5rem;
  font-size: 0.82rem;
  margin-bottom: 0.35rem;
}

.mod-top strong {
  color: var(--text);
  font-weight: 500;
}

.mod-top span {
  color: var(--muted);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.mod-bar {
  height: 5px;
  border-radius: 999px;
  background: rgba(37, 99, 235, 0.07);
  overflow: hidden;
}

.mod-bar span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--accent), var(--accent-2));
  box-shadow: 0 0 10px rgba(37, 99, 235, 0.5);
  transition: width 0.45s cubic-bezier(0.22, 0.68, 0.26, 1);
}

/* ---------- 生长阶段 ---------- */
.growth {
  padding: 1.6rem 1.6rem 1.4rem;
}

.growth-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}

.growth-head h3 {
  margin: 0;
  color: var(--heading);
  font-size: 1.05rem;
}

.growth-head p {
  margin: 0.25rem 0 0;
  color: var(--muted);
  font-size: 0.8rem;
}

.growth-head-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.growth-editor {
  margin-top: 0.9rem;
}

.growth-preview {
  margin: 0.65rem 0 0;
  color: var(--muted);
  font-size: 0.76rem;
  line-height: 1.65;
}

.growth-preview span {
  display: block;
  opacity: 0.85;
}

.stages {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 0.5rem;
  margin: 1.6rem 0 1.3rem;
}

.stage {
  position: relative;
  display: flex;
  align-items: flex-start;
  gap: 0.6rem;
  color: var(--muted);
}

.stage:not(:last-child)::after {
  content: '';
  position: absolute;
  top: 11px;
  left: 28px;
  right: -4px;
  height: 1px;
  background: linear-gradient(90deg, rgba(37, 99, 235, 0.3), rgba(37, 99, 235, 0.08));
}

.stage.done:not(:last-child)::after {
  background: linear-gradient(90deg, var(--accent), rgba(37, 99, 235, 0.35));
}

.stage-node {
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  flex: none;
  border-radius: 50%;
  border: 1px solid var(--line-strong);
  background: var(--bg-soft);
  color: var(--muted);
  z-index: 1;
}

.stage-node i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
}

.stage.done .stage-node {
  border-color: var(--accent);
  background: rgba(37, 99, 235, 0.15);
  color: var(--accent);
}

.stage.current .stage-node {
  border-color: var(--accent);
  color: var(--accent);
  box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.14), 0 0 18px rgba(37, 99, 235, 0.5);
  animation: pulse 1.44s ease-in-out infinite;
}

.stage-text {
  display: flex;
  flex-direction: column;
  line-height: 1.35;
  padding-top: 1px;
}

.stage-text strong {
  font-size: 0.86rem;
  color: var(--text);
  font-weight: 500;
}

.stage.done .stage-text strong,
.stage.current .stage-text strong {
  color: var(--heading);
}

.stage-text small {
  font-size: 0.7rem;
  color: var(--muted);
}

.progress-track {
  height: 6px;
  border-radius: 999px;
  background: rgba(37, 99, 235, 0.06);
  overflow: hidden;
}

.progress-track span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--accent), var(--accent-2));
  box-shadow: 0 0 14px rgba(37, 99, 235, 0.55);
  animation: growBar 0.6s cubic-bezier(0.22, 0.68, 0.26, 1) both;
}

@keyframes growBar {
  from {
    width: 0 !important;
  }
}

/* ---------- 底部 ---------- */
.home-bottom {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.2rem;
  align-items: stretch;
}

.cta {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 2.4rem 1.8rem;
  text-align: center;
  background:
    radial-gradient(320px 200px at 85% 10%, rgba(37, 99, 235, 0.18), transparent 70%),
    linear-gradient(160deg, rgba(255, 255, 255, 0.94), rgba(241, 247, 255, 0.9));
}

.cta h2 {
  margin: 0 0 0.6rem;
  color: var(--heading);
  font-size: 1.35rem;
}

.cta p:not(.eyebrow) {
  margin: 0 0 1.4rem;
  color: var(--muted);
  font-size: 0.9rem;
  line-height: 1.75;
}

/* ---------- 响应式 ---------- */
@media (max-width: 980px) {
  .hero-grid,
  .dash-grid {
    grid-template-columns: 1fr;
  }

  .hero {
    padding-top: 3rem;
  }

  .scan-card {
    transform: none;
    max-width: 460px;
    margin: 0 auto;
  }

  .stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .stats {
    grid-template-columns: 1fr;
  }

  .stages {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    row-gap: 1rem;
  }

  .stage:not(:last-child)::after {
    display: none;
  }

  .scan-stage {
    height: 260px;
  }
}
</style>
