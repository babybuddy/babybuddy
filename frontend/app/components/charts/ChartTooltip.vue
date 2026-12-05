<script setup lang="ts">
import {
  formatDuration,
  formatInstant,
  type Segment,
} from "../../lib/activityCharts";
defineProps<{
  segment: Segment;
  language: string;
  timeZone: string;
  t: (key: string) => string;
}>();
</script>
<template>
  <div role="tooltip" class="chart-tooltip">
    <strong>{{ segment.activity.label }}</strong>
    <dl>
      <dt>{{ t("Start") }}</dt>
      <dd>
        {{ formatInstant(segment.activity.start_at!, language, timeZone) }}
      </dd>
      <dt>{{ t("End") }}</dt>
      <dd>
        {{
          segment.activity.ongoing
            ? t("In progress")
            : formatInstant(
                segment.activity.end_at ?? segment.activity.start_at!,
                language,
                timeZone,
              )
        }}
      </dd>
      <dt>{{ t("Duration") }}</dt>
      <dd>{{ formatDuration(segment.totalDuration, language) }}</dd>
      <dt v-if="segment.duration !== segment.totalDuration">
        {{ t("In this day") }}
      </dt>
      <dd v-if="segment.duration !== segment.totalDuration">
        {{ formatDuration(segment.duration, language) }}
      </dd>
    </dl>
    <p v-if="segment.activity.notes">{{ segment.activity.notes }}</p>
  </div>
</template>
