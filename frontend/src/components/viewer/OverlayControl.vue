<template>
  <div class="overlay-control">
    <div class="control-row">
      <span class="control-label">预测叠加</span>
      <el-switch
        :modelValue="showPrediction"
        @update:modelValue="emit('update:showPrediction', $event)"
        size="small"
      />
    </div>
    <div class="control-row">
      <span class="control-label">透明度</span>
      <el-slider
        :modelValue="modelValue"
        @update:modelValue="emit('update:modelValue', $event)"
        :min="0"
        :max="1"
        :step="0.05"
        size="small"
        class="opacity-slider"
      />
      <span class="opacity-value">{{ Math.round(modelValue * 100) }}%</span>
    </div>
    <div class="control-row">
      <span class="control-label">MRI模态</span>
      <el-select
        :modelValue="modality"
        @update:modelValue="emit('update:modality', $event as string)"
        size="small"
        style="width: 140px"
      >
        <el-option label="T1原生" value="t1n" />
        <el-option label="T1对比增强" value="t1c" />
        <el-option label="T2 FLAIR" value="t2f" />
        <el-option label="T2加权" value="t2w" />
      </el-select>
    </div>
    <div class="legend">
      <span class="legend-title">图例：</span>
      <span class="legend-item"><span class="dot dot-ncr" />NCR/NET</span>
      <span class="legend-item"><span class="dot dot-edema" />Edema</span>
      <span class="legend-item"><span class="dot dot-et" />ET</span>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  modelValue: number
  showPrediction: boolean
  modality: string
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', val: number): void
  (e: 'update:showPrediction', val: boolean): void
  (e: 'update:modality', val: string): void
}>()
</script>

<style scoped>
.overlay-control {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 10px 16px;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  flex-wrap: wrap;
}

.control-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.control-label {
  font-size: 13px;
  color: #606266;
  white-space: nowrap;
}

.opacity-slider {
  width: 160px;
}

.opacity-value {
  font-size: 12px;
  color: #909399;
  font-family: monospace;
  min-width: 36px;
}

.legend {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  color: #606266;
  margin-left: auto;
}

.legend-title {
  color: #909399;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 4px;
  white-space: nowrap;
}

.dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 2px;
}

.dot-ncr {
  background: #e74c3c;
}

.dot-edema {
  background: #2ecc71;
}

.dot-et {
  background: #3498db;
}
</style>
