<script setup lang="ts">
import { computed, ref } from "vue";
import ChartFrame from "./ChartFrame.vue";
import ChartLegend from "./ChartLegend.vue";
import TimelinePlot from "./TimelinePlot.vue";
import {
  dailyRows,
  type ChartCategory,
  type DayModel,
  type Segment,
} from "../../lib/activityCharts";
const props = defineProps<{
  day: DayModel;
  categories: ChartCategory[];
  language: string;
  timeZone: string;
  t: (key: string) => string;
}>();
const active = ref<Segment | null>(null);
const rows = computed(() => dailyRows(props.day, props.categories));
</script>
<template>
  <ChartFrame
    :title="t('Daily timeline')"
    :subtitle="t('Intervals and moments throughout the day')"
    :active="active"
    :language="language"
    :time-zone="timeZone"
    :t="t"
    @clear="active = null"
  >
    <TimelinePlot
      :rows="rows"
      :ticks="day.ticks"
      :categories="categories"
      :language="language"
      :time-zone="timeZone"
      @select="active = $event"
    />
    <ChartLegend :categories="categories" />
  </ChartFrame>
</template>
