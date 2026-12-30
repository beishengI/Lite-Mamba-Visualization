import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        // 后端运行在 8200（8000/8001 留给 AI 模型服务隧道）
        target: 'http://localhost:8200',
        changeOrigin: true,
        // 支持 /api/ai/asr/stream 的 WebSocket 实时语音转写
        ws: true,
      },
    },
  },
  build: {
    // 资源分类目录
    assetsDir: 'assets',
    // 生成静态资源文件名包含 hash（浏览器可永久缓存）
    rollupOptions: {
      output: {
        // 入口分块（按依赖大小手动分包）—— 关键性能优化
        // 用函数形式避免 Rollup 类型推断问题
        manualChunks(id: string): string | undefined {
          if (!id.includes('node_modules')) return undefined
          if (id.includes('echarts') || id.includes('vue-echarts')) return 'vendor-echarts'
          if (id.includes('element-plus') || id.includes('@element-plus')) return 'vendor-element'
          if (id.includes('vue') || id.includes('pinia') || id.includes('vue-router')) return 'vendor-vue'
          if (id.includes('axios')) return 'vendor-axios'
          if (id.includes('three')) return 'vendor-three'
          return undefined
        },
        // 入口文件命名
        entryFileNames: 'assets/[name]-[hash].js',
        chunkFileNames: 'assets/[name]-[hash].js',
        assetFileNames: 'assets/[name]-[hash].[ext]',
      },
    },
    // 拆分阈值：超过 500KB 警告，提示手动分包
    chunkSizeWarningLimit: 600,
    // 启用 CSS 代码分割
    cssCodeSplit: true,
    // 目标浏览器
    target: 'es2020',
  },
  // Vite 自带的依赖预构建：把大依赖预打包成 ESM
  optimizeDeps: {
    include: [
      'vue',
      'vue-router',
      'pinia',
      'element-plus',
      'echarts',
      'vue-echarts',
      'axios',
      'three',
    ],
  },
})
