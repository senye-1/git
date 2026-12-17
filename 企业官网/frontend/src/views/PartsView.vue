<script setup>
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import UiIcon from '@/components/UiIcon.vue'
import {
  createPart,
  deletePart,
  getParts,
  getSession,
  importLegacyParts,
  updatePart,
} from '@/api/sitecontent'

const categories = [
  { key: 'all', label: '全部零件' },
  { key: 'sensor', label: '感知传感器' },
  { key: 'actuator', label: '执行部件' },
  { key: 'controller', label: '主控与采集' },
  { key: 'structure', label: '结构与配套' },
]

const iconOptions = [
  { name: 'camera', label: '相机 / 视觉' },
  { name: 'temp', label: '温度' },
  { name: 'wind', label: '风 / 气体' },
  { name: 'sun', label: '光照' },
  { name: 'drop', label: '水分 / 湿度' },
  { name: 'cpu', label: '主控芯片' },
  { name: 'layers', label: '采集 / 结构' },
  { name: 'box', label: '支架 / 箱体' },
  { name: 'spark', label: '电源 / 驱动' },
  { name: 'flask', label: '水肥 / 化学' },
]

const PART_STORAGE_KEY = 'seedling-parts-v1'
const PART_MIGRATION_KEY = 'seedling-parts-server-v1'

const categoryLabels = {
  sensor: '感知传感器',
  actuator: '执行部件',
  controller: '主控与采集',
  structure: '结构与配套',
}

function normalizePart(part) {
  if (!part || typeof part !== 'object') return null
  const cat = Object.prototype.hasOwnProperty.call(categoryLabels, part.cat) ? part.cat : 'sensor'
  return {
    id: String(part.id || `part-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`),
    name: String(part.name || '未命名零件').trim() || '未命名零件',
    model: String(part.model || '').trim() || '—',
    cat,
    icon: iconOptions.some((i) => i.name === part.icon) ? part.icon : 'box',
    specs: Array.isArray(part.specs) ? part.specs.map(String).filter(Boolean) : [],
  }
}

const parts = ref([])
const loading = ref(true)
const loadError = ref('')
const canEdit = ref(false)
const saving = ref(false)
const deleteTarget = ref(null)
const deleting = ref(false)
const deleteError = ref('')

function readLegacyParts() {
  try {
    const rawText = localStorage.getItem(PART_STORAGE_KEY)
    if (rawText === null) return null
    const raw = JSON.parse(rawText)
    return Array.isArray(raw) ? raw.map(normalizePart).filter(Boolean) : null
  } catch {
    return null
  }
}

function hasMigrationMarker() {
  try {
    return localStorage.getItem(PART_MIGRATION_KEY) === '1'
  } catch {
    return true
  }
}

function setMigrationMarker() {
  try {
    localStorage.setItem(PART_MIGRATION_KEY, '1')
  } catch {
    /* 本地存储不可用时忽略 */
  }
}

async function loadContent() {
  loading.value = true
  loadError.value = ''
  const [sessionResult, partsResult] = await Promise.allSettled([getSession(), getParts()])
  let items = []
  let loaded = false
  if (partsResult.status === 'fulfilled') {
    items = (partsResult.value.items || []).map(normalizePart).filter(Boolean)
    loaded = true
  } else {
    loadError.value = partsResult.reason?.message || '零件加载失败，请稍后重试'
  }
  canEdit.value = sessionResult.status === 'fulfilled' && Boolean(sessionResult.value?.can_edit?.parts)

  if (loaded && canEdit.value && !hasMigrationMarker()) {
    const legacy = readLegacyParts()
    if (legacy !== null) {
      try {
        const result = await importLegacyParts(legacy)
        items = (result.items || []).map(normalizePart).filter(Boolean)
        setMigrationMarker()
      } catch {
        /* 旧浏览器数据导入失败时以后台数据为准，下次加载重试 */
      }
    } else {
      setMigrationMarker()
    }
  }

  parts.value = items
  loading.value = false
}

const activeCat = ref('all')
const keyword = ref('')
const editorOpen = ref(false)
const editingId = ref(null)
const editorError = ref('')
const draft = reactive({
  name: '',
  model: '',
  cat: 'sensor',
  icon: 'box',
  specsText: '',
})

