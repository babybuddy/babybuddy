<script setup lang="ts">
import { computed, ref } from "vue";
import { useResource } from "../../composables/useResource";
import type { Request, Translate } from "../../lib/workspace";
import type { ReportFigure } from "../../lib/reports";
import DataSeriesReport from "../charts/DataSeriesReport.vue";
import AsyncState from "./AsyncState.vue";
const props = defineProps<{
  request: Request;
  t: Translate;
  childId: string;
  language: string;
  refreshKey: number;
  kinds?: string[];
}>();
const choices = [
  { id: "bmi", label: "BMI" },
  { id: "weight", label: "Weight" },
  { id: "height", label: "Height" },
  { id: "head-circumference", label: "Head Circumference" },
];
const available = computed(() =>
  choices.filter((item) => (props.kinds ?? ["bmi"]).includes(item.id)),
);
const selected = ref("bmi");
const active = computed(
  () =>
    available.value.find((item) => item.id === selected.value) ??
    available.value[0],
);
const { data, busy, error, reload } = useResource(
  () =>
    `${props.childId}|${props.language}|${props.refreshKey}|${active.value?.id}`,
  () =>
    props.childId && active.value
      ? props.request<ReportFigure>(
          `measurements/growth/${active.value.id}?child_id=${encodeURIComponent(props.childId)}`,
        )
      : Promise.resolve(null),
);
</script>
<template>
  <section v-if="active" class="workspace-panel estimated-bmi">
    <h2>{{ t("WHO reference curves") }}</h2>
    <div
      v-if="available.length > 1"
      class="chart-choices"
      role="group"
      :aria-label="t('Measurements')"
    >
      <button
        v-for="item in available"
        :key="item.id"
        type="button"
        :aria-pressed="active.id === item.id"
        @click="selected = item.id"
      >
        {{ t(item.label) }}
      </button>
    </div>
    <p v-if="active.id === 'bmi'">
      {{
        t(
          "Calculated from weight and height measured up to five days apart. No clinical classification.",
        )
      }}
    </p>
    <p v-if="!childId">{{ t("Select a child to view reports.") }}</p>
    <AsyncState v-else :busy="busy" :error="error" :t="t" @retry="reload">
      <template v-if="data?.data?.length">
        <p v-if="data.reference_missing">
          {{
            t(
              "Choose boy or girl in the child profile to show WHO reference curves.",
            )
          }}
        </p>
        <p v-else>
          {{
            t(
              data.reference_sex === "girl"
                ? "WHO reference: girls, from the child profile."
                : "WHO reference: boys, from the child profile.",
            )
          }}
        </p>
        <p v-if="data.corrected_age">
          {{ t("Percentiles plotted by corrected age") }}
        </p>
        <DataSeriesReport
          :figure="data"
          :report-id="active.id"
          :language="language"
          :days="null"
          :t="t"
        />
      </template>
      <p v-else>{{ t("No records yet.") }}</p>
    </AsyncState>
  </section>
</template>
<style scoped>
.estimated-bmi {
  margin-bottom: 1rem;
  min-width: 0;
}
h2 {
  margin: 0 0 0.5rem;
}
p {
  margin-top: 0.75rem;
  color: var(--muted-foreground);
}
.chart-choices {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
button {
  padding: 0.5rem 0.75rem;
  border: 1px solid var(--border);
  border-radius: 0.5rem;
  background: var(--background);
  color: var(--foreground);
  cursor: pointer;
}
button[aria-pressed="true"] {
  background: var(--primary);
  color: var(--primary-foreground);
}
button:hover {
  border-color: var(--primary);
}
button:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}
</style>
