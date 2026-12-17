<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import UiIcon from '@/components/UiIcon.vue'
import { getControlDevices, getControlLogs, setControlDevice } from '@/api/sitecontent'

const CIRC = 2 * Math.PI * 42

const env = reactive({
  temp: 23.6,
  humidity:68,
  light: 18.5,
  co2: 620,
})

const gaugeDefs = [
  { key: 'temp', label: '空气温度', icon: 'temp', unit: '°C', max: 40, color: '#2563eb', hint: '目标 22–25°C' },
  { key: 'humidity', label: '空气湿度', icon: 'drop', unit: '%', max: 100, color: '#3b82f6', hint: '目标 60–75%' },
  { key: 'light', label: '光照强度', icon: 'sun', unit: 'klx', max: 30, color: '#d97706', hint: '目标 ≥ 18 klx' },
  { key: 'co2', label: 'CO₂ 浓度', icon: 'wind', unit: 'ppm', max: 1500, color: '#60a5fa', hint: '目标 500–800 ppm' },
]

const gauges = computed(() =>
  gaugeDefs.map((g) => {
    const raw = env[g.key]
    return {
      ...g,
      display: g.key === 'temp' || g.key === 'light' ? raw.toFixed(1) : Math.round(raw),
      pct: Math.min(Math.max(raw / g.max, 0.04), 1),
    }
  }),
)

const devices = reactive([
  { id: 'light', name: '补光灯组', desc: '全光谱补光 · 4 区', icon: 'sun', on: true },
  { id: 'fan', name: '循环风机', desc: '棚内空气循环', icon: 'wind', on: true },
  { id: 'humid', name: '加湿泵', desc: '雾化加湿 · 3 L/h', icon: 'drop', on: false },
  { id: 'fert', name: '水肥泵', desc: '双通道比例配比', icon: 'flask', on: false },
  { id: 'shade', name: '遮阳帘', desc: '电动卷帘 · 1 组', icon: 'layers', on: false },
])

const onlineCount = computed(() => devices.filter((d) => d.on).length)

const logs = ref([])
const logsLoading = ref(true)
const logsError = ref('')
const devicesLoading = ref(true)
const devicesLoaded = ref(false)
const devicesError = ref('')
const deviceSaving = ref(false)

async function loadDevices() {
  devicesLoading.value = true
  devicesError.value = ''
  try {
    const data = await getControlDevices()
    const byId = new Map((Array.isArray(data.items) ? data.items : []).map((item) => [item.id, item]))
    devices.forEach((d) => {
      if (byId.has(d.id)) d.on = Boolean(byId.get(d.id).on)
    })
    devicesLoaded.value = true
  } catch (err) {
    devicesError.value = err?.message || '设备状态加载失败，请稍后重试'
  } finally {
    devicesLoading.value = false
  }
}

async function loadLogs() {
  logsLoading.value = true
  logsError.value = ''
  try {
    const data = await getControlLogs(8)
    logs.value = Array.isArray(data.items) ? data.items : []
  } catch (err) {
    logsError.value = err?.message || '控制日志加载失败，请稍后重试'
  } finally {
    logsLoading.value = false
  }
}

async function toggleDevice(d) {
  if (deviceSaving.value || !devicesLoaded.value) return
  deviceSaving.value = true
  devicesError.value = ''
  try {
    const data = await setControlDevice(d.id, !d.on)
    if (data.item) d.on = Boolean(data.item.on)
    if (data.log) logs.value = [data.log, ...logs.value].slice(0, 8)
    if (data.changed) showToast(`${d.name}已${d.on ? '开启' : '关闭'}`)
  } catch (err) {
    devicesError.value = err?.message || '设备状态保存失败，请稍后重试'
    showToast(`设备状态保存失败：${devicesError.value}`)
  } finally {
    deviceSaving.value = false
  }
}

const toast = ref('')
let toastTimer = null
let envTimer = null

function showToast(msg) {
  toast.value = msg
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    toast.value = ''
  }, 2300)
}

function jitter(value, delta, min, max, decimals) {
  const next = Math.min(max, Math.max(min, value + (Math.random() - 0.5) * delta * 2))
  return Number(next.toFixed(decimals))
}

onMounted(() => {
  loadDevices()
  loadLogs()
  envTimer = setInterval(() => {
    env.temp = jitter(env.temp, 0.25, 22.6, 25.4, 1)
    env.humidity = jitter(env.humidity, 1.2, 60, 76, 0)
    env.light = jitter(env.light, 0.45, 16.5, 21.5, 1)
    env.co2 = jitter(env.co2, 18, 520, 780, 0)
  }, 2500)
})