const filtered = computed(() => {
  const kw = keyword.value.trim().toLowerCase()
  return parts.value.filter((p) => {
    const matchCat = activeCat.value === 'all' || p.cat === activeCat.value
    const matchKw =
      !kw ||
      p.name.toLowerCase().includes(kw) ||
      p.model.toLowerCase().includes(kw) ||
      p.specs.join(' ').toLowerCase().includes(kw)
    return matchCat && matchKw
  })
})

function countOf(key) {
  return key === 'all' ? parts.value.length : parts.value.filter((p) => p.cat === key).length
}

function resetFilters() {
  activeCat.value = 'all'
  keyword.value = ''
}

function openCreate() {
  if (!canEdit.value) return
  editingId.value = null
  Object.assign(draft, { name: '', model: '', cat: 'sensor', icon: 'box', specsText: '' })
  editorError.value = ''
  editorOpen.value = true
}

function openEdit(part) {
  if (!canEdit.value) return
  editingId.value = part.id
  Object.assign(draft, {
    name: part.name,
    model: part.model,
    cat: part.cat,
    icon: part.icon,
    specsText: part.specs.join('\n'),
  })
  editorError.value = ''
  editorOpen.value = true
}

async function savePart() {
  if (saving.value) return
  if (!canEdit.value) {
    editorError.value = '请先登录后台管理员账号'
    return
  }
  const name = draft.name.trim()
  if (!name) {
    editorError.value = '请填写零件名称'
    return
  }
  const payload = {
    name,
    model: String(draft.model || '').trim(),
    cat: draft.cat,
    icon: draft.icon,
    specs: String(draft.specsText || '')
      .split('\n')
      .map((line) => line.trim())
      .filter(Boolean),
  }
  saving.value = true
  try {
    const result = editingId.value ? await updatePart(editingId.value, payload) : await createPart(payload)
    const saved = normalizePart(result.item)
    if (!saved) throw new Error('服务器返回的数据格式不正确')
    if (editingId.value) {
      const idx = parts.value.findIndex((p) => p.id === editingId.value)
      if (idx !== -1) parts.value[idx] = saved
      else parts.value.unshift(saved)
    } else {
      parts.value.unshift(saved)
    }
    editorOpen.value = false
    editorError.value = ''
  } catch (err) {
    editorError.value = err?.message || '保存失败，请稍后重试'
  } finally {
    saving.value = false
  }
}

function askRemovePart(part) {
  if (!canEdit.value) return
  deleteError.value = ''
  deleteTarget.value = part
}

function closeDeleteDialog() {
  if (deleting.value) return
  deleteTarget.value = null
  deleteError.value = ''
}

async function confirmRemovePart() {
  const part = deleteTarget.value
  if (!part || deleting.value || !canEdit.value) return
  deleting.value = true
  deleteError.value = ''
  try {
    await deletePart(part.id)
    parts.value = parts.value.filter((item) => item.id !== part.id)
    deleteTarget.value = null
  } catch (err) {
    deleteError.value = err?.message || '删除失败，请稍后重试'
  } finally {
    deleting.value = false
  }
}

watch([editorOpen, deleteTarget], ([editor, target]) => {
  document.body.style.overflow = editor || target ? 'hidden' : ''
})

function onKeydown(e) {
  if (e.key !== 'Escape') return
  if (deleteTarget.value) {
    if (!deleting.value) closeDeleteDialog()
    return
  }
  if (editorOpen.value) editorOpen.value = false
}

window.addEventListener('keydown', onKeydown)

onMounted(loadContent)

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})
</script>

