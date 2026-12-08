<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { formatReportValue, type PatternBlock } from "../../lib/reports";
import { formatDuration } from "../../lib/activityCharts";
import type { Translate } from "../../lib/workspace";
const props = defineProps<{
  blocks: PatternBlock[];
  days: number | null;
  language: string;
  t: Translate;
}>();
const active = ref<PatternBlock | null>(null);
const selectedDay = ref("");
const rows = computed(() => {
  const dates = [...new Set(props.blocks.map((block) => block.day))].sort();
  const end = Date.parse(dates.at(-1) ?? "");
  const begin = props.days ? end - (props.days - 1) * 86400000 : -Infinity;
  return dates
    .filter((day) => Date.parse(day) >= begin)
    .map((day) => ({
      day,
      blocks: props.blocks.filter((block) => block.day === day),
    }));
});
const clock = (minute: number) =>
  new Intl.DateTimeFormat(props.language, {
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "UTC",
  }).format(new Date(Date.UTC(2000, 0, 1, 0, minute)));
const label = (block: PatternBlock) =>
  (block.label ? block.label + " · " : "") +
  formatReportValue(block.start, props.language) +
  " → " +
  formatReportValue(block.end, props.language) +
  " · " +
  formatDuration(block.duration_seconds * 1000, props.language);
watch(
  () => [props.blocks, props.days],
  () => (active.value = null),
);
</script>
<template>
  <section class="pattern-report">
    <p>
      {{
        t(
          "Each row is a recorded day. Blocks show actual start and end times; empty space means no record, not necessarily no activity.",
        )
      }}
    </p>
    <div class="pattern-scale">
      <span></span>
      <div>
        <span
          v-for="minute in [0, 360, 720, 1080]"
          :key="minute"
          :style="{ left: (minute / 1440) * 100 + '%' }"
          >{{ clock(minute) }}</span
        >
      </div>
    </div>
    <div v-for="row in rows" :key="row.day" class="pattern-row">
      <button
        class="pattern-day"
        :aria-expanded="selectedDay === row.day"
        @click="selectedDay = selectedDay === row.day ? '' : row.day"
      >
        {{ formatReportValue(row.day, language) }}
      </button>
      <div class="pattern-track">
        <button
          v-for="(block, index) in row.blocks"
          :key="block.id + ':' + index"
          :aria-label="label(block)"
          :aria-pressed="active === block"
          :style="{
            left: (block.start_minute / 1440) * 100 + '%',
            width:
              (Math.max(0, block.end_minute - block.start_minute) / 1440) *
                100 +
              '%',
          }"
          @click="active = block"
          @focus="active = block"
        />
      </div>
    </div>
    <div v-if="selectedDay" class="day-details">
      <button
        v-for="(block, index) in rows.find((row) => row.day === selectedDay)
          ?.blocks ?? []"
        :key="index"
        @click="active = block"
      >
        {{ label(block) }}
      </button>
    </div>
    <p v-if="!rows.length">
      {{ t("There is not enough data to generate this report.") }}
    </p>
    <div v-if="active" role="status" class="pattern-detail">
      {{ label(active) }}
      <a v-if="active.href" :href="active.href">{{ t("View record") }}</a>
    </div>
  </section>
</template>
<style scoped>
.pattern-report > p {
  font-size: 0.875rem;
  line-height: 1.6;
  color: var(--muted-foreground);
}
.pattern-scale,
.pattern-row {
  display: grid;
  grid-template-columns: 130px 1fr;
  gap: 1rem;
  align-items: center;
}
.pattern-scale {
  margin: 1.5rem 0 0.75rem;
}
.pattern-scale > div {
  position: relative;
  height: 24px;
}
.pattern-scale span span {
  position: absolute;
}
.pattern-scale > div > span {
  position: absolute;
  color: var(--muted-foreground);
  font-size: 0.75rem;
}
.pattern-row {
  margin: 0.5rem 0;
  padding: 0.5rem 0;
}
.pattern-day {
  background: transparent;
  border: 0;
  color: var(--foreground);
  text-align: left;
  text-decoration: underline;
  text-underline-offset: 4px;

  font-size: 0.8rem;
  font-weight: 500;
}
.pattern-track {
  position: relative;
  height: 38px;
  border: 1px solid var(--border);
  border-radius: 0.6rem;
  background: repeating-linear-gradient(
    to right,
    var(--muted),
    var(--muted) calc(25% - 1px),
    var(--border) calc(25% - 1px),
    var(--border) 25%
  );
}
.pattern-track button {
  position: absolute;
  top: 5px;
  height: 26px;
  min-width: 4px;
  max-width: 100%;
  background: var(--primary);
  border: 1px solid var(--card);
  border-radius: 5px;
}
.pattern-track button:hover,
.pattern-track button[aria-pressed="true"] {
  outline: 2px solid var(--foreground);
}
.pattern-track button:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 3px;
}
.pattern-detail {
  background: var(--accent);
  padding: 1rem;
  border-radius: 0.75rem;
  margin-top: 1rem;
}
@media (max-width: 600px) {
  .pattern-scale,
  .pattern-row {
    grid-template-columns: 85px 1fr;
    gap: 0.5rem;
  }
  .pattern-day {
    background: transparent;
    border: 0;
    color: var(--foreground);
    text-align: left;
    text-decoration: underline;
    text-underline-offset: 4px;

    font-size: 0.75rem;
  }
}
.day-details {
  display: grid;
  gap: 0.4rem;
  margin: 0.75rem 0;
}
.day-details button {
  text-align: left;
  border: 1px solid var(--border);
  background: var(--card);
  color: var(--foreground);
  border-radius: 0.5rem;
  padding: 0.75rem;
}
.pattern-detail a {
  display: block;
  color: var(--primary);
  margin-top: 0.5rem;
}
.pattern-day:focus-visible,
.day-details button:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}
</style>
