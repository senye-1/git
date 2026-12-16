<script setup>
import { computed, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import UiIcon from '@/components/UiIcon.vue'

const types = ['功能建议', '使用问题', '数据准确度', '商务合作', '其他']

const form = reactive({
  name: '',
  contact: '',
  type: '功能建议',
  rating: 5,
  content: '',
})

const submitted = ref(false)
const submitting = ref(false)
const error = ref('')
const ticket = ref('')

const ratingText = computed(
  () => ({ 1: '很不满意', 2: '不太满意', 3: '一般', 4: '比较满意', 5: '非常满意' })[form.rating] || '',
)

async function submit() {
  if (submitting.value) return
  error.value = ''
  if (!form.name.trim()) {
    error.value = '请填写您的称呼'
    return
  }
  if (!form.contact.trim()) {
    error.value = '请留下联系方式，便于我们回复您'
    return
  }
  if (form.content.trim().length < 10) {
    error.value = '请至少填写 10 个字的反馈内容，便于我们准确定位问题'
    return
  }

  submitting.value = true
  try {
    const res = await fetch('/api/feedback/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: form.name.trim(),
        contact: form.contact.trim(),
        feedback_type: form.type,
        satisfaction: form.rating,
        content: form.content.trim(),
      }),
    })
    let data = null
    try {
      data = await res.json()
    } catch {
      data = null
    }
    if (!res.ok || !data || !data.ok) {
      throw new Error((data && data.error) || '提交失败，请稍后重试')
    }
    ticket.value = data.ticket || `FB-${String(data.id).padStart(6, '0')}`
    submitted.value = true
  } catch (err) {
    error.value =
      err instanceof TypeError
        ? '无法连接服务器，请稍后重试'
        : err instanceof Error && err.message
          ? err.message
          : '提交失败，请稍后重试'
  } finally {
    submitting.value = false
  }
}

function resetForm() {
  Object.assign(form, { name: '', contact: '', type: '功能建议', rating: 5, content: '' })
  error.value = ''
  ticket.value = ''
  submitting.value = false
  submitted.value = false
}

const contacts = [
  { icon: 'mail', label: '技术支持邮箱', value: 'war200810@qq.com' },
  { icon: 'phone', label: '服务热线', value: '185-4290-7944' },
  { icon: 'clock', label: '服务时间', value: '全天' },
]

const faqs = [
  {
    q: '平台的数据多久更新一次？',
    a: '环境传感数据通常每 10 秒至 1 分钟上传一次，图像按巡检计划采集，首页与控制台展示的是演示样例数据。',
  },
  {
    q: '支持哪些育苗品种？',
    a: '当前方案覆盖茄果类、叶菜类、瓜类等常见育苗品种，可通过更换生长阶段模型扩展至更多品类。',
  },
  {
    q: '可以对接现有大棚设备吗？',
    a: '支持 Modbus、MQTT 等常用协议接入传感与执行设备，也可通过开放 API 与既有管理系统对接。',
  },
  {
    q: '如何获得方案报价？',
    a: '在上方选择“商务合作”并留下联系方式与基地规模，我们会根据品种、棚区数量与现有设施提供配置建议与报价。',
  },
]
</script>

