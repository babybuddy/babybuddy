<script setup lang="ts">
import { computed, ref, watch } from "vue";
import ValueBars from "./ValueBars.vue";
import { formatDuration } from "../../lib/activityCharts";
import { formatReportValue, type ReportFigure } from "../../lib/reports";
import {
  reportData,
  summarizeReadings,
  durationScale,
  growthGeometry,
  growthReports,
  type Reading,
} from "../../lib/reportData";
import type { Translate } from "../../lib/workspace";
const props = defineProps<{
  figure: ReportFigure;
  reportId: string;
  days: number | null;
  language: string;
  t: Translate;
}>();
const selected = ref(""),
  expanded = ref(false),
  focused = ref<Reading | null>(null);
const series = computed(() => reportData(props.figure, props.days));
const actual = computed(() => series.value.filter((item) => !item.reference));
const active = computed(
  () =>
    actual.value.find((item) => item.id === selected.value) ?? actual.value[0],
);
const growth = computed(() => growthReports.includes(props.reportId));
const geometry = computed(() =>
  growthGeometry(
    series.value.filter(
      (item) => item.reference || item.id === active.value?.id,
    ),
  ),
);
const summary = computed(() => summarizeReadings(active.value?.readings ?? []));
const timeScale = computed(() =>
  durationScale(
    props.reportId,
    props.figure.data[Number(active.value?.id)]?.yaxis === "y2",
  ),
);
const number = (value: number) =>
  new Intl.NumberFormat(props.language, { maximumFractionDigits: 2 }).format(
    value,
  );
const display = (value: number) =>
  timeScale.value
    ? formatDuration(value * timeScale.value, props.language)
    : number(value);
const rows = computed(() =>
  [...(active.value?.readings ?? [])].reverse().map((row, index) => ({
    id: row.id,
    label: row.at
      ? formatReportValue(row.at, props.language)
      : props.t("Recorded observation") +
        " " +
        number(summary.value.count - index),
    value: row.value,
    display: display(row.value),
    detail: row.detail,
  })),
);
const visibleRows = computed(() =>
  expanded.value ? rows.value : rows.value.slice(0, 7),
);
function select(id: string) {
  focused.value = active.value!.readings.find((row) => row.id === id)!;
}
watch(
  () => [props.figure, props.days, selected.value],
  () => {
    focused.value = null;
    expanded.value = false;
  },
);
</script>
<template>
  <section class="data-report">
    <p class="data-note">
      {{
        t(
          growth
            ? "Follow the recorded measurements over time. Select a point to see its exact value."
            : reportId.includes("interval") || reportId === "diaper-lifetimes"
              ? "Each bar is an observed interval, not a recommended schedule. Missing entries can make intervals appear longer."
              : "Compare the recorded values. Each bar shows its exact value; different measures are displayed separately.",
        )
      }}
    </p>
    <div
      class="data-tabs"
      v-if="actual.length > 1"
      role="group"
      :aria-label="t('Series')"
    >
      <button
        v-for="item in actual"
        :key="item.id"
        :aria-pressed="active?.id === item.id"
        @click="selected = item.id"
      >
        {{ item.name }}
      </button>
    </div>
    <template v-if="active">
      <h3>{{ active.name }}</h3>
      <div class="data-summary">
        <div>
          <span>{{ t("Recorded observations") }}</span
          ><strong>{{ number(summary.count) }}</strong>
        </div>
        <div>
          <span>{{ t("Median of recorded values") }}</span
          ><strong>{{ display(summary.median) }}</strong>
        </div>
        <div>
          <span>{{ t("Recorded range") }}</span
          ><strong
            >{{ display(summary.min) }} — {{ display(summary.max) }}</strong
          >
        </div>
      </div>
      <p class="data-unit">{{ active.unit }}</p>
      <template v-if="growth && geometry">
        <svg
          viewBox="0 0 640 308"
          class="growth-plot"
          :aria-label="active.unit"
          role="group"
        >
          <g v-for="(tick, index) in geometry.ticks" :key="index">
            <line
              x1="72"
              x2="556"
              :y1="tick.y"
              :y2="tick.y"
              class="grid-line"
            />
            <text x="62" :y="tick.y + 5" text-anchor="end" class="axis-label">
              {{ number(tick.value) }}
            </text>
          </g>
          <g
            v-for="(item, index) in geometry.lines"
            :key="item.id"
            :style="{
              color: item.reference
                ? 'var(--muted-foreground)'
                : index === 0
                  ? 'var(--primary)'
                  : 'var(--report-series-2)',
            }"
          >
            <polyline
              :points="
                item.points.map((point) => `${point.x},${point.y}`).join(' ')
              "
              fill="none"
              stroke="currentColor"
              :stroke-width="item.reference ? 1 : 3"
              :stroke-dasharray="item.reference ? '4 5' : undefined"
            />
            <text
              v-if="item.reference && item.points.length"
              x="568"
              :y="item.points.at(-1)!.y + 5"
              class="axis-label"
            >
              {{ item.name }}
            </text>
            <template v-if="!item.reference">
              <circle
                v-for="point in item.points"
                :key="point.id"
                :cx="point.x"
                :cy="point.y"
                r="6"
                fill="currentColor"
                tabindex="0"
                role="button"
                :aria-label="
                  item.name +
                  ': ' +
                  formatReportValue(point.at, language) +
                  ', ' +
                  number(point.value)
                "
                @click="focused = point"
                @focus="focused = point"
                @keydown.enter="focused = point"
                @keydown.space.prevent="focused = point"
              />
            </template>
          </g>
          <text x="72" y="294" class="axis-label">
            {{
              formatReportValue(
                new Date(geometry.first).toISOString().slice(0, 10),
                language,
              )
            }}
          </text>
          <text x="556" y="294" text-anchor="end" class="axis-label">
            {{
              formatReportValue(
                new Date(geometry.last).toISOString().slice(0, 10),
                language,
              )
            }}
          </text>
        </svg>
        <p class="data-note" v-if="series.some((item) => item.reference)">
          {{
            t(
              "Dotted lines are WHO reference percentiles; solid lines are recorded measurements.",
            )
          }}
        </p>
      </template>
      <ValueBars
        v-else
        :rows="visibleRows"
        :maximum="summary.max"
        :label="active.unit"
        :selected="focused?.id"
        @select="select"
      />
      <button
        class="data-expand"
        v-if="!growth && rows.length > 7"
        :aria-expanded="expanded"
        @click="expanded = !expanded"
      >
        {{ t(expanded ? "Show fewer observations" : "Show all observations") }}
      </button>
      <div v-if="focused" class="reading-detail" role="status">
        <strong>{{ display(focused.value) }}</strong
        ><span>{{ formatReportValue(focused.at, language) }}</span>
        <p v-if="focused.detail">{{ focused.detail }}</p>
      </div>
    </template>
    <p v-else class="data-note">
      {{ t("There is not enough data to generate this report.") }}
    </p>
  </section>
