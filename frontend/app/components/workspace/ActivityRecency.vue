<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import { localDate, type Translate } from "../../lib/workspace";
import { intervalState } from "../../lib/activityRecency";
const props = defineProps<{
  activities: { child_id: number; kind: string; at: string }[];
  kind: string;
  timeLabel?: string;
  intervalMinutes?: number | null;
  childId: string;
  serverNow: string;
  language: string;
  timeZone: string;
  t: Translate;
}>();
const elapsed = ref(0);
let anchor = Date.now();
let timer: ReturnType<typeof setInterval>;
watch(
  () => props.serverNow,
  () => {
    anchor = Date.now();
    elapsed.value = 0;
  },
);
onMounted(() => {
  timer = setInterval(() => {
    elapsed.value = Date.now() - anchor;
  }, 1000);
});
onUnmounted(() => clearInterval(timer));
const now = computed(() => Date.parse(props.serverNow) + elapsed.value);
const last = computed(
  () =>
    props.activities
      .filter(
        (row) =>
          row.kind === props.kind &&
          (!props.childId || String(row.child_id) === props.childId) &&
          Date.parse(row.at) <= now.value,
      )
      .sort((a, b) => Date.parse(b.at) - Date.parse(a.at))[0],
);
const state = computed(() =>
  intervalState(
    last.value ? now.value - Date.parse(last.value.at) : null,
    props.intervalMinutes,
  ),
);
const statusLabel = computed(() =>
  state.value === "overdue"
    ? "Configured interval exceeded"
    : state.value === "warning"
      ? "Approaching configured interval"
      : "Within configured interval",
);
const relative = computed(() => {
  if (!last.value) return "";
  const seconds = Math.floor((now.value - Date.parse(last.value.at)) / 1000);
  const unit =
    seconds >= 86400
      ? "day"
      : seconds >= 3600
        ? "hour"
        : seconds >= 60
          ? "minute"
          : "second";
  const divisor = { day: 86400, hour: 3600, minute: 60, second: 1 }[unit];
  return new Intl.RelativeTimeFormat(props.language, {
    numeric: "always",
  }).format(-Math.floor(seconds / divisor), unit);
});
</script>
<template>
  <p v-if="last">
    <span class="activity-recency" :data-state="state">
      {{
        t(timeLabel ?? "Last activity (start): %(elapsed)s").replace(
          "%(elapsed)s",
          relative,
        )
      }}
    </span>
    <span
      v-if="intervalMinutes && intervalMinutes > 0"
      class="block workspace-muted"
      >{{ t(statusLabel) }}</span
    >
    <time :datetime="last.at" class="block workspace-muted">{{
      localDate(last.at, language, timeZone)
    }}</time>
  </p>
  <p v-else>{{ t("No activity recorded") }}</p>
</template>

<style scoped>
.activity-recency {
  --recency-normal: var(--primary);
  --recency-warning: #8a6500;
  --recency-overdue: var(--destructive);
  color: var(--recency-normal);
  font-weight: 600;
}
:global([data-theme="dark"] .activity-recency) {
  --recency-warning: #ffd54f;
}
.activity-recency[data-state="warning"] {
  color: var(--recency-warning);
}
.activity-recency[data-state="overdue"] {
  color: var(--recency-overdue);
}
</style>
