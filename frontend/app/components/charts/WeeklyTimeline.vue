<script setup lang="ts">
import { computed, ref } from "vue";
import ChartFrame from "./ChartFrame.vue";
import ChartLegend from "./ChartLegend.vue";
import DateNavigation from "./DateNavigation.vue";
import TimelinePlot from "./TimelinePlot.vue";
import type {
  ChartCategory,
  DayModel,
  Segment,
} from "../../lib/activityCharts";
const props = defineProps<{
  days: DayModel[];
  selectedDay: string;
  categories: ChartCategory[];
  language: string;
  timeZone: string;
  t: (key: string) => string;
}>();
defineEmits<{ change: [day: string] }>();
const active = ref<Segment | null>(null);
const rows = computed(() =>
  props.days.map((day) => ({
    key: day.day,
    label: new Intl.DateTimeFormat(props.language, {
      timeZone: "UTC",
      weekday: "short",
      day: "2-digit",
      month: "2-digit",
    }).format(new Date(`${day.day}T12:00:00Z`)),
    segments: day.segments,
    ticks: day.duration !== props.days[0]!.duration ? day.ticks : undefined,
    lanes: Math.max(1, ...day.segments.map((segment) => segment.lane + 1)),
  })),
);
</script>
<template>
  <ChartFrame
    :title="t('Weekly timeline')"
    :subtitle="t('Discover patterns across the week')"
    :active="active"
    :language="language"
    :time-zone="timeZone"
    :t="t"
    @clear="active = null"
  >
    <template #actions
      ><DateNavigation
        :day="selectedDay"
        :language="language"
        :t="t"
        @change="$emit('change', $event)"
    /></template>
    <TimelinePlot
      v-if="days.length"
      :rows="rows"
      :ticks="days[0]!.ticks"
      :categories="categories"
      :language="language"
      :time-zone="timeZone"
      @select="active = $event"
    />
    <ChartLegend :categories="categories" />
  </ChartFrame>
</template>
