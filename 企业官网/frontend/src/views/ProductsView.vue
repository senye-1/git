<script setup>
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import UiIcon from '@/components/UiIcon.vue'
import {
  createProduct,
  deleteProduct,
  getProducts,
  getSession,
  importLegacyProducts,
  updateProduct,
} from '@/api/sitecontent'

const categories = [
  { key: 'all', label: '全部' },
  { key: 'hardware', label: '硬件终端' },
  { key: 'software', label: '软件平台' },
  { key: 'solution', label: '整体方案' },
]

const iconOptions = [
  { name: 'camera', label: '相机 / 监测' },
  { name: 'chart', label: '数据分析' },
  { name: 'shield', label: '方案保障' },
  { name: 'cpu', label: '硬件控制' },
  { name: 'layers', label: '系统分层' },
  { name: 'sun', label: '光照 / 环境' },
  { name: 'leaf', label: '育苗种植' },
  { name: 'box', label: '通用模块' },
]

const PRODUCT_STORAGE_KEY = 'seedling-products-v1'
const PRODUCT_MIGRATION_KEY = 'seedling-products-server-v1'

function normalizeProduct(p) {
  if (!p || typeof p !== 'object') return null
  const catKey = ['hardware', 'software', 'solution'].includes(p.catKey) ? p.catKey : 'hardware'
  const category = categories.find((c) => c.key === catKey)?.label || '硬件终端'
  return {
    id: String(p.id || `product-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`),
    name: String(p.name || '未命名产品').trim() || '未命名产品',
    category,
    catKey,
    icon: iconOptions.some((i) => i.name === p.icon) ? p.icon : 'box',
    tag: String(p.tag || '').trim() || '产品',
    summary: String(p.summary || '').trim(),
    features: Array.isArray(p.features)
      ? p.features
          .filter((f) => f && f.label)
          .map((f) => ({ label: String(f.label), value: String(f.value || '') }))
      : [],
    points: Array.isArray(p.points) ? p.points.map(String).filter(Boolean) : [],
  }
}

const products = ref([])
const loading = ref(true)
const loadError = ref('')
const canEdit = ref(false)
const saving = ref(false)
const deleteTarget = ref(null)
const deleting = ref(false)
const deleteError = ref('')

function readLegacyProducts() {
  try {
    const rawText = localStorage.getItem(PRODUCT_STORAGE_KEY)
    if (rawText === null) return null
    const raw = JSON.parse(rawText)
    return Array.isArray(raw) ? raw.map(normalizeProduct).filter(Boolean) : null
  } catch {
    return null
  }
}

function hasMigrationMarker() {
  try {
    return localStorage.getItem(PRODUCT_MIGRATION_KEY) === '1'
  } catch {
    return true
  }
}

function setMigrationMarker() {
  try {
    localStorage.setItem(PRODUCT_MIGRATION_KEY, '1')
  } catch {
    /* 本地存储不可用时忽略 */
  }
}

async function loadContent() {
  loading.value = true
  loadError.value = ''
  const [sessionResult, productsResult] = await Promise.allSettled([getSession(), getProducts()])
  let items = []
  let loaded = false
  if (productsResult.status === 'fulfilled') {
    items = (productsResult.value.items || []).map(normalizeProduct).filter(Boolean)
    loaded = true
  } else {
    loadError.value = productsResult.reason?.message || '产品加载失败，请稍后重试'
  }
  canEdit.value = sessionResult.status === 'fulfilled' && Boolean(sessionResult.value?.can_edit?.products)

  if (loaded && canEdit.value && !hasMigrationMarker()) {
    const legacy = readLegacyProducts()
    if (legacy !== null) {
      try {
        const result = await importLegacyProducts(legacy)
        items = (result.items || []).map(normalizeProduct).filter(Boolean)
        setMigrationMarker()
      } catch {
        /* 旧浏览器数据导入失败时以后台数据为准，下次加载重试 */
      }
    } else {
      setMigrationMarker()
    }
  }

  products.value = items
  loading.value = false
}