onUnmounted(() => {
  clearInterval(envTimer)
  clearTimeout(toastTimer)
})
</script>

<template>
  <div class="control">
    <section class="page-hero">
      <div class="container">
        <p class="eyebrow rise">Smart Control Console</p>
        <h1 class="rise" style="--delay: 40ms">
          育苗环境<span class="gradient-text">智能控制台</span>
        </h1>
        <p class="lead rise" style="--delay: 80ms">
          实时掌握棚内温湿度、光照与 CO₂ 变化，按需手动开启或关闭执行设备，
          所有操作都会记录到控制日志。
        </p>
        <div class="hero-status rise" style="--delay: 120ms">
          <span class="chip chip-accent">
            <span class="dot"></span>
            手动控制中
          </span>
          <span class="chip"><UiIcon name="clock" :size="14" />批次 B-07 · 第 18 天</span>
          <span class="chip"><UiIcon name="cpu" :size="14" />执行设备 {{ devicesLoaded ? onlineCount : '—' }} / {{ devices.length }} 运行</span>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="control-grid">
          <!-- 环境仪表盘 -->
          <div class="panel glass rise">
            <div class="panel-head">
              <div>
                <h2>环境实时数据</h2>
                <p>每 2.5 秒自动刷新 · 演示模拟数据</p>
              </div>
              <span class="chip chip-accent"><span class="dot"></span>实时</span>
            </div>
            <div class="gauges">
              <div v-for="g in gauges" :key="g.key" class="gauge">
                <div class="gauge-ring">
                  <svg viewBox="0 0 100 100" aria-hidden="true">
                    <circle cx="50" cy="50" r="42" class="ring-bg" />
                    <circle
                      cx="50"
                      cy="50"
                      r="42"
                      class="ring-val"
                      :stroke="g.color"
                      :stroke-dasharray="`${CIRC * g.pct} ${CIRC}`"
                      transform="rotate(-90 50 50)"
                    />
                  </svg>
                  <div class="gauge-center">
                    <UiIcon :name="g.icon" :size="17" :style="{ color: g.color }" />
                    <strong>{{ g.display }}</strong>
                    <small>{{ g.unit }}</small>
                  </div>
                </div>
                <h3>{{ g.label }}</h3>
                <p>{{ g.hint }}</p>
              </div>
            </div>
            <div class="env-foot">
              <UiIcon name="shield" :size="15" />
              当前环境整体处于适宜区间，持续监测中
            </div>
          </div>

          <!-- 手动控制模式 -->
          <aside class="panel glass rise" style="--delay: 50ms">
            <div class="panel-head">
              <div>
                <h2>手动控制模式</h2>
                <p>当前仅支持手动开启或关闭设备</p>
              </div>
              <span class="chip chip-accent"><span class="dot"></span>手动模式</span>
            </div>

            <div class="manual-notice">
              <span class="manual-icon"><UiIcon name="shield" :size="20" /></span>
              <div>
                <strong>自动策略已关闭</strong>
                <p>系统不会依据温度、湿度或光照阈值自动联动设备，请在下方“执行设备”中手动操作。</p>
              </div>
            </div>

            <ul class="manual-tips">
              <li><span class="tip-dot"></span>每次手动开关都会写入控制日志。</li>
              <li><span class="tip-dot"></span>设备开关状态会保存到后台；当前环境数据仍为演示模拟。</li>
            </ul>
          </aside>
        </div>

        <div class="control-grid row-two">
          <!-- 执行设备 -->
          <div class="panel glass rise">
            <div class="panel-head">
              <div>
                <h2>执行设备</h2>
                <p>点击开关可手动开启或关闭设备</p>
              </div>
              <span class="chip"><span class="dot"></span>人工控制</span>
            </div>
            <p v-if="devicesError" class="log-error" role="alert">{{ devicesError }}</p>
            <p v-if="devicesLoading" class="log-empty">正在加载设备状态…</p>
            <ul v-else-if="devicesLoaded" class="device-list">
              <li v-for="d in devices" :key="d.id" class="device-item">
                <span class="device-icon" :class="{ active: d.on }">
                  <UiIcon :name="d.icon" :size="20" />
                </span>
                <div class="device-text">
                  <strong>{{ d.name }}</strong>
                  <small>{{ d.desc }}</small>
                </div>
                <button
                  class="switch"
                  :class="{ on: d.on }"
                  :disabled="deviceSaving || devicesLoading || !devicesLoaded"
                  role="switch"
                  :aria-checked="d.on"
                  :aria-label="`${d.name}开关`"
                  @click="toggleDevice(d)"
                >
                  <span class="switch-knob"></span>
                </button>
              </li>
            </ul>
          </div>

          <!-- 日志 -->
          <div class="panel glass rise" style="--delay: 50ms">
            <div class="panel-head">
              <div>
                <h2>控制日志</h2>
                <p>记录最近 8 条控制与告警事件</p>
              </div>
              <span class="chip"><UiIcon name="clock" :size="14" />实时</span>
            </div>
            <p v-if="logsError" class="log-error" role="alert">{{ logsError }}</p>
            <p v-if="logsLoading" class="log-empty">加载中…</p>
            <p v-else-if="!logs.length" class="log-empty">暂无控制日志</p>
            <ul v-else class="log-list">
              <li v-for="(l, i) in logs" :key="l.id ?? `${l.time}-${i}-${l.text}`">
                <span class="log-time">{{ l.time }}</span>
                <span class="log-dot" :class="l.type"></span>
                <p>{{ l.text }}</p>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </section>

    <Transition name="toast">
      <div v-if="toast" class="toast glass" role="status">
        <UiIcon name="check" :size="18" />{{ toast }}
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.hero-status {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  margin-top: 1.5rem;
}

