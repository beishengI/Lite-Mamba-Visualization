<template>
  <div class="experiment-selector">
    <el-select
      v-model="store.selectedIds"
      multiple
      collapse-tags
      collapse-tags-tooltip
      placeholder="选择对比实验..."
      style="width: 100%"
      clearable
    >
      <template #header>
        <div class="select-header">
          <el-checkbox
            :indeterminate="isIndeterminate"
            :model-value="isAllSelected"
            @change="handleSelectAll"
          >
            {{ isAllSelected ? "取消全选" : "全选" }}
          </el-checkbox>
          <span class="select-count"
            >已选 {{ store.selectedIds.length }} 项</span
          >
        </div>
      </template>

      <el-option-group
        v-for="(exps, group) in store.groupedExperiments"
        :key="group"
        :label="groupLabel(group)"
      >
        <el-option
          v-for="exp in exps"
          :key="exp.exp_id"
          :label="`${exp.exp_id} - ${exp.model_name}`"
          :value="exp.exp_id"
        />
      </el-option-group>
    </el-select>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { useExperimentStore } from "../../stores/experiment";

const GROUP_LABELS: Record<string, string> = {
  baseline: "基线模型",
  width: "宽度消融",
  ablation: "模块消融",
  comparison: "SOTA对比",
  final: "最终模型",
};

const store = useExperimentStore();

const isAllSelected = computed(
  () =>
    store.experiments.length > 0 &&
    store.selectedIds.length === store.experiments.length,
);

const isIndeterminate = computed(
  () =>
    store.selectedIds.length > 0 &&
    store.selectedIds.length < store.experiments.length,
);

function handleSelectAll(val: boolean) {
  if (val) {
    store.selectAll();
  } else {
    store.clearSelection();
  }
}

function groupLabel(group: string): string {
  return GROUP_LABELS[group] || group;
}
</script>

<style scoped>
.experiment-selector {
  margin-bottom: 16px;
}

.select-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 12px 8px;
  border-bottom: 1px solid #ebeef5;
}

.select-count {
  font-size: 12px;
  color: #909399;
}
</style>