const activeCat = ref('all')
const keyword = ref('')
const selected = ref(null)
const editorOpen = ref(false)
const editingId = ref(null)
const editorError = ref('')
const editorDraft = reactive({
  name: '',
  catKey: 'hardware',
  tag: '',
  icon: 'box',
  summary: '',
  featuresText: '',
  pointsText: '',
})

const filtered = computed(() => {
  const kw = keyword.value.trim().toLowerCase()
  return products.value.filter((p) => {
    const matchCat = activeCat.value === 'all' || p.catKey === activeCat.value
    const haystack = [
      p.name,
      p.category,
      p.tag,
      p.summary,
      ...p.features.map((f) => `${f.label} ${f.value}`),
      ...p.points,
    ]
      .join(' ')
      .toLowerCase()
    return matchCat && (!kw || haystack.includes(kw))
  })
})

function countOf(key) {
  return key === 'all' ? products.value.length : products.value.filter((p) => p.catKey === key).length
}

function openCreate() {
  if (!canEdit.value) return
  editingId.value = null
  Object.assign(editorDraft, {
    name: '',
    catKey: 'hardware',
    tag: '核心终端',
    icon: 'box',
    summary: '',
    featuresText: '',
    pointsText: '',
  })
  editorError.value = ''
  editorOpen.value = true
}

function openEdit(p) {
  if (!canEdit.value) return
  selected.value = null
  editingId.value = p.id
  Object.assign(editorDraft, {
    name: p.name,
    catKey: p.catKey,
    tag: p.tag,
    icon: p.icon,
    summary: p.summary,
    featuresText: p.features.map((f) => `${f.label}|${f.value}`).join('\n'),
    pointsText: p.points.join('\n'),
  })
  editorError.value = ''
  editorOpen.value = true
}

function parseFeatures(text) {
  return String(text || '')
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const idx = line.indexOf('|')
      if (idx === -1) return { label: line, value: '' }
      return { label: line.slice(0, idx).trim(), value: line.slice(idx + 1).trim() }
    })
    .filter((f) => f.label)
}

async function saveProduct() {
  if (saving.value) return
  if (!canEdit.value) {
    editorError.value = '请先登录后台管理员账号'
    return
  }
  const name = editorDraft.name.trim()
  const summary = editorDraft.summary.trim()
  if (!name) {
    editorError.value = '请填写产品名称'
    return
  }
  if (!summary) {
    editorError.value = '请填写产品简介'
    return
  }
  const cat = categories.find((c) => c.key === editorDraft.catKey) || categories[1]
  const payload = {
    name,
    catKey: cat.key,
    icon: editorDraft.icon,
    tag: String(editorDraft.tag || '').trim(),
    summary,
    features: parseFeatures(editorDraft.featuresText),
    points: String(editorDraft.pointsText || '')
      .split('\n')
      .map((line) => line.trim())
      .filter(Boolean),
  }
  saving.value = true
  try {
    const result = editingId.value
      ? await updateProduct(editingId.value, payload)
      : await createProduct(payload)
    const savedProduct = normalizeProduct(result.item)
    if (!savedProduct) throw new Error('服务器返回的数据格式不正确')
    if (editingId.value) {
      const idx = products.value.findIndex((p) => p.id === editingId.value)
      if (idx !== -1) products.value[idx] = savedProduct
      else products.value.unshift(savedProduct)
    } else {
      products.value.unshift(savedProduct)
    }
    editorOpen.value = false
    editorError.value = ''
  } catch (err) {
    editorError.value = err?.message || '保存失败，请稍后重试'
  } finally {
    saving.value = false
  }
}

function askRemoveProduct(product) {
  if (!canEdit.value) return
  deleteError.value = ''
  deleteTarget.value = product
}

function closeDeleteDialog() {
  if (deleting.value) return
  deleteTarget.value = null
  deleteError.value = ''
}

