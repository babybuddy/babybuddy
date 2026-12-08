<script setup lang="ts">
import ChartTooltip from "./ChartTooltip.vue";
import type { Segment } from "../../lib/activityCharts";
defineProps<{
  title: string;
  subtitle: string;
  active?: Segment | null;
  language: string;
  timeZone: string;
  t: (key: string) => string;
}>();
defineEmits<{ clear: [] }>();
</script>
<template>
  <section
    class="routine-chart"
    @mouseleave="$emit('clear')"
    @keydown.esc="$emit('clear')"
  >
    <header class="chart-heading">
      <h2>{{ title }}</h2>
      <p>{{ subtitle }}</p>
      <slot name="actions" />
    </header>
    <slot />
    <ChartTooltip
      v-if="active"
      :segment="active"
      :language="language"
      :time-zone="timeZone"
      :t="t"
    />
  </section>
</template>