<template>
  <div class="parts">
    <section class="page-hero">
      <div class="container">
        <p class="eyebrow rise">Hardware Showcase</p>
        <h1 class="rise" style="--delay: 40ms">
          平台硬件<span class="gradient-text">组件与模块</span>
        </h1>
        <p class="lead rise" style="--delay: 80ms">
          集中展示平台在感知、执行、主控与结构配套方面采用的核心硬件，
          帮助客户了解方案组成与技术规格。
        </p>
        <div class="hero-badges rise" style="--delay: 120ms">
          <span class="chip chip-accent">核心硬件组成</span>
          <span class="chip">感知 · 执行 · 主控 · 结构</span>
          <span class="chip">整体方案配套</span>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="toolbar glass rise">
          <label class="search-box">
            <UiIcon name="search" :size="18" />
            <input
              v-model="keyword"
              type="search"
              placeholder="搜索零件名称、型号或规格关键词…"
              aria-label="搜索零件"
            />
            <button v-if="keyword" class="clear-btn" type="button" aria-label="清空搜索" @click="keyword = ''">
              <UiIcon name="close" :size="15" />
            </button>
          </label>
          <div class="cat-list" role="tablist" aria-label="零件分类">
            <button
              v-for="c in categories"
              :key="c.key"
              class="tab"
              :class="{ active: activeCat === c.key }"
              role="tab"
              :aria-selected="activeCat === c.key"
              @click="activeCat = c.key"
            >
              {{ c.label }} <span class="tab-count">{{ countOf(c.key) }}</span>
            </button>
          </div>
        </div>

        <div v-if="loading" class="empty glass rise">
          <span class="empty-icon"><UiIcon name="spark" :size="28" /></span>
          <h3>正在加载零件</h3>
          <p>正在读取后台数据，请稍候…</p>
        </div>

        <div v-else-if="loadError" class="empty glass rise">
          <span class="empty-icon"><UiIcon name="alert" :size="28" /></span>
          <h3>零件加载失败</h3>
          <p>{{ loadError }}</p>
          <button class="btn btn-primary btn-sm" type="button" @click="loadContent">重新加载</button>
        </div>

        <template v-else>
        <div class="result-row">
          <p class="result-line">
            找到 <strong>{{ filtered.length }}</strong> 个零件
            <template v-if="keyword">，关键词“{{ keyword }}”</template>
          </p>
          <button v-if="canEdit" class="btn btn-primary btn-sm" type="button" @click="openCreate">
            <UiIcon name="spark" :size="15" />新增零件
          </button>
        </div>

        <TransitionGroup name="card" tag="div" class="parts-grid">
          <article
            v-for="(p, i) in filtered"
            :key="p.id"
            class="part-card glass"
            :style="{ '--delay': `${(i % 8) * 60}ms` }"
          >
            <div class="part-top">
              <span class="part-icon"><UiIcon :name="p.icon" :size="22" /></span>
              <span class="chip">{{ categoryLabels[p.cat] }}</span>
            </div>
            <h2>{{ p.name }}</h2>
            <p class="part-model">{{ p.model }}</p>
            <ul class="part-specs">
              <li v-for="s in p.specs" :key="s">{{ s }}</li>
            </ul>
            <div v-if="canEdit" class="part-actions">
              <button class="action-btn" type="button" :aria-label="`编辑 ${p.name}`" @click="openEdit(p)">
                <UiIcon name="sliders" :size="13" />编辑
              </button>
              <button class="action-btn danger" type="button" :aria-label="`删除 ${p.name}`" @click="askRemovePart(p)">
                <UiIcon name="close" :size="13" />删除
              </button>
            </div>
          </article>
        </TransitionGroup>

        <div v-if="!filtered.length" class="empty glass rise">
          <span class="empty-icon"><UiIcon name="search" :size="28" /></span>
          <h3>{{ parts.length ? '没有找到匹配的零件' : '暂无零件展示数据' }}</h3>
          <p>{{ parts.length ? '可以尝试更换关键词或选择其他分类。' : (canEdit ? '点击上方“新增零件”添加需要展示的硬件内容。' : '暂无展示内容。') }}</p>
          <button v-if="parts.length" class="btn btn-primary btn-sm" @click="resetFilters">重置筛选</button>
        </div>
        </template>

        <p class="foot-note">
          <UiIcon name="shield" :size="15" />
          以上零件仅用于展示平台硬件组成与方案架构，不单独对外销售；具体配置以整体方案为准。
        </p>
      </div>
    </section>

    <Teleport to="body">
      <Transition name="modal">
        <div
          v-if="editorOpen"
          class="modal-mask"
          role="dialog"
          aria-modal="true"
          aria-label="零件编辑"
          @click.self="editorOpen = false"
        >
          <div class="modal glass editor-modal">
            <button class="modal-close" aria-label="关闭零件编辑" @click="editorOpen = false">
              <UiIcon name="close" :size="18" />
            </button>
            <div class="modal-head">
              <span class="part-icon lg"><UiIcon :name="draft.icon" :size="24" /></span>
              <div>
                <span class="chip chip-accent">{{ editingId ? '编辑零件' : '新增零件' }}</span>
                <h2>{{ editingId ? '修改零件信息' : '添加展示零件' }}</h2>
              </div>
            </div>

            <div class="editor-form">
              <label class="form-field">
                <span>零件名称 *</span>
                <input v-model="draft.name" type="text" maxlength="40" placeholder="例如：温湿度传感器" />
              </label>
              <div class="form-grid">
                <label class="form-field">
                  <span>型号</span>
                  <input v-model="draft.model" type="text" maxlength="30" placeholder="例如：SHT-40" />
                </label>
                <label class="form-field">
                  <span>所属分类</span>
                  <select v-model="draft.cat">
                    <option v-for="c in categories.filter((x) => x.key !== 'all')" :key="c.key" :value="c.key">
                      {{ c.label }}
                    </option>
                  </select>
                </label>
                <label class="form-field">
                  <span>展示图标</span>
                  <select v-model="draft.icon">
                    <option v-for="ic in iconOptions" :key="ic.name" :value="ic.name">{{ ic.label }}</option>
                  </select>
                </label>
              </div>
              <label class="form-field">
                <span>规格说明（每行一条）</span>
                <textarea
                  v-model="draft.specsText"
                  rows="4"
                  placeholder="温度精度 ±0.2°C&#10;湿度精度 ±2%RH"
                ></textarea>
              </label>
              <p v-if="editorError" class="editor-error" role="alert">{{ editorError }}</p>
            </div>

            <div class="modal-foot">
              <div class="modal-actions">
                <button class="btn btn-ghost btn-sm" type="button" @click="editorOpen = false">取消</button>
                <button class="btn btn-primary btn-sm" type="button" :disabled="saving" @click="savePart">
                  {{ saving ? '保存中…' : (editingId ? '保存修改' : '添加零件') }}
                </button>
              </div>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>

    <Teleport to="body">
      <Transition name="modal">
        <div
          v-if="deleteTarget"
          class="modal-mask"
          role="dialog"
          aria-modal="true"
          aria-label="删除零件确认"
          @click.self="closeDeleteDialog"
        >
          <div class="modal glass confirm-modal">
            <button
              class="modal-close"
              type="button"
              aria-label="关闭删除确认"
              :disabled="deleting"
              @click="closeDeleteDialog"
            >
              <UiIcon name="close" :size="18" />
            </button>
            <div class="confirm-head">
              <span class="confirm-icon"><UiIcon name="alert" :size="22" /></span>
              <div>
                <span class="chip chip-accent">删除确认</span>
                <h2>确定删除这个零件？</h2>
              </div>
            </div>
            <p class="confirm-desc">将删除零件“{{ deleteTarget.name }}”，删除后前台不再展示。</p>
            <p v-if="deleteError" class="editor-error confirm-error" role="alert">{{ deleteError }}</p>
            <div class="modal-foot">
              <div class="modal-actions">
                <button class="btn btn-ghost btn-sm" type="button" :disabled="deleting" @click="closeDeleteDialog">
                  取消
                </button>
                <button class="btn confirm-delete-btn btn-sm" type="button" :disabled="deleting" @click="confirmRemovePart">
                  {{ deleting ? '删除中…' : '确认删除' }}
                </button>
              </div>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<style scoped>