async function confirmRemoveProduct() {
  const product = deleteTarget.value
  if (!product || deleting.value || !canEdit.value) return
  deleting.value = true
  deleteError.value = ''
  try {
    await deleteProduct(product.id)
    products.value = products.value.filter((item) => item.id !== product.id)
    if (selected.value?.id === product.id) selected.value = null
    deleteTarget.value = null
  } catch (err) {
    deleteError.value = err?.message || '删除失败，请稍后重试'
  } finally {
    deleting.value = false
  }
}

const strengths = [
  { icon: 'layers', title: '全周期覆盖', desc: '从播种到炼苗，每个生长阶段都有对应的感知与分析方法。' },
  { icon: 'spark', title: '多模态融合', desc: '图像、光谱与环境时序数据交叉验证，评估更贴近真实长势。' },
  { icon: 'shield', title: '开放可集成', desc: '标准化接口与模块化硬件，可与既有育苗设施平滑衔接。' },
]

watch([selected, editorOpen, deleteTarget], ([sel, editing, target]) => {
  document.body.style.overflow = sel || editing || target ? 'hidden' : ''
})

function onKeydown(e) {
  if (e.key !== 'Escape') return
  if (deleteTarget.value) {
    if (!deleting.value) closeDeleteDialog()
    return
  }
  if (editorOpen.value) {
    editorOpen.value = false
    return
  }
  selected.value = null
}

window.addEventListener('keydown', onKeydown)

onMounted(loadContent)

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})
</script>

