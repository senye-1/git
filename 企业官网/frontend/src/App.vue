<script setup>
import { RouterLink, RouterView } from 'vue-router'
import UiIcon from './components/UiIcon.vue'

const navItems = [
  { to: '/', label: '首页' },
  { to: '/products', label: '产品' },
  { to: '/parts', label: '零件' },
  { to: '/control', label: '控制' },
  { to: '/feedback', label: '意见反馈' },
]
</script>

<template>
  <div class="site">
    <div class="ambient ambient-a" aria-hidden="true"></div>
    <div class="ambient ambient-b" aria-hidden="true"></div>

    <header class="site-header">
      <div class="container header-inner">
        <RouterLink to="/" class="brand" aria-label="育苗智眼 首页">
          <span class="brand-logo">
            <UiIcon name="leaf" :size="22" />
          </span>
          <span class="brand-text">
            <strong>育苗智眼</strong>
            <small>AI 多模态育苗生长监测与分析平台</small>
          </span>
        </RouterLink>

        <nav class="site-nav" aria-label="主导航">
          <RouterLink
            v-for="item in navItems"
            :key="item.to"
            :to="item.to"
            class="nav-link"
            :class="{ 'nav-cta': item.to === '/feedback' }"
          >
            {{ item.label }}
          </RouterLink>
        </nav>

        <div class="header-status">
          <span class="dot"></span>
          <span>系统在线</span>
        </div>
      </div>
    </header>

    <main class="site-main">
      <RouterView v-slot="{ Component }">
        <Transition name="page" mode="out-in">
          <component :is="Component" />
        </Transition>
      </RouterView>
    </main>

    <footer class="site-footer">
      <div class="container footer-inner">
        <div class="footer-brand">
          <span class="brand-logo sm">
            <UiIcon name="leaf" :size="15" />
          </span>
          <span>育苗智眼 · AI 多模态育苗生长监测与分析平台</span>
        </div>
        <p class="footer-note">前端演示界面 · 数据为样例展示</p>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.site {
  position: relative;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  overflow-x: clip;
}

.ambient {
  position: fixed;
  z-index: 0;
  border-radius: 50%;
  filter: blur(90px);
  opacity: 0.5;
  pointer-events: none;
}

.ambient-a {
  width: 460px;
  height: 460px;
  top: -160px;
  right: -120px;
  background: radial-gradient(circle, rgba(37, 99, 235, 0.35), transparent 70%);
  animation: drift 9.6s ease-in-out infinite;
}

.ambient-b {
  width: 420px;
  height: 420px;
  bottom: -180px;
  left: -140px;
  background: radial-gradient(circle, rgba(59, 130, 246, 0.3), transparent 70%);
  animation: drift 12s ease-in-out infinite reverse;
}

.site-header {
  position: sticky;
  top: 0;
  z-index: 30;
  background: rgba(255, 255, 255, 0.88);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  border-bottom: 1px solid var(--line);
}

.site-header::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: -1px;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(37, 99, 235, 0.55), transparent);
  opacity: 0.7;
}

.header-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1.5rem;
  height: 74px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  min-width: 0;
}

.brand-logo {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  flex: none;
  border-radius: 12px;
  color: #ffffff;
  background: linear-gradient(135deg, var(--accent) 0%, var(--accent-2) 100%);
  box-shadow: 0 0 24px rgba(37, 99, 235, 0.35);
  position: relative;
}

.brand-logo::after {
  content: '';
  position: absolute;
  inset: -4px;
  border-radius: 15px;
  border: 1px solid rgba(37, 99, 235, 0.35);
  animation: pulse 1.92s ease-in-out infinite;
}

.brand-logo.sm {
  width: 26px;
  height: 26px;
  border-radius: 8px;
  box-shadow: none;
}

.brand-logo.sm::after {
  display: none;
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
  min-width: 0;
}

.brand-text strong {
  font-size: 1.05rem;
  color: var(--heading);
  letter-spacing: 0.06em;
}

.brand-text small {
  font-size: 0.68rem;
  color: var(--muted);
  letter-spacing: 0.06em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.site-nav {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.3rem;
  border-radius: 14px;
  border: 1px solid var(--line);
  background: rgba(37, 99, 235, 0.025);
}

.nav-link {
  position: relative;
  padding: 0.48rem 1.05rem;
  border-radius: 10px;
  color: var(--muted);
  font-size: 0.94rem;
  font-weight: 500;
  letter-spacing: 0.04em;
  transition: color 0.15s ease, background-color 0.15s ease, box-shadow 0.15s ease;
  white-space: nowrap;
}

.nav-link:hover {
  color: var(--text);
  background: rgba(37, 99, 235, 0.05);
}

.nav-link.router-link-exact-active {
  color: #ffffff;
  background: linear-gradient(120deg, var(--accent) 0%, #3b82f6 100%);
  box-shadow: 0 6px 20px rgba(37, 99, 235, 0.32);
  font-weight: 600;
}

.nav-cta.router-link-exact-active {
  background: linear-gradient(120deg, #1d4ed8 0%, #3b82f6 100%);
  box-shadow: 0 6px 20px rgba(37, 99, 235, 0.28);
  color: #ffffff;
}

.header-status {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.35rem 0.8rem;
  border-radius: 999px;
  border: 1px solid var(--line);
  color: var(--muted);
  font-size: 0.8rem;
  white-space: nowrap;
}

.site-main {
  position: relative;
  z-index: 1;
  flex: 1;
}

.site-footer {
  position: relative;
  z-index: 1;
  border-top: 1px solid var(--line);
  background: rgba(255, 255, 255, 0.72);
  padding: 1.5rem 0;
}

.footer-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  color: var(--muted);
  font-size: 0.83rem;
}

.footer-brand {
  display: flex;
  align-items: center;
  gap: 0.55rem;
}

.footer-note {
  margin: 0;
  opacity: 0.75;
  letter-spacing: 0.04em;
}

@media (max-width: 1080px) {
  .header-status {
    display: none;
  }
}

@media (max-width: 900px) {
  .header-inner {
    height: auto;
    flex-direction: column;
    align-items: stretch;
    padding: 0.8rem 0;
    gap: 0.7rem;
  }

  .site-nav {
    overflow-x: auto;
    justify-content: space-between;
  }

  .nav-link {
    padding: 0.45rem 0.8rem;
    font-size: 0.88rem;
  }
}
</style>