.control-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr);
  gap: 1.2rem;
  align-items: stretch;
}

.control-grid + .control-grid {
  margin-top: 1.2rem;
}

.control-grid.row-two {
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
}

.panel {
  padding: 1.4rem;
}

.panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
}

.panel-head h2 {
  margin: 0;
  color: var(--heading);
  font-size: 1.05rem;
}

.panel-head p {
  margin: 0.25rem 0 0;
  color: var(--muted);
  font-size: 0.78rem;
}

/* 仪表盘 */
.gauges {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.8rem;
  margin: 1.4rem 0 1.1rem;
}

.gauge {
  text-align: center;
  padding: 0.8rem 0.4rem;
  border-radius: 14px;
  background: rgba(37, 99, 235, 0.025);
  border: 1px solid transparent;
  transition: border-color 0.15s ease, background-color 0.15s ease, transform 0.15s ease;
}

.gauge:hover {
  border-color: var(--line);
  background: rgba(37, 99, 235, 0.04);
  transform: translateY(-3px);
}

.gauge-ring {
  position: relative;
  width: 108px;
  max-width: 100%;
  aspect-ratio: 1;
  margin: 0 auto 0.7rem;
}

.gauge-ring svg {
  width: 100%;
  height: 100%;
  display: block;
}

.ring-bg {
  fill: none;
  stroke: rgba(37, 99, 235, 0.07);
  stroke-width: 7;
}

.ring-val {
  fill: none;
  stroke-width: 7;
  stroke-linecap: round;
  transition: stroke-dasharray 0.54s cubic-bezier(0.22, 0.68, 0.26, 1);
  filter: drop-shadow(0 0 6px rgba(37, 99, 235, 0.25));
}

.gauge-center {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  line-height: 1.1;
}