<template>
  <div class="products">
    <section class="page-hero">
      <div class="container">
        <p class="eyebrow rise">Products &amp; Solutions</p>
        <h1 class="rise" style="--delay: 40ms">
          面向智慧育苗的<span class="gradient-text">产品矩阵</span>
        </h1>
        <p class="lead rise" style="--delay: 80ms">
          从苗床级感知终端到云端分析平台，再到一站式环控方案，
          按基地规模与育苗品种灵活组合，逐步升级为可复制的智能育苗体系。
        </p>
        <div class="hero-badges rise" style="--delay: 120ms">
          <span class="chip"><UiIcon name="camera" :size="14" />苗床级监测</span>
          <span class="chip"><UiIcon name="cpu" :size="14" />环境智控</span>
          <span class="chip"><UiIcon name="chart" :size="14" />云端分析</span>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="filter-bar rise">
          <div class="tabs" role="tablist" aria-label="产品分类">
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
          <div class="filter-tools">
            <label class="search-box">
              <UiIcon name="search" :size="17" />
              <input
                v-model="keyword"
                type="search"
                placeholder="搜索产品名称、简介或标签…"
                aria-label="搜索产品"
              />
              <button v-if="keyword" class="clear-btn" type="button" aria-label="清空搜索" @click="keyword = ''">
                <UiIcon name="close" :size="14" />
              </button>
            </label>
            <button v-if="canEdit" class="btn btn-primary btn-sm" type="button" @click="openCreate">
              <UiIcon name="spark" :size="15" />新增产品
            </button>
          </div>
        </div>
        <div v-if="loading" class="empty-results glass rise">
          <UiIcon name="spark" :size="26" />
          <h3>正在加载产品</h3>
          <p>正在读取后台数据，请稍候…</p>
        </div>

        <div v-else-if="loadError" class="empty-results glass rise">
          <UiIcon name="alert" :size="26" />
          <h3>产品加载失败</h3>
          <p>{{ loadError }}</p>
          <button class="btn btn-primary btn-sm" type="button" @click="loadContent">重新加载</button>
        </div>

        <template v-else>
        <p class="result-hint result-row">
          共 {{ filtered.length }} 款产品
          <template v-if="keyword">，关键词“{{ keyword }}”</template>
        </p>

        <TransitionGroup name="card" tag="div" class="product-grid">
          <article
            v-for="(p, i) in filtered"
            :key="p.id"
            class="product-card glass"
            :style="{ '--delay': `${i * 70}ms` }"
          >
            <div class="card-top">
              <span class="prod-icon"><UiIcon :name="p.icon" :size="24" /></span>
              <div class="card-chips">
                <span class="chip">{{ p.category }}</span>
                <span class="chip chip-accent">{{ p.tag }}</span>
              </div>
            </div>
            <h2>{{ p.name }}</h2>
            <p class="prod-desc">{{ p.summary }}</p>
            <ul class="prod-points">
              <li v-for="pt in p.points" :key="pt">
                <UiIcon name="check" :size="14" />{{ pt }}
              </li>
            </ul>
            <div class="prod-foot">
              <button class="btn btn-ghost btn-sm" @click="selected = p">
                了解详情 <UiIcon name="arrow-right" :size="14" />
              </button>
              <div v-if="canEdit" class="card-actions">
                <button class="action-btn" type="button" :aria-label="`编辑 ${p.name}`" @click="openEdit(p)">
                  <UiIcon name="sliders" :size="13" />编辑
                </button>
                <button class="action-btn danger" type="button" :aria-label="`删除 ${p.name}`" @click="askRemoveProduct(p)">
                  <UiIcon name="close" :size="13" />删除
                </button>
              </div>
            </div>
          </article>
        </TransitionGroup>

        <div v-if="!filtered.length" class="empty-results glass rise">
          <UiIcon name="search" :size="26" />
          <h3>没有找到匹配的产品</h3>
          <p>{{ canEdit ? '请调整关键词或分类，或点击“新增产品”添加内容。' : '请调整关键词或分类。' }}</p>
        </div>
        </template>
      </div>
    </section>

    <section class="section strengths-section">
      <div class="container">
        <div class="section-head rise">
          <p class="eyebrow">Why Us</p>
          <h2>为什么选择育苗智眼</h2>
          <p>软硬一体、数据闭环，让育苗管理从经验驱动走向数据驱动。</p>
        </div>
        <div class="strength-grid">
          <article
            v-for="(s, i) in strengths"
            :key="s.title"
            class="strength glass rise"
            :style="{ '--delay': `${i * 100}ms` }"
          >
            <span class="strength-icon"><UiIcon :name="s.icon" :size="22" /></span>
            <h3>{{ s.title }}</h3>
            <p>{{ s.desc }}</p>
          </article>
        </div>

        <div class="cta-band glass rise">
          <div>
            <h3>需要为您的育苗基地定制方案？</h3>
            <p>告诉我们品种、规模与现有设施，我们将提供建议配置与实施建议。</p>
          </div>
          <RouterLink to="/feedback" class="btn btn-primary">
            获取方案咨询 <UiIcon name="arrow-right" :size="16" />
          </RouterLink>
        </div>
      </div>
    </section>

    <Teleport to="body">
      <Transition name="modal">
        <div
          v-if="selected"
          class="modal-mask"
          role="dialog"
          aria-modal="true"
          :aria-label="selected.name"
          @click.self="selected = null"
        >
          <div class="modal glass">
            <button class="modal-close" aria-label="关闭详情" @click="selected = null">
              <UiIcon name="close" :size="18" />
            </button>
            <div class="modal-head">
              <span class="prod-icon lg"><UiIcon :name="selected.icon" :size="28" /></span>
              <div>
                <span class="chip chip-accent">{{ selected.category }}</span>
                <h2>{{ selected.name }}</h2>
              </div>
            </div>
            <p class="modal-desc">{{ selected.summary }}</p>
            <div class="spec-grid">
              <div v-for="f in selected.features" :key="f.label" class="spec">
                <small>{{ f.label }}</small>
                <strong>{{ f.value }}</strong>
              </div>
            </div>
            <ul class="prod-points modal-points">
              <li v-for="pt in selected.points" :key="pt">
                <UiIcon name="check" :size="14" />{{ pt }}
              </li>
            </ul>
            <div class="modal-foot">
              <div class="modal-actions">
                <button class="btn btn-ghost btn-sm" @click="selected = null">关闭</button>
                <button v-if="canEdit" class="btn btn-ghost btn-sm" @click="openEdit(selected)">编辑</button>
                <RouterLink to="/feedback" class="btn btn-primary btn-sm" @click="selected = null">
                  获取方案 <UiIcon name="arrow-right" :size="14" />
                </RouterLink>
              </div>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>

    <Teleport to="body">
      <Transition name="modal">
        <div
          v-if="editorOpen"
          class="modal-mask"
          role="dialog"
          aria-modal="true"
          aria-label="产品编辑"
          @click.self="editorOpen = false"
        >
          <div class="modal glass editor-modal">
            <button class="modal-close" aria-label="关闭产品编辑" @click="editorOpen = false">
              <UiIcon name="close" :size="18" />
            </button>
            <div class="modal-head">
              <span class="prod-icon lg"><UiIcon :name="editorDraft.icon" :size="28" /></span>
              <div>
                <span class="chip chip-accent">{{ editingId ? '编辑产品' : '新增产品' }}</span>
                <h2>{{ editingId ? '修改产品信息' : '添加新产品' }}</h2>
              </div>
            </div>

            <div class="editor-form">
              <label class="form-field">
                <span>产品名称 *</span>
                <input v-model="editorDraft.name" type="text" maxlength="40" placeholder="例如：多模态苗情监测站" />
              </label>
              <div class="form-grid three">
                <label class="form-field">
                  <span>产品分类</span>
                  <select v-model="editorDraft.catKey">
                    <option v-for="c in categories.filter((x) => x.key !== 'all')" :key="c.key" :value="c.key">
                      {{ c.label }}
                    </option>
                  </select>
                </label>
                <label class="form-field">
                  <span>产品图标</span>
                  <select v-model="editorDraft.icon">
                    <option v-for="ic in iconOptions" :key="ic.name" :value="ic.name">{{ ic.label }}</option>
                  </select>
                </label>
                <label class="form-field">
                  <span>产品标签</span>
                  <input v-model="editorDraft.tag" type="text" maxlength="12" placeholder="例如：核心平台" />
                </label>
              </div>
              <label class="form-field">
                <span>产品简介 *</span>
                <textarea v-model="editorDraft.summary" rows="3" maxlength="200" placeholder="用一两句话介绍产品定位与能力"></textarea>
              </label>
              <label class="form-field">
                <span>核心参数（每行一项，格式：参数名|参数内容）</span>
                <textarea
                  v-model="editorDraft.featuresText"
                  rows="4"
                  placeholder="成像方案|2000 万像素可见光 + 4 波段多光谱&#10;通信方式|4G / LoRa / 以太网"
                ></textarea>
              </label>
              <label class="form-field">
                <span>产品亮点（每行一条）</span>
                <textarea v-model="editorDraft.pointsText" rows="4" placeholder="苗床级定点监测&#10;自动生成每日苗情简报"></textarea>
              </label>
              <p v-if="editorError" class="editor-error" role="alert">{{ editorError }}</p>
            </div>

            <div class="modal-foot">
              <div class="modal-actions">
                <button class="btn btn-ghost btn-sm" type="button" @click="editorOpen = false">取消</button>
                <button class="btn btn-primary btn-sm" type="button" :disabled="saving" @click="saveProduct">
                  {{ saving ? '保存中…' : (editingId ? '保存修改' : '添加产品') }}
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
          aria-label="删除产品确认"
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
                <h2>确定删除这个产品？</h2>
              </div>
            </div>
            <p class="confirm-desc">将删除产品“{{ deleteTarget.name }}”，删除后前台不再展示。</p>
            <p v-if="deleteError" class="editor-error confirm-error" role="alert">{{ deleteError }}</p>
            <div class="modal-foot">
              <div class="modal-actions">
                <button class="btn btn-ghost btn-sm" type="button" :disabled="deleting" @click="closeDeleteDialog">
                  取消
                </button>
                <button class="btn confirm-delete-btn btn-sm" type="button" :disabled="deleting" @click="confirmRemoveProduct">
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

