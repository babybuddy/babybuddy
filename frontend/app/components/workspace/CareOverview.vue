<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { childInterval } from "../../lib/activityRecency";
import CareInsights from "./CareInsights.vue";
import BreastfeedingSummary from "./BreastfeedingSummary.vue";
import ActivityRecency from "./ActivityRecency.vue";
import CountdownWorkspace from "./CountdownWorkspace.vue";
import MilestoneSummary from "./MilestoneSummary.vue";
import BathSummary from "./BathSummary.vue";
import FeedingSummary from "./FeedingSummary.vue";
import DailyActivitySummary from "./DailyActivitySummary.vue";
import UpcomingCare from "./UpcomingCare.vue";
import QuickAddMenu from "./QuickAddMenu.vue";
import ActivityCharts from "../charts/ActivityCharts.vue";
import ActivityIcon from "../ActivityIcon.vue";
import { Button } from "../ui/button";
import { dayKey } from "../../lib/records";
import {
  entryPath,
  localDate,
  type Translate,
  type Request,
  type Resource,
  type Workspace,
} from "../../lib/workspace";
import type { Dashboard } from "../../lib/types";
const props = defineProps<{
  data: Dashboard;
  childId: string;
  canCountdowns?: boolean;
  canMilestones?: boolean;
  language: string;
  timeZone: string;
  t: Translate;
  preferences?: Workspace["preferences"];
  canAddChild?: boolean;
  resources?: Resource[];
  request?: Request;
}>();
const day = ref(dayKey(props.data.server_now, props.timeZone));
const selected = computed(() =>
  props.data.records.filter(
    (row) =>
      (!props.childId || String(row.child_id) === props.childId) &&
      (!props.preferences?.hide_age_seconds ||
        Date.parse(row.at) >=
          Date.parse(props.data.server_now) -
            props.preferences.hide_age_seconds * 1000),
  ),
);
const daily = computed(() =>
  selected.value.filter((row) => dayKey(row.at, props.timeZone) === day.value),
);
const stats = computed(() => [
  {
    kind: "feedings",
    label: "Feedings",
    value: daily.value.filter((row) => row.kind === "feedings").length,
  },
  {
    kind: "sleep",
    label: "Sleep",
    value: daily.value.filter((row) => row.kind === "sleep").length,
  },
  {
    kind: "changes",
    label: "Diaper changes",
    value: daily.value.filter((row) => row.kind === "changes").length,
  },
  { kind: "all", label: "Recorded activities", value: daily.value.length },
]);
watch(
  () => props.timeZone,
  () => (day.value = dayKey(props.data.server_now, props.timeZone)),
);
</script>
<template>
  <div class="workspace-toolbar">
    <div>
      <h1>{{ t("Daily overview") }}</h1>
      <p class="workspace-muted">{{ t("Your daily care, in one place.") }}</p>
    </div>
    <div class="workspace-actions">
      <input
        v-model="day"
        type="date"
        :aria-label="t('Selected day')"
      /><QuickAddMenu
        v-if="request && resources"
        :request="request"
        :resources="resources"
        :children="data.children"
        :child-id="childId"
        :t="t"
      />
    </div>
  </div>
  <CareInsights
    v-if="request"
    :request="request"
    :child-id="childId"
    :day="day"
    :language="language"
    :refresh-key="data.server_now"
    :t="t"
  />
  <div class="stat-grid">
    <section
      v-for="stat in stats.filter(
        (item) => !preferences?.hide_empty || item.value > 0,
      )"
      :key="stat.kind"
      class="workspace-panel stat-card"
    >
      <div>
        <span>{{ t(stat.label) }}</span
        ><ActivityIcon :kind="stat.kind" :size="20" />
      </div>
      <strong>{{ new Intl.NumberFormat(language).format(stat.value) }}</strong>
      <p>{{ t("in the selected day") }}</p>
      <ActivityRecency
        v-if="stat.kind !== 'all'"
        :activities="data.latest_activities || []"
        :interval-minutes="
          childInterval(
            data.children.find((child) => String(child.id) === childId),
            stat.kind,
          )
        "
        :kind="stat.kind"
        :child-id="childId"
        :server-now="data.server_now"
        :language="language"
        :time-zone="timeZone"
        :t="t"
      />
    </section>
  </div>
  <FeedingSummary
    v-if="
      request &&
      childId &&
      resources?.some((r) => r.kind === 'feedings' && r.can_view)
    "
    :request="request"
    :child-id="childId"
    :day="day"
    :refresh-key="data.server_now"
    :language="language"
    :t="t"
    compact
  />
  <CountdownWorkspace
    v-if="request && canCountdowns"
    compact
    :child-id="childId"
    :request="request"
    :t="t"
    :language="language"
    :time-zone="timeZone"
  />
  <MilestoneSummary
    v-if="request && canMilestones"
    :request="request"
    :child-id="childId"
    :day="day"
    :refresh-key="data.server_now"
    :language="language"
    :time-zone="timeZone"
    :t="t"
  />
  <UpcomingCare
    v-if="request"
    :request="request"
    :child-id="childId"
    :refresh-key="data.server_now"
    :language="language"
    :time-zone="timeZone"
    :t="t"
  />
  <div v-if="!data.children.length" class="workspace-panel workspace-empty">
    <p>{{ t("No children yet") }}</p>
    <a v-if="canAddChild" :href="entryPath('children')">{{
      t("Add a child")
    }}</a>
  </div>
  <BreastfeedingSummary
    :children="data.children"
    :child-id="childId"
    :language="language"
    :time-zone="timeZone"
    :t="t"
  />
  <BathSummary
    v-if="
      request &&
      childId &&
      resources?.some((r) => r.kind === 'baths' && r.can_view)
    "
    :request="request"
    :child-id="childId"
    :refresh-key="data.server_now"
    :language="language"
    :time-zone="timeZone"
    :t="t"
  />
  <DailyActivitySummary
    v-if="request && data.children.length"
    :request="request"
    :child-id="childId"
    :day="day"
    :refresh-key="data.server_now"
    :language="language"
    :time-zone="timeZone"
    :t="t"
  />
  <ActivityCharts
    :child-id="childId"
    :day="day"
    :language="language"
    :t="t"
    :refresh-seconds="preferences?.refresh_seconds"
    @change="day = $event"
  />
  <section class="workspace-panel">
    <div class="workspace-toolbar">
      <h2>{{ t("Recent activity") }}</h2>
      <Button as="a" href="#/history" variant="ghost">{{
        t("View history")
      }}</Button>
    </div>
    <p v-if="!selected.length" class="workspace-empty">
      {{ t("No records found") }}
    </p>
    <ul class="record-list">
      <li v-for="row in selected.slice(0, 5)" :key="row.id">
        <a :href="entryPath(row.kind, row.id.split(':').pop()!)"
          ><ActivityIcon :kind="row.kind" :size="20" />
          <div class="record-copy">
            <strong>{{ row.label }}</strong>
            <p>{{ localDate(row.at, language, timeZone) }}</p>
            <p>{{ row.notes }}</p>
          </div>
          <span aria-hidden="true">→</span></a
        >
      </li>
    </ul>
    <a v-if="data.truncated" href="#/history" class="workspace-muted">{{
      t("View complete history")
    }}</a>
  </section>
</template>
