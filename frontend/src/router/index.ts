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
  ],
})

export default router
