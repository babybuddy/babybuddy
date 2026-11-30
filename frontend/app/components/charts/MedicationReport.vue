<script setup lang="ts">
import { computed, ref, watch } from "vue";
import ValueBars from "./ValueBars.vue";
import { formatDuration } from "../../lib/activityCharts";
import { formatReportValue, type MedicationGroup } from "../../lib/reports";
import {
  dailyAdministrations,
  medicationWindow,
} from "../../lib/medicationReports";
import type { Translate } from "../../lib/workspace";
const props = defineProps<{
  groups: MedicationGroup[];
  intervals: boolean;
  days: number | null;
  language: string;
  t: Translate;
  treatmentAccess: boolean;
}>();
const groups = computed(() => medicationWindow(props.groups, props.days));
const selected = ref("");
const day = ref("");
const active = computed(
  () =>
    groups.value.find((group) => group.id === selected.value) ??
    groups.value[0],
);
const records = computed(() => groups.value.flatMap((group) => group.records));
const number = (value: number) =>
  new Intl.NumberFormat(props.language, { maximumFractionDigits: 4 }).format(
    value,
  );
const instant = (value: string) => formatReportValue(value, props.language);
const rows = computed(() =>
  !active.value
    ? []
    : props.intervals
      ? active.value.records
          .filter((record) => record.interval_seconds !== null)
          .map((record) => ({
            id: String(record.id),
            label: instant(record.at),
            detail:
              props.t("Previous administration") +
              ": " +
              instant(record.previous_at!),
            value: record.interval_seconds!,
            display: formatDuration(
              record.interval_seconds! * 1000,
              props.language,
            ),
          }))
      : dailyAdministrations(active.value).map((item) => ({
          id: item.day,
          label: instant(item.day),
          value: item.count,
          display: number(item.count),
        })),
);
const details = computed(
  () =>
    active.value?.records.filter(
      (record) =>
        !day.value ||
        (props.intervals
          ? String(record.id) === day.value
          : record.at.slice(0, 10) === day.value),
    ) ?? [],
);
watch(
  () => [props.groups, props.days, props.intervals, selected.value],
  () => {
    day.value = "";
  },
);
</script>
<template>
  <section class="medication-report">
    <p class="report-note">
      {{
        t(
          "Based on actual administrations. Confirmed calendar doses are linked to their treatment; standalone records remain separate.",
        )
      }}
    </p>
    <div class="medication-summary">
      <div>
        <span>{{ t("Recorded administrations") }}</span
        ><strong>{{ number(records.length) }}</strong>
      </div>
      <div>
        <span>{{ t("With a scheduled time") }}</span
        ><strong>{{
          number(records.filter((record) => record.scheduled_at).length)
        }}</strong>
      </div>
      <div>
        <span>{{ t("Medication histories") }}</span
        ><strong>{{ number(groups.length) }}</strong>
      </div>
    </div>
    <div
      class="medication-tabs"
      role="group"
      :aria-label="t('Medication histories')"
    >
      <button
        v-for="group in groups"
        :key="group.id"
        :aria-pressed="active?.id === group.id"
        @click="selected = group.id"
      >
        {{ group.name }}
        <small>{{
          group.treatment_id
            ? t("Treatment") + " #" + group.treatment_id
            : t("Standalone records")
        }}</small>
      </button>
    </div>
    <template v-if="active">
      <header class="medication-heading">
        <div>
          <h3>
            {{
              t(
                intervals
                  ? "Time between administrations of this medication"
                  : "Administrations recorded per day",
              )
            }}
          </h3>
          <p>
            {{
              t(
                intervals
                  ? "Each bar compares consecutive administrations in this history. Different treatments are never combined."
                  : "Each bar counts actual administrations of this medication on that day. Select a day to see doses and times.",
              )
            }}
          </p>
        </div>
        <a
          v-if="active.treatment_id"
          :href="'#/entries/treatments/' + active.treatment_id"
          >{{ t("View treatment") }}</a
        >
      </header>
      <ValueBars
        v-if="rows.length"
        :rows="rows"
        :label="active.name"
        :selected="day"
        @select="day = day === $event ? '' : $event"
      />
      <p v-else class="report-note">
        {{
          t(
            "At least two administrations of the same medication are needed to compare intervals.",
          )
        }}
      </p>
      <p class="report-note">
        {{
          t(
            "A missing confirmation does not prove that a dose was not given. No recommended interval is inferred from these records.",
          )
        }}
      </p>
      <div class="dose-history">
        <h3>{{ t("Administration details") }}</h3>
        <article v-for="record in details" :key="record.id" class="dose-record">
          <div>
            <strong
              >{{ number(Number(record.dosage)) }} {{ record.unit }}</strong
            >
            <p>{{ t("Administered") }}: {{ instant(record.at) }}</p>
            <small v-if="record.scheduled_at"
              >{{ t("Scheduled") }}: {{ instant(record.scheduled_at) }}</small
            ><small v-else>{{
              t(
                treatmentAccess
                  ? "No linked treatment"
                  : "Treatment details are not available with your permissions.",
              )
            }}</small>
          </div>
          <a :href="'#/entries/medication/' + record.id">{{
            t("View record")
          }}</a>
        </article>
      </div>
    </template>
    <p v-else class="report-note">
      {{ t("No administrations recorded in this period.") }}
    </p>
  </section>
</template>
<style scoped>
.medication-summary {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.75rem;
  margin: 1.25rem 0;
}
.medication-summary > div {
  padding: 1rem;
  border: 1px solid var(--border);
  border-radius: 1rem;
  background: var(--muted);
}
.medication-summary span {
  color: var(--muted-foreground);
  font-size: 0.8rem;
}
.medication-summary strong {
  display: block;
  font-size: 1.8rem;
  color: var(--primary);
  margin-top: 0.35rem;
}
.report-note,
.medication-heading p {
  color: var(--muted-foreground);
  font-size: 0.875rem;
  line-height: 1.6;
}
.medication-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  margin-bottom: 1.5rem;
}
.medication-tabs button {
  border: 1px solid var(--border);
  padding: 0.75rem 1rem;
  border-radius: 0.75rem;
  background: var(--card);
  color: var(--foreground);
  text-align: left;
}
.medication-tabs button[aria-pressed="true"] {
  border-color: var(--primary);
  background: var(--accent);
}
.medication-tabs small {
  display: block;
  color: var(--muted-foreground);
  margin-top: 0.25rem;
}
.medication-heading,
.dose-record {
  display: flex;
  gap: 1rem;
  justify-content: space-between;
  align-items: center;
}
h3 {
  font-size: 1rem;
  margin: 0 0 0.4rem;
}
.dose-history {
  margin-top: 1.5rem;
}
.dose-record {
  padding: 1rem 0;
  border-bottom: 1px solid var(--border);
}
.dose-record p {
  margin: 0.35rem 0;
  font-size: 0.875rem;
}
.dose-record small {
  color: var(--muted-foreground);
}
a {
  color: var(--primary);
  font-size: 0.85rem;
  white-space: nowrap;
}
button:focus-visible,
a:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 3px;
}
@media (max-width: 600px) {
  .medication-summary {
    grid-template-columns: 1fr;
    gap: 0.5rem;
  }
  .medication-summary > div {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .medication-summary strong {
    margin: 0;
    font-size: 1.5rem;
  }
  .medication-heading {
    display: block;
  }
}
</style>
