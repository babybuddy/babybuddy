<script setup lang="ts">
import { computed } from "vue";
import {
  formatReportValue,
  type MilestoneAchievement,
} from "../../lib/reports";
import type { Translate } from "../../lib/workspace";
const props = defineProps<{
  records: MilestoneAchievement[];
  days: number | null;
  language: string;
  t: Translate;
}>();
const visible = computed(() => {
  const latest = Math.max(...props.records.map((row) => Date.parse(row.day)));
  const first =
    props.days === null ? -Infinity : latest - (props.days - 1) * 86400000;
  return props.records.filter((row) => Date.parse(row.day) >= first);
});
</script>
<template>
  <div class="milestone-history">
    <p>
      {{
        t(
          "Reference periods guide observation and do not diagnose developmental delay.",
        )
      }}
    </p>
    <p v-if="!visible.length">
      {{ t("No achieved milestones in this period.") }}
    </p>
    <ol v-else>
      <li v-for="row in visible" :key="row.code">
        <strong>{{ row.text }}</strong>
        <span
          >{{ t("Achieved") }} ·
          {{ formatReportValue(row.day, language) }}</span
        >
        <span>{{ row.source }}</span>
        <span
          >{{ t("Expected by") }} ·
          {{ formatReportValue(row.expected_on, language) }}</span
        >
      </li>
    </ol>
  </div>
</template>
<style scoped>
ol {
  display: grid;
  gap: 0.75rem;
  list-style: none;
  padding: 0;
}
li {
  display: grid;
  gap: 0.3rem;
  padding: 1rem;
  border: 1px solid var(--border);
  border-radius: 0.75rem;
  overflow-wrap: anywhere;
}
span {
  color: var(--muted-foreground);
}
</style>
