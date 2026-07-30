import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      redirect: '/dashboard',
    },
    {
      path: '/dashboard',
      name: 'Dashboard',
      component: () => import('../views/Dashboard.vue'),
      meta: { title: '实验总览' },
    },
    {
      path: '/viewer3d',
      name: 'Viewer3D',
      component: () => import('../views/Viewer3D.vue'),
      meta: { title: '3D分割结果查看器' },
    },
    {
      path: '/sample-test',
      name: 'SampleTest',
      component: () => import('../views/SampleTest.vue'),
      meta: { title: '在线推理' },
    },
    {
      path: '/ablation',
      name: 'Ablation',
      component: () => import('../views/Ablation.vue'),
      meta: { title: '消融实验对比' },
    },
    {
      path: '/comparison',
      name: 'Comparison',
      component: () => import('../views/Comparison.vue'),
      meta: { title: '主流模型对比' },
    },
    {
      path: '/distribution',
      name: 'Distribution',
      component: () => import('../views/Distribution.vue'),
      meta: { title: '指标分布分析' },
    },
    {
      path: '/inference',
      name: 'InferenceAnalysis',
      component: () => import('../views/InferenceAnalysis.vue'),
      meta: { title: '推理效率分析' },
    },
    {
      path: '/export',
      name: 'ReportExport',
      component: () => import('../views/ReportExport.vue'),
      meta: { title: '报告导出' },
    },
    {
      path: '/showcase',
      name: 'ComponentShowcase',
      component: () => import('../views/ComponentShowcase.vue'),
      meta: { title: 'UI 实验室' },
    },
    // 404 兜底：未匹配路由统一回到 Dashboard
    {
      path: '/:pathMatch(.*)*',
      name: 'NotFound',
      redirect: '/dashboard',
    },
  ],
  // 滚动行为：切页回到顶部；浏览器前进/后退保留滚动位置
  scrollBehavior(to, _from, savedPosition) {
    if (savedPosition) return savedPosition
    // 锚点跳转
    if (to.hash) return { el: to.hash, behavior: 'smooth' }
    return { top: 0, behavior: 'smooth' }
  },
})

// 路由切换时同步 document.title + 滚动条重置
const BASE_TITLE = 'Lite-Mamba 脑肿瘤分割平台'
router.afterEach((to) => {
  const pageTitle = to.meta?.title as string | undefined
  document.title = pageTitle ? `${pageTitle} · ${BASE_TITLE}` : BASE_TITLE
})

// 路由级错误：动态 import 失败（如网络抖动）时提示用户
router.onError((err) => {
  console.error('[router error]', err)
  // 延迟导入 ElMessage 避免 SSR 时序问题
  import('element-plus').then(({ ElMessage }) => {
    ElMessage.error({
      message: '页面加载失败，请检查网络后刷新',
      duration: 5000,
    })
  })
})

export default router
