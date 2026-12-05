<script setup lang="ts">
import { computed } from "vue";
import { useActivityCharts } from "../../composables/useActivityCharts";
import {
  distribution,
  projectDay,
  shiftDay,
  weekStart,
} from "../../lib/activityCharts";
import DailyTimeline from "./DailyTimeline.vue";
import WeeklyTimeline from "./WeeklyTimeline.vue";
import RadialTimeline from "./RadialTimeline.vue";
import TimeDistribution from "./TimeDistribution.vue";
import { Button } from "../ui/button";
const props = defineProps<{
  childId: string;
  day: string;
  language: string;
  t: (key: string) => string;
  refreshSeconds?: number;
}>();
defineEmits<{ change: [day: string] }>();
const { data, busy, error, now, reload } = useActivityCharts(
  () => props.childId,
  () => props.day,
  fetch,
  () => props.language,
  () => props.refreshSeconds ?? 60,
);
const days = computed(() =>
  data.value
    ? Array.from({ length: 7 }, (_, index) =>
        projectDay(
          data.value!.activities,
          shiftDay(weekStart(props.day), index),
          data.value!.time_zone,
          now.value,
          props.language,
        ),
      )
    : [],
);
const selected = computed(() =>
  days.value.find((day) => day.day === props.day),
);
const categories = computed(
  () =>
    data.value?.categories.filter(
      (category) =>
        !category.kind.startsWith("__") &&
        data.value!.activities.some(
          (activity) => activity.kind === category.kind && !activity.date,
        ),
    ) ?? [],
);
const slices = computed(() =>
  selected.value && data.value
    ? distribution(selected.value, data.value.categories)
    : [],
);
</script>
<template>
  <div class="activity-charts" :aria-busy="busy">
    <p v-if="!childId" class="chart-notice">
      {{ t("Select a child to view activity charts.") }}
    </p>
    <div v-else-if="error" role="alert" class="chart-notice">
      {{ t("Unable to load data. Please try again.") }}
      <Button variant="outline" @click="reload">{{ t("Retry") }}</Button>
    </div>
    <p v-else-if="busy" role="status" class="chart-notice">
      {{ t("Loading") }}
    </p>
    <template v-else-if="selected && data">
      <p class="chart-hint">
        {{ t("Hover, focus or tap an activity for details.") }} ·
        {{ data.time_zone }}
      </p>
      <p v-if="!selected.segments.length" class="chart-notice">
        {{ t("No timed activities on this day.") }}
      </p>
      <p v-if="selected.duration !== 86400000" class="chart-notice">
        {{ t("This day has a clock change; durations use elapsed time.") }}
      </p>
      <p v-if="selected.invalid" class="chart-notice">
        {{ t("Records with invalid times were omitted.") }}
        {{ selected.invalid }}
      </p>
      <DailyTimeline
        :key="day"
        :day="selected"
        :categories="categories"
        :language="language"
        :time-zone="data.time_zone"
        :t="t"
      />
      <WeeklyTimeline
        :days="days"
        :selected-day="day"
        :categories="categories"
        :language="language"
        :time-zone="data.time_zone"
        :t="t"
        @change="$emit('change', $event)"
      />
      <div class="circular-charts">
        <RadialTimeline
          :key="day"
          :day="selected"
          :categories="categories"
          :language="language"
          :time-zone="data.time_zone"
          :t="t"
        /><TimeDistribution
          :key="day"
          :items="slices"
          :total="selected.duration"
          :language="language"
          :time-zone="data.time_zone"
          :t="t"
        />
      </div>
      <aside v-if="selected.undated.length" class="chart-notice">
        <h3>{{ t("Records without a time") }}</h3>
        <p>{{ t("Shown separately to avoid assigning an invented time.") }}</p>
        <ul>
          <li v-for="activity in selected.undated" :key="activity.id">
            {{ activity.label }} · {{ activity.date }} {{ activity.notes }}
          </li>
        </ul>
      </aside>
    </template>
  </div>
</template>