<template>
  <div class="feedback">
    <section class="page-hero">
      <div class="container">
        <p class="eyebrow rise">Feedback &amp; Support</p>
        <h1 class="rise" style="--delay: 40ms">
          您的意见，让平台<span class="gradient-text">更好用</span>
        </h1>
        <p class="lead rise" style="--delay: 80ms">
          无论是功能建议、使用中遇到的问题，还是合作意向，都欢迎告诉我们。
          每一条反馈都会被认真阅读，并成为平台持续迭代的依据。
        </p>
      </div>
    </section>

    <section class="section">
      <div class="container fb-grid">
        <!-- 表单 -->
        <form class="form glass rise" novalidate @submit.prevent="submit">
          <Transition name="swap" mode="out-in">
            <div v-if="!submitted" key="form" class="form-inner">
              <div class="form-head">
                <h2>提交反馈</h2>
                <p>带 * 为必填项，我们会在 1–2 个工作日内回复。</p>
              </div>

              <Transition name="err">
                <p v-if="error" class="form-error" role="alert">
                  <UiIcon name="alert" :size="16" />{{ error }}
                </p>
              </Transition>

              <div class="field-grid">
                <label class="field">
                  <span>称呼 *</span>
                  <input v-model="form.name" type="text" maxlength="30" placeholder="如何称呼您" autocomplete="name" />
                </label>
                <label class="field">
                  <span>联系方式 *</span>
                  <input
                    v-model="form.contact"
                    type="text"
                    maxlength="60"
                    placeholder="手机号 / 邮箱 / 微信"
                    autocomplete="email"
                  />
                </label>
              </div>

              <div class="field">
                <span>反馈类型</span>
                <div class="type-list">
                  <button
                    v-for="t in types"
                    :key="t"
                    type="button"
                    class="type-btn"
                    :class="{ active: form.type === t }"
                    :aria-pressed="form.type === t"
                    @click="form.type = t"
                  >
                    {{ t }}
                  </button>
                </div>
              </div>

              <div class="field">
                <span>整体满意度</span>
                <div class="stars" role="radiogroup" aria-label="满意度评分">
                  <button
                    v-for="n in 5"
                    :key="n"
                    type="button"
                    class="star"
                    :class="{ active: n <= form.rating }"
                    role="radio"
                    :aria-checked="form.rating === n"
                    :aria-label="`${n} 星`"
                    @click="form.rating = n"
                  >
                    <UiIcon name="star" :size="22" />
                  </button>
                  <small>{{ ratingText }}</small>
                </div>
              </div>

              <label class="field">
                <span class="field-head">
                  反馈内容 *
                  <em>{{ form.content.length }}/500</em>
                </span>
                <textarea
                  v-model="form.content"
                  rows="5"
                  maxlength="500"
                  placeholder="请描述您遇到的问题或建议，例如使用场景、期望效果等…"
                ></textarea>
              </label>

              <button type="submit" class="btn btn-primary submit-btn" :disabled="submitting">
                {{ submitting ? '提交中…' : '提交反馈' }} <UiIcon v-if="!submitting" name="send" :size="16" />
              </button>
              <p class="form-note">提交内容将保存到后台反馈库，并同步更新可查看的反馈表格。</p>
            </div>

            <div v-else key="done" class="success">
              <span class="success-icon"><UiIcon name="check" :size="34" /></span>
              <h2>反馈已提交</h2>
              <p>
                感谢您的反馈（编号 <strong>{{ ticket }}</strong>），内容已保存。
                我们会在 1–2 个工作日内通过您留下的联系方式回复。
              </p>
              <div class="success-actions">
                <button type="button" class="btn btn-ghost" @click="resetForm">再写一条</button>
                <RouterLink to="/" class="btn btn-primary">返回首页</RouterLink>
              </div>
            </div>
          </Transition>
        </form>

        <!-- 联系与 FAQ -->
        <aside class="fb-side">
          <div class="contact-list rise" style="--delay: 50ms">
            <div v-for="c in contacts" :key="c.label" class="contact glass">
              <span class="contact-icon"><UiIcon :name="c.icon" :size="19" /></span>
              <div class="contact-text">
                <small>{{ c.label }}</small>
                <strong>{{ c.value }}</strong>
              </div>
            </div>
          </div>

          <div class="faq glass rise" style="--delay: 90ms">
            <h2>常见问题</h2>
            <details v-for="(f, i) in faqs" :key="f.q" :open="i === 0">
              <summary>{{ f.q }}<span class="faq-mark" aria-hidden="true">+</span></summary>
              <p>{{ f.a }}</p>
            </details>
          </div>
        </aside>
      </div>
    </section>
  </div>
</template>

<style scoped>
.fb-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 0.85fr);
  gap: 1.3rem;
  align-items: start;
}

.form {
  padding: 1.8rem;
}

.form-head h2 {
  margin: 0 0 0.35rem;
  color: var(--heading);
  font-size: 1.25rem;
}

.form-head p {
  margin: 0 0 1.3rem;
  color: var(--muted);
  font-size: 0.85rem;
}

.form-error {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  margin: 0 0 1rem;
  padding: 0.65rem 0.85rem;
  border-radius: 10px;
  border: 1px solid rgba(220, 38, 38, 0.35);
  background: rgba(220, 38, 38, 0.08);
  color: var(--danger);
  font-size: 0.84rem;
}

.field-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  margin-bottom: 1.05rem;
}

.field > span,
.field-head {
  color: var(--text);
  font-size: 0.85rem;
  font-weight: 500;
}

.field-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.field-head em {
  color: var(--muted);
  font-style: normal;
  font-size: 0.74rem;
  font-variant-numeric: tabular-nums;
}

.field input,
.field textarea {
  width: 100%;
  padding: 0.65rem 0.85rem;
  border-radius: 11px;
  border: 1px solid var(--line);
  background: rgba(37, 99, 235, 0.035);
  color: var(--text);
  font-size: 0.9rem;
  transition: border-color 0.15s ease, box-shadow 0.15s ease, background-color 0.15s ease;
  resize: vertical;
}

.field input::placeholder,
.field textarea::placeholder {
  color: var(--muted);
  opacity: 0.65;
}

.field input:focus,
.field textarea:focus {
  outline: none;
  border-color: var(--accent);
  background: rgba(37, 99, 235, 0.04);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}

.type-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.type-btn {
  padding: 0.42rem 0.95rem;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: rgba(37, 99, 235, 0.025);
  color: var(--muted);
  font-size: 0.82rem;
  transition: color 0.15s ease, border-color 0.15s ease, background-color 0.15s ease, transform 0.15s ease;
}

.type-btn:hover {
  color: var(--text);
  border-color: var(--line-strong);
  transform: translateY(-1px);
}

