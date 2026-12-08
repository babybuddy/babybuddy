<script setup lang="ts">
import { ref } from "vue";
import ChartFrame from "./ChartFrame.vue";
import {
  arcPath,
  formatDuration,
  type Distribution,
} from "../../lib/activityCharts";
defineProps<{
  items: Distribution[];
  total: number;
  language: string;
  timeZone: string;
  t: (key: string) => string;
}>();
const active = ref<Distribution | null>(null);
</script>
<template>
  <ChartFrame
    :title="t('Daily time distribution')"
    :subtitle="t('Every minute counted once')"
    :language="language"
    :time-zone="timeZone"
    :t="t"
    @clear="active = null"
  >
    <svg class="donut-plot" viewBox="0 0 360 360">
      <path
        v-for="item in items"
        :key="item.kind"
        :d="arcPath(115, item.from, item.to)"
        fill="none"
        :stroke="item.color"
        stroke-width="44"
        tabindex="0"
        role="button"
        class="chart-mark"
        :aria-label="`${item.label}: ${formatDuration(item.duration, language)}, ${new Intl.NumberFormat(language, { style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(item.percent / 100)}`"
        @mouseenter="active = item"
        @focus="active = item"
        @click="active = item"
        @keydown.enter.prevent="active = item"
        @keydown.space.prevent="active = item"
        @blur="active = null"
      />
      <text x="180" y="179" text-anchor="middle" class="donut-total">
        {{ formatDuration(total, language) }}
      </text>
      <text x="180" y="204" text-anchor="middle" class="radial-caption">
        {{ t("Total day") }}
      </text>
    </svg>
    <ul class="distribution-legend">
      <li v-for="item in items" :key="item.kind">
        <span
          class="legend-swatch"
          :style="{ background: item.color }"
        /><span>{{ item.label }}</span
        ><strong>{{ formatDuration(item.duration, language) }}</strong
        ><span>{{
          new Intl.NumberFormat(language, {
            style: "percent",
            minimumFractionDigits: 1,
            maximumFractionDigits: 1,
          }).format(item.percent / 100)
        }}</span>
      </li>
    </ul>
    <p v-if="active" role="tooltip" class="chart-tooltip">
      <strong>{{ active.label }}</strong
      ><br />{{ formatDuration(active.duration, language) }} ·
      {{
        new Intl.NumberFormat(language, {
          style: "percent",
          minimumFractionDigits: 1,
          maximumFractionDigits: 1,
        }).format(active.percent / 100)
      }}
    </p>
  </ChartFrame>
</template>
