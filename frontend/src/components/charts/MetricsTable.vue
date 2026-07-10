<template>
  <div class="metrics-table-wrapper">
    <el-table
      :data="sortedData"
      border
      stripe
      style="width: 100%"
      v-loading="loading"
      size="small"
      @sort-change="handleSortChange"
      :default-sort="{ prop: 'exp_id', order: 'ascending' }"
      max-height="600"
    >
      <!-- 基本信息列 -->
      <el-table-column
        prop="exp_id"
        label="实验编号"
        width="100"
        sortable="custom"
        fixed
      />
      <el-table-column
        prop="model_name"
        label="模型名称"
        min-width="160"
        sortable="custom"
      />
      <el-table-column
        prop="exp_group"
        label="分组"
        width="100"
        sortable="custom"
      />

      <!-- Dice 列 -->
      <el-table-column label="Dice" align="center" header-align="center">
        <el-table-column
          prop="dice_tc"
          label="TC"
          width="90"
          sortable="custom"
          :formatter="fmtNum"
          :cell-class-name="cellClass('dice_tc', 'higher')"
        />
        <el-table-column
          prop="dice_wt"
          label="WT"
          width="90"
          sortable="custom"
          :formatter="fmtNum"
          :cell-class-name="cellClass('dice_wt', 'higher')"
        />
        <el-table-column
          prop="dice_et"
          label="ET"
          width="90"
          sortable="custom"
          :formatter="fmtNum"
          :cell-class-name="cellClass('dice_et', 'higher')"
        />
        <el-table-column
          prop="dice_avg"
          label="Avg"
          width="90"
          sortable="custom"
          :formatter="fmtNum"
          :cell-class-name="cellClass('dice_avg', 'higher')"
        />
      </el-table-column>

      <!-- HD95 列 -->
      <el-table-column label="HD95" align="center" header-align="center">
        <el-table-column
          prop="hd95_tc"
          label="TC"
          width="90"
          sortable="custom"
          :formatter="fmtNum"
          :cell-class-name="cellClass('hd95_tc', 'lower')"
        />
        <el-table-column
          prop="hd95_wt"
          label="WT"
          width="90"
          sortable="custom"
          :formatter="fmtNum"
          :cell-class-name="cellClass('hd95_wt', 'lower')"
        />
        <el-table-column
          prop="hd95_et"
          label="ET"
          width="90"
          sortable="custom"
          :formatter="fmtNum"
          :cell-class-name="cellClass('hd95_et', 'lower')"
        />
        <el-table-column
          prop="hd95_avg"
          label="Avg"
          width="90"
          sortable="custom"
          :formatter="fmtNum"
          :cell-class-name="cellClass('hd95_avg', 'lower')"
        />
      </el-table-column>

      <!-- 复杂度列 -->
      <el-table-column label="复杂度" align="center" header-align="center">
        <el-table-column
          prop="params_m"
          label="Params(M)"
          width="100"
          sortable="custom"
          :formatter="fmtNum"
          :cell-class-name="cellClass('params_m', 'lower')"
        />
        <el-table-column
          prop="flops_g"
          label="FLOPs(G)"
          width="100"
          sortable="custom"
          :formatter="fmtNum"
          :cell-class-name="cellClass('flops_g', 'lower')"
        />
      </el-table-column>

      <!-- 推理效率列 -->
      <el-table-column label="推理效率" align="center" header-align="center">
        <el-table-column
          prop="inference_time_s"
          label="Time(s)"
          width="90"
          sortable="custom"
          :formatter="fmtNum"
          :cell-class-name="cellClass('inference_time_s', 'lower')"
        />
        <el-table-column
          prop="fps"
          label="FPS"
          width="80"
          sortable="custom"
          :formatter="fmtNum"
          :cell-class-name="cellClass('fps', 'higher')"
        />
        <el-table-column
          prop="gpu_memory_gb"
          label="Mem(GB)"
          width="95"
          sortable="custom"
          :formatter="fmtNum"
          :cell-class-name="cellClass('gpu_memory_gb', 'lower')"
        />
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import type { ExperimentWithMetric } from "../../types";

const props = defineProps<{
  experiments: ExperimentWithMetric[];
  loading: boolean;
}>();

interface SortInfo {
  prop: string | null;
  order: "ascending" | "descending" | null;
}

const sortInfo = ref<SortInfo>({ prop: "exp_id", order: "ascending" });

function handleSortChange(info: SortInfo) {
  sortInfo.value = info;
}

const flattenedExperiments = computed(() => {
  return props.experiments.map(exp => {
    if (!exp.metric) return exp
    const { metric, ...rest } = exp
    return { ...rest, ...metric }
  })
})

const sortedData = computed(() => {
  const { prop, order } = sortInfo.value;
  if (!prop || !order) return flattenedExperiments.value;

  const data = [...flattenedExperiments.value];
  data.sort((a, b) => {
    const aVal = getNestedValue(a, prop);
    const bVal = getNestedValue(b, prop);
    if (aVal == null || bVal == null) return 0;
    return order === "ascending" ? aVal - bVal : bVal - aVal;
  });
  return data;
});

function getNestedValue(obj: any, path: string): number {
  const val = obj[path];
  return typeof val === "number" ? val : 0;
}

type BetterDirection = "higher" | "lower";

function fmtNum(_row: any, _col: any, val: number): string {
  if (val == null || typeof val !== "number") return "-";
  return val.toFixed(4);
}

// Compute best values for each metric column
const bestValues = computed(() => {
  const keys: { key: string; direction: BetterDirection }[] = [
    { key: "dice_tc", direction: "higher" },
    { key: "dice_wt", direction: "higher" },
    { key: "dice_et", direction: "higher" },
    { key: "dice_avg", direction: "higher" },
    { key: "hd95_tc", direction: "lower" },
    { key: "hd95_wt", direction: "lower" },
    { key: "hd95_et", direction: "lower" },
    { key: "hd95_avg", direction: "lower" },
    { key: "params_m", direction: "lower" },
    { key: "flops_g", direction: "lower" },
    { key: "inference_time_s", direction: "lower" },
    { key: "fps", direction: "higher" },
    { key: "gpu_memory_gb", direction: "lower" },
  ];

  const result: Record<string, number> = {};
  for (const { key, direction } of keys) {
    const vals = flattenedExperiments.value
      .map((e: any) => e[key])
      .filter((v): v is number => typeof v === "number");
    if (vals.length === 0) {
      result[key] = NaN;
    } else {
      result[key] =
        direction === "higher" ? Math.max(...vals) : Math.min(...vals);
    }
  }
  return result;
});

function cellClass(prop: string, _direction: BetterDirection) {
  return (data: {
    row: any;
    column: any;
    rowIndex: number;
  }) => {
    const val = data.row[prop];
    const best = bestValues.value[prop];
    if (val == null || isNaN(best)) return "";
    return val === best ? "best-cell" : "";
  };
}
</script>

<style scoped>
.metrics-table-wrapper {
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
}

:deep(.best-cell) {
  background-color: #f0f9eb !important;
  color: #67c23a !important;
  font-weight: 600;
}
</style>