.type-btn.active {
  color: #ffffff;
  border-color: transparent;
  background: linear-gradient(120deg, var(--accent), #3b82f6);
  font-weight: 600;
  box-shadow: 0 5px 16px rgba(37, 99, 235, 0.25);
}

.stars {
  display: flex;
  align-items: center;
  gap: 0.25rem;
}

.star {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  padding: 0;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: var(--muted);
  opacity: 0.55;
  transition: color 0.12s ease, transform 0.12s ease, opacity 0.12s ease;
}

.star:hover {
  transform: scale(1.15);
  opacity: 1;
}

.star.active {
  color: var(--amber);
  opacity: 1;
  filter: drop-shadow(0 0 6px rgba(217, 119, 6, 0.5));
}

.star.active :deep(svg) {
  fill: rgba(217, 119, 6, 0.35);
}

.stars small {
  margin-left: 0.5rem;
  color: var(--muted);
  font-size: 0.78rem;
}

.submit-btn {
  width: 100%;
  margin-top: 0.2rem;
}

.submit-btn:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.form-note {
  margin: 0.75rem 0 0;
  color: var(--muted);
  font-size: 0.74rem;
  text-align: center;
  opacity: 0.8;
}

/* 成功 */
.success {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 2.4rem 0.5rem 2rem;
}

.success-icon {
  display: grid;
  place-items: center;
  width: 76px;
  height: 76px;
  margin-bottom: 1.2rem;
  border-radius: 50%;
  color: var(--accent);
  background: rgba(37, 99, 235, 0.1);
  border: 1px solid rgba(37, 99, 235, 0.4);
  box-shadow: 0 0 40px rgba(37, 99, 235, 0.25);
  animation: pulse 1.8s ease-in-out infinite;
}

.success h2 {
  margin: 0 0 0.6rem;
  color: var(--heading);
  font-size: 1.3rem;
}

.success p {
  margin: 0 0 1.5rem;
  max-width: 420px;
  color: var(--muted);
  font-size: 0.9rem;
  line-height: 1.8;
}

.success p strong {
  color: var(--accent);
  font-family: 'Consolas', 'SFMono-Regular', monospace;
  letter-spacing: 0.04em;
}

.success-actions {
  display: flex;
  gap: 0.7rem;
  flex-wrap: wrap;
  justify-content: center;
}

.swap-enter-active,
.swap-leave-active {
  transition: opacity 0.17s ease, transform 0.17s ease;
}

.swap-enter-from {
  opacity: 0;
  transform: translateY(12px);
}

.swap-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}

.err-enter-active,
.err-leave-active {
  transition: opacity 0.15s ease;
}

.err-enter-from,
.err-leave-to {
  opacity: 0;
}

/* 侧栏 */
.fb-side {
  display: flex;
  flex-direction: column;
  gap: 1.1rem;
}

.contact-list {
  display: flex;
  flex-direction: column;
  gap: 0.7rem;
}

.contact {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.85rem 1rem;
  transition: transform 0.17s ease, border-color 0.17s ease;
}

.contact:hover {
  transform: translateX(4px);
  border-color: var(--line-strong);
}

.contact-icon {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  flex: none;
  border-radius: 11px;
  color: var(--accent-2);
  background: rgba(59, 130, 246, 0.1);
  border: 1px solid rgba(59, 130, 246, 0.22);
}

.contact-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  line-height: 1.35;
}

.contact-text small {
  color: var(--muted);
  font-size: 0.72rem;
}

.contact-text strong {
  color: var(--text);
  font-size: 0.88rem;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.faq {
  padding: 1.3rem 1.3rem 0.6rem;
}

.faq h2 {
  margin: 0 0 0.6rem;
  color: var(--heading);
  font-size: 1.05rem;
}

.faq details {
  border-top: 1px solid rgba(37, 99, 235, 0.08);
  padding: 0.75rem 0;
}

.faq summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.8rem;
  list-style: none;
  cursor: pointer;
  color: var(--text);
  font-size: 0.86rem;
  font-weight: 500;
  line-height: 1.55;
}

.faq summary::-webkit-details-marker {
  display: none;
}

.faq-mark {
  flex: none;
  display: grid;
  place-items: center;
  width: 20px;
  height: 20px;
  border-radius: 6px;
  border: 1px solid var(--line);
  color: var(--accent);
  font-size: 0.85rem;
  line-height: 1;
  transition: transform 0.17s ease, background-color 0.15s ease;
}

.faq details[open] .faq-mark {
  transform: rotate(45deg);
  background: rgba(37, 99, 235, 0.1);
}

.faq details p {
  margin: 0.55rem 0 0;
  color: var(--muted);
  font-size: 0.82rem;
  line-height: 1.75;
}

@media (max-width: 920px) {
  .fb-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .form {
    padding: 1.3rem;
  }

  .field-grid {
    grid-template-columns: 1fr;
    gap: 0;
  }
}
</style>