.hero-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  margin-top: 1.5rem;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
  padding: 1rem 1.1rem;
  margin-bottom: 1rem;
}

.search-box {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  flex: 1 1 280px;
  min-width: 0;
  padding: 0.55rem 0.85rem;
  border-radius: 12px;
  border: 1px solid var(--line);
  background: rgba(37, 99, 235, 0.035);
  color: var(--muted);
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.search-box:focus-within {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}

.search-box input {
  flex: 1;
  min-width: 0;
  border: none;
  outline: none;
  background: transparent;
  color: var(--text);
  font-size: 0.9rem;
}

.search-box input::placeholder {
  color: var(--muted);
  opacity: 0.75;
}

.search-box input::-webkit-search-cancel-button {
  display: none;
}

.clear-btn {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border: none;
  border-radius: 7px;
  background: rgba(37, 99, 235, 0.07);
  color: var(--muted);
}

.clear-btn:hover {
  color: var(--text);
}

.cat-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
}

.tab {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.42rem 0.9rem;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: rgba(37, 99, 235, 0.025);
  color: var(--muted);
  font-size: 0.84rem;
  transition: color 0.15s ease, border-color 0.15s ease, background-color 0.15s ease;
}

.tab:hover {
  color: var(--text);
  border-color: var(--line-strong);
}

