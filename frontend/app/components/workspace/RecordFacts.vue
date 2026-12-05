<script setup lang="ts">
import { formatDuration } from "../../lib/activityCharts";
import type { Translate } from "../../lib/workspace";
defineProps<{
  details: { label: string; value: string }[];
  duration: number;
  tags: string[];
  language: string;
  t: Translate;
}>();
</script>
<template>
  <div class="record-facts">
    <dl>
      <div v-for="detail in details" :key="detail.label">
        <dt>{{ detail.label }}</dt>
        <dd>{{ detail.value }}</dd>
      </div>
      <div v-if="duration > 0">
        <dt>{{ t("Duration") }}</dt>
        <dd>{{ formatDuration(duration * 1000, language) }}</dd>
      </div>
    </dl>
    <ul v-if="tags.length" :aria-label="t('Tags')">
      <li v-for="tag in tags" :key="tag">{{ tag }}</li>
    </ul>
  </div>
</template>