.filter-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  margin-bottom: 1.6rem;
}

.tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.tab {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.5rem 1rem;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: rgba(37, 99, 235, 0.025);
  color: var(--muted);
  font-size: 0.88rem;
  transition: color 0.15s ease, border-color 0.15s ease, background-color 0.15s ease, transform 0.15s ease;
}

.tab:hover {
  color: var(--text);
  border-color: var(--line-strong);
  transform: translateY(-1px);
}

.tab.active {
  color: #ffffff;
  border-color: transparent;
  background: linear-gradient(120deg, var(--accent), #3b82f6);
  font-weight: 600;
  box-shadow: 0 6px 18px rgba(37, 99, 235, 0.28);
}

.tab-count {
  display: inline-grid;
  place-items: center;
  min-width: 20px;
  height: 20px;
  padding: 0 0.35rem;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.12);
  font-size: 0.7rem;
  font-weight: 600;
}

.tab:not(.active) .tab-count {
  background: rgba(37, 99, 235, 0.06);
  color: var(--muted);
}

.result-hint {
  color: var(--muted);
  font-size: 0.82rem;
}

.product-grid {
  position: relative;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1.2rem;
}

.product-card {
  display: flex;
  flex-direction: column;
  padding: 1.4rem;
  transition: transform 0.21s cubic-bezier(0.22, 0.68, 0.26, 1), border-color 0.21s ease, box-shadow 0.21s ease;
  animation: rise 0.36s cubic-bezier(0.22, 0.68, 0.26, 1) both;
  animation-delay: var(--delay, 0ms);
}