.tab.active {
  color: #ffffff;
  border-color: transparent;
  background: linear-gradient(120deg, var(--accent), #3b82f6);
  font-weight: 600;
  box-shadow: 0 4px 14px rgba(37, 99, 235, 0.25);
}

.tab-count {
  display: inline-grid;
  place-items: center;
  min-width: 19px;
  height: 19px;
  padding: 0 0.3rem;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.12);
  font-size: 0.68rem;
  font-weight: 600;
}

.tab:not(.active) .tab-count {
  background: rgba(37, 99, 235, 0.06);
  color: var(--muted);
}

.result-line {
  margin: 0 0 1.2rem;
  color: var(--muted);
  font-size: 0.85rem;
}

.result-line strong {
  color: var(--accent);
}

.parts-grid {
  position: relative;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 1.1rem;
}

.part-card {
  display: flex;
  flex-direction: column;
  padding: 1.2rem;
  transition: transform 0.19s cubic-bezier(0.22, 0.68, 0.26, 1), border-color 0.19s ease, box-shadow 0.19s ease;
  animation: rise 0.33s cubic-bezier(0.22, 0.68, 0.26, 1) both;
  animation-delay: var(--delay, 0ms);
}

.part-card:hover {
  transform: translateY(-5px);
  border-color: var(--line-strong);
  box-shadow: 0 22px 50px rgba(30, 64, 175, 0.15);
}

.part-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.9rem;
}

.part-icon {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  flex: none;
  border-radius: 12px;
  color: var(--accent);
  background: rgba(37, 99, 235, 0.1);
  border: 1px solid rgba(37, 99, 235, 0.24);
}

.part-card h2 {
  margin: 0 0 0.2rem;
  color: var(--heading);
  font-size: 1rem;
  line-height: 1.45;
}

.part-model {
  margin: 0 0 0.8rem;
  color: var(--accent-2);
  font-size: 0.76rem;
  letter-spacing: 0.06em;
  font-family: 'Consolas', 'SFMono-Regular', monospace;
}

.part-specs {
  list-style: none;
  margin: 0 0 1rem;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  flex: 1;
}

.part-specs li {
  position: relative;
  padding-left: 0.85rem;
  color: var(--muted);
  font-size: 0.8rem;
  line-height: 1.55;
}

.part-specs li::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0.55em;
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--accent);
  opacity: 0.7;
}



.card-enter-active,
.card-leave-active {
  transition: opacity 0.17s ease, transform 0.17s ease;
}

.card-enter-from,
.card-leave-to {
  opacity: 0;
  transform: translateY(12px) scale(0.97);
}

.card-leave-active {
  position: absolute;
}

.card-move {
  transition: transform 0.18s ease;
}

.empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.4rem;
  padding: 3rem 1.5rem;
  text-align: center;
}

.empty-icon {
  display: grid;
  place-items: center;
  width: 60px;
  height: 60px;
  margin-bottom: 0.5rem;
  border-radius: 18px;
  color: var(--muted);
  background: rgba(37, 99, 235, 0.04);
  border: 1px solid var(--line);
}

.empty h3 {
  margin: 0;
  color: var(--heading);
  font-size: 1.05rem;
}

.empty p {
  margin: 0 0 0.9rem;
  color: var(--muted);
  font-size: 0.86rem;
}

.foot-note {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  margin: 2rem 0 0;
  color: var(--muted);
  font-size: 0.8rem;
  text-align: center;
}

.foot-note :deep(.ui-icon) {
  color: var(--accent);
}

@media (max-width: 1080px) {
  .parts-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 820px) {
  .parts-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 560px) {
  .parts-grid {
    grid-template-columns: 1fr;
  }

  .toolbar {
    padding: 0.9rem;
  }
}

.result-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  margin-bottom: 1.2rem;
}

.result-row .result-line {
  margin: 0;
}

.part-actions {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  margin-top: auto;
  padding-top: 0.75rem;
  border-top: 1px solid rgba(37, 99, 235, 0.1);
}

.action-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.28rem;
  padding: 0.4rem 0.62rem;
  border-radius: 9px;
  border: 1px solid var(--line);
  background: rgba(37, 99, 235, 0.04);
  color: var(--accent);
  font-size: 0.74rem;
  font-weight: 600;
  transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}

.action-btn:hover {
  background: rgba(37, 99, 235, 0.1);
  border-color: var(--line-strong);
}