.gauge-center strong {
  margin-top: 0.25rem;
  color: var(--heading);
  font-size: 1.3rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.gauge-center small {
  color: var(--muted);
  font-size: 0.68rem;
  letter-spacing: 0.04em;
}

.gauge h3 {
  margin: 0 0 0.15rem;
  color: var(--text);
  font-size: 0.86rem;
  font-weight: 500;
}

.gauge p {
  margin: 0;
  color: var(--muted);
  font-size: 0.7rem;
}

.env-foot {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding-top: 0.9rem;
  border-top: 1px solid rgba(37, 99, 235, 0.1);
  color: var(--muted);
  font-size: 0.8rem;
}

.env-foot :deep(.ui-icon) {
  color: var(--accent);
}

/* 手动控制模式 */
.manual-notice {
  display: flex;
  align-items: flex-start;
  gap: 0.8rem;
  margin-top: 1.1rem;
  padding: 1rem;
  border: 1px solid rgba(37, 99, 235, 0.12);
  border-radius: 14px;
  background: rgba(37, 99, 235, 0.05);
}

.manual-icon {
  display: grid;
  place-items: center;
  flex: none;
  width: 38px;
  height: 38px;
  border: 1px solid rgba(37, 99, 235, 0.2);
  border-radius: 11px;
  color: var(--accent);
  background: rgba(37, 99, 235, 0.1);
}

.manual-notice strong {
  display: block;
  margin-bottom: 0.25rem;
  color: var(--heading);
  font-size: 0.88rem;
}

.manual-notice p {
  margin: 0;
  color: var(--muted);
  font-size: 0.78rem;
  line-height: 1.6;
}

.manual-tips {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  margin: 1rem 0 0;
  padding: 0;
  list-style: none;
}

.manual-tips li {
  display: flex;
  align-items: flex-start;
  gap: 0.6rem;
  color: var(--text);
  font-size: 0.8rem;
  line-height: 1.5;
}

.tip-dot {
  flex: none;
  width: 5px;
  height: 5px;
  margin-top: 0.45rem;
  border-radius: 50%;
  background: var(--accent);
}

/* 开关 */
.switch {
  position: relative;
  flex: none;
  width: 44px;
  height: 24px;
  padding: 0;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: rgba(37, 99, 235, 0.06);
  transition: background-color 0.15s ease, border-color 0.15s ease;
}

.switch.on {
  border-color: transparent;
  background: linear-gradient(120deg, var(--accent), #3b82f6);
  box-shadow: 0 0 16px rgba(37, 99, 235, 0.35);
}

.switch-knob {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #ffffff;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.18);
  transition: transform 0.17s cubic-bezier(0.22, 0.68, 0.26, 1), background-color 0.15s ease;
}

.switch.on .switch-knob {
  transform: translateX(20px);
  background: #ffffff;
}

/* 设备 */
.device-list {
  list-style: none;
  margin: 1rem 0 0;
  padding: 0;
}

.device-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem 0.2rem;
  border-top: 1px solid rgba(37, 99, 235, 0.08);
}

.device-icon {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  flex: none;
  border-radius: 11px;
  color: var(--muted);
  background: rgba(37, 99, 235, 0.04);
  border: 1px solid var(--line);
  transition: color 0.15s ease, background-color 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;
}

.device-icon.active {
  color: var(--accent);
  background: rgba(37, 99, 235, 0.1);
  border-color: rgba(37, 99, 235, 0.3);
  box-shadow: 0 0 18px rgba(37, 99, 235, 0.14);
}

.device-text {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  line-height: 1.35;
}

.device-text strong {
  color: var(--text);
  font-size: 0.88rem;
  font-weight: 500;
}

.device-text small {
  color: var(--muted);
  font-size: 0.72rem;
}

/* 日志 */
.log-list {
  list-style: none;
  margin: 1rem 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.log-list li {
  display: flex;
  align-items: flex-start;
  gap: 0.65rem;
  padding: 0.68rem 0.2rem;
  border-top: 1px solid rgba(37, 99, 235, 0.08);
  animation: fadeIn 0.24s ease both;
}

.log-time {
  color: var(--muted);
  font-size: 0.74rem;
  font-variant-numeric: tabular-nums;
  padding-top: 1px;
  flex: none;
  font-family: 'Consolas', 'SFMono-Regular', monospace;
}

.log-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  margin-top: 6px;
  flex: none;
  background: var(--muted);
}

.log-dot.auto {
  background: var(--accent);
  box-shadow: 0 0 8px var(--accent);
}

.log-dot.manual {
  background: var(--accent-2);
  box-shadow: 0 0 8px var(--accent-2);
}

.log-dot.warn {
  background: var(--amber);
  box-shadow: 0 0 8px var(--amber);
}

.log-list p {
  margin: 0;
  color: var(--text);
  font-size: 0.83rem;
  line-height: 1.55;
}

.log-empty,
.log-error {
  margin: 1rem 0 0;
  font-size: 0.8rem;
  color: var(--muted);
}

.log-error {
  color: var(--danger);
}

.switch:disabled {
  opacity: 0.6;
  cursor: wait;
}

/* Toast */
.toast {
  position: fixed;
  left: 50%;
  bottom: 2rem;
  z-index: 90;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
  gap: 0.5rem;
  max-width: min(90vw, 560px);
  padding: 0.8rem 1.2rem;
  border-color: rgba(37, 99, 235, 0.4);
  color: var(--text);
  font-size: 0.84rem;
  background: rgba(255, 255, 255, 0.97);
  box-shadow: 0 18px 50px rgba(30, 64, 175, 0.17);
}

.toast :deep(.ui-icon) {
  color: var(--accent);
}

.toast-enter-active,
.toast-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}

.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translate(-50%, 12px);
}

@media (max-width: 1040px) {
  .gauges {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 920px) {
  .control-grid,
  .control-grid.row-two {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .gauge-ring {
    width: 96px;
  }
}
</style>