.product-card:hover {
  transform: translateY(-6px);
  border-color: var(--line-strong);
  box-shadow: 0 26px 60px rgba(30, 64, 175, 0.16), 0 0 0 1px rgba(37, 99, 235, 0.12) inset;
}

.card-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.6rem;
  margin-bottom: 1rem;
}

.card-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
  justify-content: flex-end;
}

.prod-icon {
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  flex: none;
  border-radius: 13px;
  color: var(--accent);
  background: linear-gradient(150deg, rgba(37, 99, 235, 0.18), rgba(59, 130, 246, 0.1));
  border: 1px solid rgba(37, 99, 235, 0.25);
}

.prod-icon.lg {
  width: 56px;
  height: 56px;
  border-radius: 16px;
}

.product-card h2 {
  margin: 0 0 0.5rem;
  color: var(--heading);
  font-size: 1.15rem;
}

.prod-desc {
  margin: 0 0 1rem;
  color: var(--muted);
  font-size: 0.88rem;
  line-height: 1.75;
  flex: 1;
}

.prod-points {
  list-style: none;
  margin: 0 0 1.2rem;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.prod-points li {
  display: flex;
  align-items: flex-start;
  gap: 0.45rem;
  color: var(--text);
  font-size: 0.82rem;
  line-height: 1.55;
}

.prod-points :deep(.ui-icon) {
  color: var(--accent);
  margin-top: 2px;
}

.prod-foot {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.7rem;
  padding-top: 1rem;
  border-top: 1px solid rgba(37, 99, 235, 0.1);
}


/* TransitionGroup */
.card-enter-active,
.card-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}

.card-enter-from,
.card-leave-to {
  opacity: 0;
  transform: translateY(14px) scale(0.97);
}

.card-leave-active {
  position: absolute;
}

.card-move {
  transition: transform 0.21s ease;
}

/* 优势 */
.strengths-section {
  padding-top: 1.5rem;
}

.strength-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1.2rem;
}

.strength {
  padding: 1.5rem;
  transition: transform 0.18s ease, border-color 0.18s ease;
}

