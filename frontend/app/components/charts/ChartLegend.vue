<script setup lang="ts">
import ActivityIcon from "../ActivityIcon.vue";
import type { ChartCategory } from "../../lib/activityCharts";
defineProps<{ categories: ChartCategory[] }>();
</script>
<template>
  <ul class="chart-legend">
    <li v-for="category in categories" :key="category.kind">
      <span
        class="legend-swatch"
        :style="{ background: category.color }"
      /><ActivityIcon
        v-if="category.kind === 'changes'"
        kind="changes"
        :size="16"
      />{{ category.label }}
    </li>
  </ul>
</template>
