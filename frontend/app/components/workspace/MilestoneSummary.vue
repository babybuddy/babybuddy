<script setup lang="ts">
import { computed, ref } from "vue";
import { useResource } from "../../composables/useResource";
import type { MilestonePage } from "../../lib/milestones";
import { localDate, type Request, type Translate } from "../../lib/workspace";
import CollapsibleCarePanel from "./CollapsibleCarePanel.vue";
import AsyncState from "./AsyncState.vue";
const props = defineProps<{
  childId: string;
  day: string;
  refreshKey: string;
  language: string;
  timeZone: string;
  request: Request;
  t: Translate;
}>();
const collapsed = ref(false);
const { data, busy, error, reload } = useResource(
  () => [props.childId, props.day, props.refreshKey, props.language].join("|"),
  () =>
    props.childId
      ? props.request<MilestonePage>(
          `milestones?child_id=${encodeURIComponent(props.childId)}&day=${props.day}`,
        )
      : Promise.resolve(null),
);
const pending = computed(
  () => data.value?.items.filter((row) => row.status !== "achieved") ?? [],
);
</script>
<template>
  <CollapsibleCarePanel
    :title="t('Developmental milestones')"
    icon="milestones"
    :count="pending.length"
    v-model:collapsed="collapsed"
    :language="language"
    :t="t"
  >
    <p v-if="!childId">
      {{ t("Select a child to view developmental milestones.") }}
    </p>
    <AsyncState v-else :busy="busy" :error="error" :t="t" @retry="reload">
      <p v-if="data && !pending.length">
        {{ t("No pending milestones in this window.") }}
      </p>
      <ul class="milestone-summary">
        <li
          v-for="row in pending"
          :key="row.code"
          :class="{ overdue: row.status === 'overdue' }"
        >
          <strong>{{ row.text }}</strong>
          <span
            >{{ row.source }} · {{ t("Expected by") }}
            {{ localDate(row.expected_on, language, timeZone) }}</span
          >
          <span v-if="row.status === 'overdue'">{{
            t("Past reference period — not yet recorded")
          }}</span>
        </li>
      </ul>
    </AsyncState>
    <div class="workspace-actions">
      <a href="#/milestones">{{ t("View developmental milestones") }}</a
      ><a href="#/reports/milestones-achieved">{{
        t("Achieved milestones")
      }}</a>
    </div>
  </CollapsibleCarePanel>
</template>
<style scoped>
.milestone-summary {
  list-style: none;
  padding: 0;
  max-height: 24rem;
  overflow: auto;
}
li {
  display: grid;
  gap: 0.25rem;
  padding: 0.75rem 0;
  border-bottom: 1px solid var(--border);
}
.overdue {
  color: var(--destructive);
}
a {
  text-decoration: underline;
}
</style>
