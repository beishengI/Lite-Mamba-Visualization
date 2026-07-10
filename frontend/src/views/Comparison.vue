<template>
  <div class="comparison">
    <h2 class="page-title">主流模型对比视图</h2>
    <p class="page-desc">对比不同模型的 Dice / HD95 / 复杂度和推理效率</p>

    <div v-loading="store.loading" class="content-area">
      <!-- 实验选择器 -->
      <el-card class="section-card" shadow="never">
        <template #header>
          <span class="card-title">选择对比实验</span>
        </template>
        <ExperimentSelector />
      </el-card>

      <!-- 散点图 -->
      <el-card class="section-card" shadow="never">
        <template #header>
          <div class="card-header-row">
            <span class="card-title">散点分析</span>
            <div class="axis-selectors">
              <el-select
                v-model="scatterX"
                size="small"
                style="width: 130px; margin-right: 8px"
                @change="loadScatter"
              >
                <el-option label="Dice Avg" value="dice_avg" />
                <el-option label="HD95 Avg" value="hd95_avg" />
                <el-option label="Params(M)" value="params_m" />
                <el-option label="FLOPs(G)" value="flops_g" />
                <el-option label="Time(s)" value="inference_time_s" />
                <el-option label="FPS" value="fps" />
              </el-select>
              <span class="axis-label">vs</span>
              <el-select
                v-model="scatterY"
                size="small"
                style="width: 130px; margin-left: 8px"
                @change="loadScatter"
              >
                <el-option label="Dice Avg" value="dice_avg" />
                <el-option label="HD95 Avg" value="hd95_avg" />
                <el-option label="Params(M)" value="params_m" />
                <el-option label="FLOPs(G)" value="flops_g" />
                <el-option label="Time(s)" value="inference_time_s" />
                <el-option label="FPS" value="fps" />
              </el-select>
            </div>
          </div>
        </template>
        <ScatterPlot
          :data="scatterData"
          :x-label="axisLabel(scatterX)"
          :y-label="axisLabel(scatterY)"
        />
      </el-card>

      <!-- 雷达图 -->
      <el-card class="section-card" shadow="never">
        <template #header>
          <span class="card-title">多维度能力对比</span>
        </template>
        <RadarChart :data="radarData" />
      </el-card>

      <!-- 模型对比表格 -->
      <el-card class="section-card" shadow="never">
        <template #header>
          <span class="card-title">全量数据对比表</span>
        </template>
        <MetricsTable
          :experiments="store.selectedExperiments"
          :loading="store.loading"
        />
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from "vue";
import { useExperimentStore } from "../stores/experiment";
import ExperimentSelector from "../components/common/ExperimentSelector.vue";
import ScatterPlot from "../components/charts/ScatterPlot.vue";
import RadarChart from "../components/charts/RadarChart.vue";
import MetricsTable from "../components/charts/MetricsTable.vue";
import { fetchScatterData, fetchRadarData } from "../api/experiments";
import type { ScatterPoint, RadarData } from "../types";

const store = useExperimentStore();

const scatterX = ref("dice_avg");
const scatterY = ref("params_m");
const scatterData = ref<ScatterPoint[]>([]);
const radarData = ref<RadarData[]>([]);

const AXIS_LABELS: Record<string, string> = {
  dice_avg: "Dice Avg",
  hd95_avg: "HD95 Avg",
  params_m: "Params(M)",
  flops_g: "FLOPs(G)",
  inference_time_s: "Time(s)",
  fps: "FPS",
};

function axisLabel(val: string): string {
  return AXIS_LABELS[val] || val;
}

async function loadScatter() {
  try {
    scatterData.value = await fetchScatterData(scatterX.value, scatterY.value);
  } catch (e) {
    console.error("加载散点数据失败:", e);
  }
}

async function loadRadar(ids: string[]) {
  if (ids.length === 0) {
    radarData.value = [];
    return;
  }
  try {
    radarData.value = await fetchRadarData(ids);
  } catch (e) {
    console.error("加载雷达数据失败:", e);
  }
}

// 监听实验选择变化
watch(
  () => store.selectedIds,
  (ids) => {
    loadRadar(ids);
  },
);

onMounted(async () => {
  await store.loadExperiments();
  await loadScatter();
  if (store.selectedIds.length > 0) {
    await loadRadar(store.selectedIds);
  }
});
</script>

<style scoped>
.comparison {
  padding: 0 4px;
}
.page-title {
  font-size: 22px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}
.page-desc {
  font-size: 14px;
  color: #909399;
  margin-bottom: 20px;
}
.section-card {
  margin-bottom: 20px;
  border-radius: 8px;
}
.card-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}
.card-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
}
.axis-selectors {
  display: flex;
  align-items: center;
}
.axis-label {
  font-size: 13px;
  color: #909399;
}
</style>