.action-btn.danger {
  color: var(--danger);
  border-color: rgba(220, 38, 38, 0.2);
  background: rgba(220, 38, 38, 0.04);
}

.action-btn.danger:hover {
  background: rgba(220, 38, 38, 0.1);
  border-color: rgba(220, 38, 38, 0.35);
}

.part-icon.lg {
  width: 50px;
  height: 50px;
  border-radius: 14px;
}

.modal-mask {
  position: fixed;
  inset: 0;
  z-index: 100;
  display: grid;
  place-items: center;
  padding: 1.2rem;
  background: rgba(15, 23, 42, 0.35);
  backdrop-filter: blur(6px);
  -webkit-backdrop-filter: blur(6px);
}

.modal {
  position: relative;
  width: min(620px, 100%);
  max-height: 86vh;
  overflow-y: auto;
  padding: 1.8rem;
  background: linear-gradient(160deg, rgba(255, 255, 255, 0.98), rgba(243, 248, 255, 0.98));
}

.modal-close {
  position: absolute;
  top: 1rem;
  right: 1rem;
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: 10px;
  border: 1px solid var(--line);
  background: rgba(37, 99, 235, 0.04);
  color: var(--muted);
  transition: color 0.12s ease, border-color 0.12s ease;
}

.modal-close:hover {
  color: var(--text);
  border-color: var(--line-strong);
}

.modal-head {
  display: flex;
  align-items: center;
  gap: 0.9rem;
  padding-right: 2rem;
}

.modal-head h2 {
  margin: 0.4rem 0 0;
  color: var(--heading);
  font-size: 1.25rem;
}

.editor-form {
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
  margin-top: 1.2rem;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.7rem;
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  min-width: 0;
  color: var(--muted);
  font-size: 0.78rem;
}

.form-field input,
.form-field select,
.form-field textarea {
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
  padding: 0.6rem 0.7rem;
  border-radius: 10px;
  border: 1px solid var(--line);
  background: rgba(37, 99, 235, 0.035);
  color: var(--text);
  font-family: inherit;
  font-size: 0.86rem;
  line-height: 1.55;
  outline: none;
  resize: vertical;
}

.form-field input:focus,
.form-field select:focus,
.form-field textarea:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}

.editor-error {
  margin: 0;
  color: var(--danger);
  font-size: 0.8rem;
}

.modal-foot {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.8rem;
  flex-wrap: wrap;
  margin-top: 1.2rem;
  padding-top: 1.1rem;
  border-top: 1px solid rgba(37, 99, 235, 0.1);
}

.modal-actions {
  display: flex;
  gap: 0.6rem;
}

.confirm-modal {
  width: min(440px, 100%);
}

.confirm-head {
  display: flex;
  align-items: center;
  gap: 0.9rem;
  padding-right: 2rem;
}

.confirm-head h2 {
  margin: 0.4rem 0 0;
  color: var(--heading);
  font-size: 1.2rem;
}

.confirm-icon {
  display: grid;
  place-items: center;
  flex: none;
  width: 46px;
  height: 46px;
  border-radius: 14px;
  color: var(--danger);
  background: rgba(220, 38, 38, 0.08);
  border: 1px solid rgba(220, 38, 38, 0.22);
}

.confirm-desc {
  margin: 1.1rem 0 0;
  color: var(--muted);
  font-size: 0.9rem;
  line-height: 1.75;
}

.confirm-error {
  margin-top: 0.8rem;
}

.confirm-delete-btn {
  background: var(--danger);
  color: #fff;
  box-shadow: 0 8px 22px rgba(220, 38, 38, 0.22);
}

.confirm-delete-btn:hover {
  background: #b91c1c;
  box-shadow: 0 12px 28px rgba(220, 38, 38, 0.3);
}

.confirm-delete-btn:disabled {
  opacity: 0.65;
  cursor: not-allowed;
  transform: none;
}

.modal-close:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.17s ease;
}

.modal-enter-active .modal,
.modal-leave-active .modal {
  transition: transform 0.19s cubic-bezier(0.22, 0.68, 0.26, 1), opacity 0.17s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-from .modal,
.modal-leave-to .modal {
  opacity: 0;
  transform: translateY(18px) scale(0.97);
}

@media (max-width: 640px) {
  .form-grid {
    grid-template-columns: 1fr;
  }

  .modal {
    padding: 1.4rem;
  }
}

</style>
