import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView,
      meta: { title: '首页' },
    },
    {
      path: '/products',
      name: 'products',
      component: () => import('../views/ProductsView.vue'),
      meta: { title: '产品' },
    },
    {
      path: '/parts',
      name: 'parts',
      component: () => import('../views/PartsView.vue'),
      meta: { title: '零件' },
    },
    {
      path: '/control',
      name: 'control',
      component: () => import('../views/ControlView.vue'),
      meta: { title: '控制' },
    },
    {
      path: '/feedback',
      name: 'feedback',
      component: () => import('../views/FeedbackView.vue'),
      meta: { title: '意见反馈' },
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
  scrollBehavior() {
    return { top: 0 }
  },
})

router.afterEach((to) => {
  document.title = to.meta.title
    ? `${to.meta.title} · 育苗智眼`
    : '育苗智眼 · AI 多模态育苗生长监测与分析平台'
})

export default router
