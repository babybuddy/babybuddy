<script setup lang="ts">
import { useResource } from "../../composables/useResource";
import { formatDuration } from "../../lib/activityCharts";
import { localDate, type Request, type Translate } from "../../lib/workspace";
import ActivityIcon from "../ActivityIcon.vue";
import AsyncState from "./AsyncState.vue";
interface Summary {
  incidents: {
    count: number;
    latest_at: string | null;
    latest_name: string;
  } | null;
  activities: {
    completed: number;
    running: number;
    duration_seconds: number;
  } | null;
}
const props = defineProps<{
  request: Request;
  childId: string;
  day: string;
  refreshKey: string;
  language: string;
  timeZone: string;
  t: Translate;
}>();
const { data, busy, error, reload } = useResource(
  () =>
    [
      props.childId,
      props.day,
      props.refreshKey,
      props.language,
      props.timeZone,
    ].join("|"),
  () =>
    props.request<Summary>(
      `overview/activity-summary?day=${encodeURIComponent(props.day)}${props.childId ? "&child_id=" + encodeURIComponent(props.childId) : ""}`,
    ),
);
const number = (value: number) =>
  new Intl.NumberFormat(props.language).format(value);
</script>
<template>
  <AsyncState :busy="busy" :error="error" :t="t" @retry="reload">
    <div v-if="data" class="resource-grid daily-activity-summary">
      <section v-if="data.incidents" class="workspace-panel stat-card">
        <div>
          <h2>{{ t("Incidents") }}</h2>
          <ActivityIcon kind="incidents" />
        </div>
        <strong>{{ number(data.incidents.count) }}</strong>
        <p>{{ t("in the selected day") }}</p>
        <p v-if="data.incidents.latest_at" class="workspace-muted">
          {{ t("Latest incident in the selected day") }}:
          {{ data.incidents.latest_name }} ·
          {{ localDate(data.incidents.latest_at, language, timeZone) }}
        </p>
        <p v-else class="workspace-muted">
          {{ t("No incidents in the selected day.") }}
        </p>
        <div class="workspace-actions">
          <a href="#/incidents">{{ t("View incidents") }}</a
          ><a href="#/reports/incidents-daily">{{ t("Reports") }}</a>
        </div>
      </section>
      <section v-if="data.activities" class="workspace-panel stat-card">
        <div>
          <h2>{{ t("Custom activities") }}</h2>
          <ActivityIcon kind="custom-activities" />
        </div>
        <strong>{{ number(data.activities.completed) }}</strong>
        <p>{{ t("Completed activities started in the selected day") }}</p>
        <dl>
          <dt>{{ t("Completed activity time in the selected day") }}</dt>
          <dd>
            {{
              formatDuration(data.activities.duration_seconds * 1000, language)
            }}
          </dd>
          <dt>{{ t("Currently in progress") }}</dt>
          <dd>{{ number(data.activities.running) }}</dd>
        </dl>
        <div class="workspace-actions">
          <a href="#/custom-activities">{{ t("View activities") }}</a
          ><a href="#/reports/custom-activities-count">{{ t("Reports") }}</a>
        </div>
      </section>
    </div>
  </AsyncState>
</template>
<style scoped>
.daily-activity-summary {
  margin-block: 1rem;
  align-items: start;
}
.daily-activity-summary h2 {
  font-size: 1rem;
  margin: 0;
}
.daily-activity-summary dl {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0.5rem;
  margin-block: 0.75rem;
}
.daily-activity-summary dd {
  margin: 0;
  font-weight: 600;
}
</style>
