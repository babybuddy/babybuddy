<script setup lang="ts">
import { useResource } from "../../composables/useResource";
import type { Request, Translate } from "../../lib/workspace";
import CareInsightSections, {
  type CareInsight,
} from "./CareInsightSections.vue";
import AsyncState from "./AsyncState.vue";
const props = defineProps<{
  request: Request;
  childId: string;
  day: string;
  language: string;
  refreshKey: string | number;
  t: Translate;
}>();
const { data, busy, error, reload } = useResource(
  () => [props.childId, props.day, props.language, props.refreshKey].join("|"),
  () =>
    props.childId
      ? props.request<{ sections: CareInsight[] }>(
          `care-insights?child_id=${encodeURIComponent(props.childId)}&end_date=${encodeURIComponent(props.day)}`,
        )
      : Promise.resolve(null),
);
</script>
<template>
  <AsyncState :busy="busy" :error="error" :t="t" @retry="reload" />
  <CareInsightSections v-if="data" :sections="data.sections" />
</template>
