<template>
  <div class="app-container">
    <!-- 顶部导航栏 -->
    <el-header class="app-header">
      <div class="header-left">
        <div class="logo-area">
          <img src="./assets/logo.png" alt="湖北医药学院" class="app-logo" />
          <span class="app-title">脑肿瘤智能分割诊断平台</span>
        </div>
      </div>
      <div class="header-center">
        <el-menu
          :default-active="route.path"
          mode="horizontal"
          router
          class="nav-menu"
        >
          <el-menu-item index="/dashboard">
            <el-icon><DataBoard /></el-icon>
            实验总览
          </el-menu-item>
          <el-menu-item index="/viewer3d">
            <el-icon><View /></el-icon>
            3D查看器
          </el-menu-item>
          <el-menu-item index="/sample-test">
            <el-icon><Cpu /></el-icon>
            在线推理
          </el-menu-item>
          <el-menu-item index="/ablation">
            <el-icon><Histogram /></el-icon>
            消融实验
          </el-menu-item>
          <el-menu-item index="/comparison">
            <el-icon><TrendCharts /></el-icon>
            模型对比
          </el-menu-item>
          <el-menu-item index="/distribution">
            <el-icon><DataAnalysis /></el-icon>
            分布分析
          </el-menu-item>
          <el-menu-item index="/inference">
            <el-icon><Odometer /></el-icon>
            推理效率
          </el-menu-item>
          <el-menu-item index="/export">
            <el-icon><Download /></el-icon>
            导出
          </el-menu-item>
        </el-menu>
      </div>
      <div class="header-right">
        <el-tag type="info" effect="plain" size="small">v1.0</el-tag>
      </div>
    </el-header>

    <!-- 主内容区 -->
    <el-main class="app-main">
      <router-view />
    </el-main>

    <!-- 底部 -->
    <el-footer class="app-footer">
      <span>湖北医药学院 | Lite-Mamba: Lightweight Mamba for Multimodal MRI Brain Tumor Segmentation &copy; 2026</span>
    </el-footer>
  </div>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'

const route = useRoute()
</script>

<style scoped>
.app-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: var(--med-bg-page);
}

.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 60px !important;
  padding: 0 16px;
  background: #fff;
  border-bottom: 3px solid var(--med-primary);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}

.header-left {
  display: flex;
  align-items: center;
  min-width: 280px;
}

.logo-area {
  display: flex;
  align-items: center;
  gap: 8px;
}

.app-logo {
  height: 36px;
  object-fit: contain;
  margin-right: 8px;
}

.app-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  white-space: nowrap;
}

.header-center {
  flex: 1;
  display: flex;
  justify-content: center;
}

.nav-menu {
  border-bottom: none !important;
}

.nav-menu .el-menu-item {
  font-size: 13px;
  padding: 0 14px;
}

.header-right {
  min-width: 60px;
  display: flex;
  justify-content: flex-end;
}

.app-main {
  flex: 1;
  padding: 16px 20px;
  overflow-y: auto;
}

.app-footer {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 36px !important;
  font-size: 12px;
  color: #909399;
  background: #fff;
  border-top: 1px solid #e4e7ed;
}
</style>
