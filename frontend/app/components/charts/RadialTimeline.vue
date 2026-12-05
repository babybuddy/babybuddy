<script setup lang="ts">
import { computed, ref } from "vue";
import ChartFrame from "./ChartFrame.vue";
import ChartLegend from "./ChartLegend.vue";
import {
  arcPath,
  dailyRows,
  polar,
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
const rings = computed(() => {
  let radius = 66;
  return dailyRows(props.day, props.categories).map((row) => {
    const ring = {
      ...row,
      radius,
      color: props.categories.find((category) => category.kind === row.key)!
        .color,
    };
    radius += row.lanes * 13 + 9;
    return ring;
  });
});
const outer = computed(() =>
  rings.value.reduce(
    (r, ring) => Math.max(r, ring.radius + ring.lanes * 13),
    80,
  ),
);
const center = computed(() => outer.value + 34);
</script>
<template>
  <ChartFrame
    :title="t('Activity clock')"
    :subtitle="t('A full day, one ring per activity')"
    :active="active"
    :language="language"
    :time-zone="timeZone"
    :t="t"
    @clear="active = null"
  >
    <svg class="radial-plot" :viewBox="`0 0 ${center * 2} ${center * 2}`">
      <g v-for="ring in rings" :key="ring.key">
        <circle
          v-for="lane in ring.lanes"
          :key="lane"
          :cx="center"
          :cy="center"
          :r="ring.radius + (lane - 1) * 13"
          class="radial-track"
        />
        <g
          v-for="segment in ring.segments"
          :key="segment.activity.id"
          tabindex="0"
          role="button"
          class="chart-mark"
          :aria-label="segment.activity.label"
          @mouseenter="active = segment"
          @focus="active = segment"
          @click="active = segment"
          @keydown.enter.prevent="active = segment"
          @keydown.space.prevent="active = segment"
          @blur="active = null"
        >
          <circle
            v-if="segment.activity.point"
            :cx="polar(ring.radius + segment.lane * 13, segment.from, center).x"
            :cy="polar(ring.radius + segment.lane * 13, segment.from, center).y"
            r="4"
            :fill="ring.color"
          />
          <path
            v-else
            :d="
              arcPath(
                ring.radius + segment.lane * 13,
                segment.from,
                segment.to,
                center,
              )
            "
            fill="none"
            :stroke="ring.color"
            stroke-width="8"
            stroke-linecap="round"
            :class="{ 'ongoing-mark': segment.activity.ongoing }"
          />
        </g>
      </g>
      <text
        v-for="tick in day.ticks.slice(0, -1)"
        :key="tick.at"
        :x="polar(outer + 18, tick.at, center).x"
        :y="polar(outer + 18, tick.at, center).y"
        text-anchor="middle"
        dominant-baseline="middle"
        class="radial-hour"
      >
        {{ tick.label }}
      </text>
      <text
        :x="center"
        :y="center - 4"
        text-anchor="middle"
        class="radial-date"
      >
        {{
          new Intl.DateTimeFormat(language, {
            timeZone: "UTC",
            day: "2-digit",
            month: "short",
          }).format(new Date(day.day + "T12:00:00Z"))
        }}
      </text>
      <text
        :x="center"
        :y="center + 17"
        text-anchor="middle"
        class="radial-caption"
      >
        {{ t("Selected day") }}
      </text>
    </svg>
    <ChartLegend :categories="categories" />
  </ChartFrame>
</template>
