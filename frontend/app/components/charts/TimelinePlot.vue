<script setup lang="ts">
import { computed } from "vue";
import {
  formatDuration,
  formatInstant,
  type ChartCategory,
  type DayModel,
  type Segment,
  type TimelineRow,
} from "../../lib/activityCharts";
const props = defineProps<{
  rows: TimelineRow[];
  ticks: DayModel["ticks"];
  categories: ChartCategory[];
  language: string;
  timeZone: string;
}>();
defineEmits<{ select: [segment: Segment | null] }>();
const layout = computed(() => {
  let y = 42;
  return props.rows.map((row) => {
    const current = {
      ...row,
      y,
      height: row.lanes * 20 + 20 + (row.ticks ? 18 : 0),
    };
    y += current.height;
    return current;
  });
});
const height = computed(
  () => 50 + layout.value.reduce((sum, row) => sum + row.height, 0),
);
const colors = computed(
  () =>
    new Map(
      props.categories.map((category) => [category.kind, category.color]),
    ),
);
</script>
<template>
  <div class="timeline-scroll">
    <svg
      class="timeline-plot"
      :viewBox="`0 0 900 ${height}`"
      :style="{ minHeight: height + 'px' }"
    >
      <g v-for="tick in ticks" :key="tick.at" class="chart-axis">
        <line
          :x1="144 + tick.at * 730"
          :x2="144 + tick.at * 730"
          y1="32"
          :y2="height - 8"
        />
        <text :x="144 + tick.at * 730" y="20" text-anchor="middle">
          {{ tick.label }}
        </text>
      </g>
      <g v-for="row in layout" :key="row.key">
        <text x="10" :y="row.y + 19" class="chart-row-label">
          <title>{{ row.label }}</title>
          {{ row.label.length > 20 ? row.label.slice(0, 19) + "…" : row.label }}
        </text>
        <rect
          x="144"
          :y="row.y + 4"
          width="730"
          :height="row.height - 8"
          rx="5"
          class="chart-track"
        />
        <text
          v-for="tick in row.ticks"
          :key="tick.at"
          class="row-clock-tick"
          :x="144 + tick.at * 730"
          :y="row.y + row.height - 8"
          text-anchor="middle"
        >
          {{ tick.label }}
        </text>
        <g
          v-for="segment in row.segments"
          :key="segment.activity.id"
          role="button"
          tabindex="0"
          class="chart-mark"
          :data-activity="segment.activity.id"
          :aria-label="`${segment.activity.label}, ${formatInstant(segment.activity.start_at!, language, timeZone)}, ${formatDuration(segment.totalDuration, language)}`"
          @mouseenter="$emit('select', segment)"
          @focus="$emit('select', segment)"
          @click="$emit('select', segment)"
          @keydown.enter.prevent="$emit('select', segment)"
          @keydown.space.prevent="$emit('select', segment)"
          @blur="$emit('select', null)"
        >
          <circle
            v-if="segment.activity.point"
            :cx="144 + segment.from * 730"
            :cy="row.y + 14 + segment.lane * 20"
            r="5"
            :fill="colors.get(segment.activity.kind)"
          />
          <rect
            v-else
            :x="144 + segment.from * 730"
            :y="row.y + 9 + segment.lane * 20"
            :width="Math.max(3, (segment.to - segment.from) * 730)"
            height="10"
            rx="4"
            :fill="colors.get(segment.activity.kind)"
            :class="{ 'ongoing-mark': segment.activity.ongoing }"
          />
        </g>
      </g>
    </svg>
  </div>
</template>