.strength:hover {
  transform: translateY(-4px);
  border-color: var(--line-strong);
}

.strength-icon {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  margin-bottom: 0.9rem;
  border-radius: 12px;
  color: var(--accent-2);
  background: rgba(59, 130, 246, 0.1);
  border: 1px solid rgba(59, 130, 246, 0.22);
}

.strength h3 {
  margin: 0 0 0.45rem;
  color: var(--heading);
  font-size: 1.05rem;
}

.strength p {
  margin: 0;
  color: var(--muted);
  font-size: 0.88rem;
  line-height: 1.75;
}

.cta-band {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1.2rem;
  flex-wrap: wrap;
  margin-top: 2rem;
  padding: 1.7rem 1.8rem;
  background:
    radial-gradient(320px 200px at 92% 0%, rgba(37, 99, 235, 0.16), transparent 70%),
    linear-gradient(160deg, rgba(255, 255, 255, 0.94), rgba(241, 247, 255, 0.9));
}

.cta-band h3 {
  margin: 0 0 0.35rem;
  color: var(--heading);
  font-size: 1.15rem;
}

.cta-band p {
  margin: 0;
  color: var(--muted);
  font-size: 0.88rem;
}

/* 弹窗 */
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
  width: min(640px, 100%);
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
  font-size: 1.3rem;
}

.modal-desc {
  margin: 1.1rem 0 1.2rem;
  color: var(--muted);
  font-size: 0.9rem;
  line-height: 1.8;
}

.spec-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.7rem;
  margin-bottom: 1.2rem;
}

.spec {
  padding: 0.8rem;
  border-radius: 12px;
  border: 1px solid var(--line);
  background: rgba(37, 99, 235, 0.03);
}

.spec small {
  display: block;
  color: var(--muted);
  font-size: 0.72rem;
  margin-bottom: 0.25rem;
}

.spec strong {
  color: var(--text);
  font-size: 0.82rem;
  font-weight: 500;
  line-height: 1.5;
}

.modal-points {
  margin-bottom: 1.2rem;
}

.modal-foot {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.8rem;
  flex-wrap: wrap;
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

@media (max-width: 980px) {
  .product-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .strength-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .product-grid {
    grid-template-columns: 1fr;
  }

  .spec-grid {
    grid-template-columns: 1fr;
  }

  .modal {
    padding: 1.4rem;
  }
}

.filter-tools {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
  flex: 1 1 340px;
  justify-content: flex-end;
}

.search-box {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex: 1 1 240px;
  max-width: 340px;
  min-width: 0;
  padding: 0.5rem 0.8rem;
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
  font-size: 0.86rem;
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
  width: 22px;
  height: 22px;
  border: none;
  border-radius: 7px;
  background: rgba(37, 99, 235, 0.07);
  color: var(--muted);
}

.result-row {
  display: block;
  margin: -0.8rem 0 1.2rem;
}

.card-actions {
  display: flex;
  align-items: center;
  gap: 0.35rem;
}

.action-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.28rem;
  padding: 0.4rem 0.6rem;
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

.empty-results {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.45rem;
  padding: 2.6rem 1.5rem;
  color: var(--muted);
  text-align: center;
}

.empty-results h3 {
  margin: 0;
  color: var(--heading);
  font-size: 1.02rem;
}

.empty-results p {
  margin: 0;
  font-size: 0.85rem;
}

.empty-results .btn {
  margin-top: 0.4rem;
}

.editor-form {
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
  margin-top: 1.2rem;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.7rem;
}

.form-grid.three {
  grid-template-columns: repeat(3, minmax(0, 1fr));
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

.editor-modal {
  width: min(700px, 100%);
}

@media (max-width: 640px) {
  .filter-tools {
    justify-content: stretch;
  }

  .search-box {
    max-width: none;
  }

  .form-grid,
  .form-grid.three {
    grid-template-columns: 1fr;
  }
}

</style>