</template>
<style scoped>
.data-note {
  color: var(--muted-foreground);
  line-height: 1.6;
  font-size: 0.875rem;
}
.data-unit {
  font-size: 0.875rem;
  font-weight: 600;
  margin: 1.25rem 0 0.5rem;
}
.data-summary {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.75rem;
  margin: 1.25rem 0;
}
.data-summary > div {
  background: var(--muted);
  border: 1px solid var(--border);
  padding: 1rem;
  border-radius: 1rem;
}
.data-summary span {
  color: var(--muted-foreground);
  font-size: 0.8rem;
}
.data-summary strong {
  display: block;
  font-size: 1.4rem;
  margin-top: 0.4rem;
  font-variant-numeric: tabular-nums;
}
.data-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.data-tabs button,
.data-expand {
  color: var(--foreground);
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 0.75rem;
  padding: 0.7rem 1rem;
}
.data-tabs [aria-pressed="true"] {
  background: var(--accent);
  border-color: var(--primary);
}
.data-expand {
  margin-top: 0.75rem;
}
.growth-plot {
  width: 100%;
  display: block;
  overflow: visible;
}
.grid-line {
  stroke: var(--border);
  stroke-dasharray: 3 5;
}
.axis-label {
  fill: var(--muted-foreground);
  font-size: 13px;
}
button:focus-visible,
circle:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 3px;
}
circle {
  cursor: pointer;
  stroke: transparent;
  stroke-width: 24px;
  pointer-events: all;
}
.reading-detail {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1rem;
  background: var(--accent);
  padding: 1rem;
  border-radius: 0.75rem;
  margin-top: 1rem;
}
.reading-detail strong {
  font-size: 1.25rem;
}
.reading-detail p {
  margin: 0;
}
@media (max-width: 600px) {
  .data-summary {
    grid-template-columns: 1fr;
    gap: 0.4rem;
  }
  .data-summary > div {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.5rem;
  }
  .data-summary strong {
    font-size: 1rem;
    margin: 0;
  }
  .axis-label {
    font-size: 24px;
  }
  circle {
    stroke-width: 60px;
  }
}
</style>
