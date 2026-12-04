<script setup lang="ts">
import { computed, ref } from "vue";
import { downloadReport } from "../../lib/reportExport";
import PdfReports from "./PdfReports.vue";
import CareInsightSections from "./CareInsightSections.vue";
import FeedingSummary from "./FeedingSummary.vue";
import ActivityIcon from "../ActivityIcon.vue";
import DataSeriesReport from "../charts/DataSeriesReport.vue";
import PatternReport from "../charts/PatternReport.vue";
import MilestoneReport from "../charts/MilestoneReport.vue";
import MedicationReport from "../charts/MedicationReport.vue";
import AsyncState from "./AsyncState.vue";
import { Button } from "../ui/button";
import { useResource } from "../../composables/useResource";
import {
  reportGroups,
  reportGroup,
  reportRows,
  plainLabel,
  formatReportValue,
  periodOptions,
  type ReportDefinition,
  type ReportFigure,
} from "../../lib/reports";
import type { Request, Translate } from "../../lib/workspace";
const props = defineProps<{
  request: Request;
  t: Translate;
  childId: string;
  reportId?: string;
  language: string;
  refreshKey: number;
}>();
const group = ref("");
const days = ref<number | null>(30);
const showTable = ref(false);
const reference = ref("auto");
const grouping = ref("type");
const patternReport = computed(() =>
  ["feeding-pattern", "sleep-pattern"].includes(selected.value?.id ?? ""),
);
const medicationReport = computed(
  () => selected.value?.id.startsWith("medication-") ?? false,
);
const growthReport = computed(() =>
  ["weight", "height", "head-circumference", "bmi"].includes(
    selected.value?.id ?? "",
  ),
);
const {
  data: catalog,
  busy,
  error,
  reload,
} = useResource(
  () => props.language + props.refreshKey,
  () => props.request<ReportDefinition[]>("reports"),
);
const selected = computed(() =>
  catalog.value?.find((report) => report.id === props.reportId),
);
const activeGroup = computed(
  () =>
    group.value || (selected.value ? reportGroup(selected.value.id).id : ""),
);
const visible = computed(
  () =>
    catalog.value?.filter(
      (report) =>
        !activeGroup.value || reportGroup(report.id).id === activeGroup.value,
    ) ?? [],
);
const {
  data: figure,
  busy: chartBusy,
  error: chartError,
  reload: reloadChart,
} = useResource(
  () =>
    [
      selected.value?.id,
      props.childId,
      props.language,
      props.refreshKey,
      reference.value,
      grouping.value,
    ].join("|"),
  () =>
    selected.value && selected.value.id !== "feeding-foods" && props.childId
      ? props.request<ReportFigure>(
          `reports/${selected.value.id}?child_id=${encodeURIComponent(props.childId)}&reference=${reference.value}&grouping=${grouping.value}`,
        )
      : Promise.resolve(null),
);
const rows = computed(() => (figure.value ? reportRows(figure.value) : []));
const hasDates = computed(
  () =>
    medicationReport.value ||
    patternReport.value ||
    !figure.value ||
    figure.value.data.some(
      (trace) =>
        Array.isArray(trace.x) &&
        trace.x.some(
          (value: unknown) =>
            typeof value === "string" && /^\d{4}-\d{2}-\d{2}/.test(value),
        ),
    ),
);
const description = computed(() =>
  plainLabel(figure.value?.layout.title?.text ?? figure.value?.layout.title),
);
</script>
<template>
  <section class="reports-workspace">
    <PdfReports
      :request="request"
      :t="t"
      :child-id="childId"
      :language="language"
    />
    <FeedingSummary
      v-if="
        childId &&
        catalog?.some((report) => report.id.startsWith('feeding')) &&
        (!selected || selected.id === 'feeding-foods')
      "
      :request="request"
      :child-id="childId"
      :refresh-key="refreshKey"
      :language="language"
      :t="t"
      :compact="!selected"
    />
    <p class="report-intro">
      {{ t("Explore patterns in feeding, sleep, growth and daily care.") }}
    </p>
    <AsyncState :busy="busy" :error="error" :t="t" @retry="reload">
      <nav class="report-categories" :aria-label="t('Report topics')">
        <button
          :aria-pressed="!activeGroup || activeGroup === 'all'"
          @click="
            group = '';
            if (selected) group = 'all';
          "
          :class="{ selected: !activeGroup || activeGroup === 'all' }"
        >
          {{ t("All reports") }}
        </button>
        <button
          v-for="topic in reportGroups.filter((topic) =>
            catalog?.some((report) => reportGroup(report.id).id === topic.id),
          )"
          :key="topic.id"
          :aria-pressed="activeGroup === topic.id"
          :class="{ selected: activeGroup === topic.id }"
          @click="group = topic.id"
        >
          <ActivityIcon :kind="topic.icon" :size="20" />{{ t(topic.label) }}
        </button>
      </nav>
      <div v-if="!selected && !activeGroup" class="report-topic-grid">
        <section
          v-for="topic in reportGroups.filter((topic) =>
            catalog?.some((report) => reportGroup(report.id).id === topic.id),
          )"
          :key="topic.id"
          class="workspace-panel report-topic"
        >
          <h2>
            <ActivityIcon :kind="topic.icon" :size="21" />{{ t(topic.label) }}
          </h2>
          <a
            v-for="report in catalog?.filter(
              (report) => reportGroup(report.id).id === topic.id,
            )"
            :key="report.id"
            :href="'#/reports/' + report.id"
            >{{ report.label }}<span aria-hidden="true">→</span></a
          >
        </section>
      </div>
      <div v-else class="report-picker">
        <a
          v-for="report in activeGroup === 'all' ? catalog : visible"
          :key="report.id"
          :href="'#/reports/' + report.id"
          :aria-current="selected?.id === report.id ? 'page' : undefined"
          :class="{ selected: selected?.id === report.id }"
          >{{ report.label }}</a
        >
      </div>
      <p v-if="!catalog?.length" class="workspace-empty">
        {{ t("No reports available.") }}
      </p>
      <p v-else-if="!selected" class="workspace-empty">
        {{ t("Choose a report to explore your records.") }}
      </p>
      <section
        v-else-if="selected.id !== 'feeding-foods'"
        class="workspace-panel report-panel"
      >
        <header class="report-heading">
          <div>
            <p class="eyebrow">{{ t(reportGroup(selected.id).label) }}</p>
            <h2>{{ selected.label }}</h2>
            <p
              v-if="description && description !== selected.label"
              class="report-description"
            >
              {{ description }}
            </p>
          </div>
          <div
            v-if="hasDates"
            class="report-periods"
            role="group"
            :aria-label="t('Period')"
          >
            <button
              v-for="period in periodOptions(t)"
              :key="String(period.days)"
              :aria-pressed="days === period.days"
              :class="{ selected: days === period.days }"
              @click="days = period.days"
            >
              {{ period.label }}
            </button>
          </div>
        </header>
        <div
          v-if="growthReport"
          class="report-periods report-options"
          role="group"
          :aria-label="t('WHO reference curves')"
        >
          <span>{{ t("WHO reference curves") }}</span>
          <button
            v-for="option in [
              { value: 'auto', label: 'Use child profile' },
              { value: 'off', label: 'Off' },
            ]"
            :key="option.value"
            :aria-pressed="reference === option.value"
            :class="{ selected: reference === option.value }"
            @click="reference = option.value"
          >
            {{ t(option.label) }}
          </button>
        </div>
        <p
          v-if="growthReport && reference === 'auto'"
          class="report-description"
        >
          <template v-if="figure?.reference_missing">
            {{
              t(
                "Choose boy or girl in the child profile to show WHO reference curves.",
              )
            }}
            <a :href="'#/entries/children/' + childId + '?edit=true'">{{
              t("Edit child profile")
            }}</a>
          </template>
          <template v-else-if="figure?.reference_sex">{{
            t(
              figure.reference_sex === "girl"
                ? "WHO reference: girls, from the child profile."
                : "WHO reference: boys, from the child profile.",
            )
          }}</template>
        </p>
        <div
          v-if="selected.id === 'feeding-amounts'"
          class="report-periods report-options"
          role="group"
          :aria-label="t('Group feeding amounts')"
        >
          <button
            v-for="option in [
              { value: 'type', label: 'By type' },
              { value: 'occurrence', label: 'By occurrence' },
            ]"
            :key="option.value"
            :aria-pressed="grouping === option.value"
            :class="{ selected: grouping === option.value }"
            @click="grouping = option.value"
          >
            {{ t(option.label) }}
          </button>
        </div>
        <p v-if="selected.id === 'bmi'" class="report-description">
          {{
            t(
              "Calculated from weight and height measured up to five days apart. No clinical classification.",
            )
          }}
        </p>
        <p v-if="!childId" class="workspace-empty">
          {{ t("Select a child to view reports.") }}
        </p>
        <AsyncState
          v-else
          :busy="chartBusy"
          :error="chartError"
          :t="t"
          @retry="reloadChart"
        >
          <div v-if="figure?.unconverted?.length" class="report-description">
            <p>
              {{
                t(
                  "These measurements need a known unit and a valid value before they can appear in reports. Edit the original record to complete it.",
                )
              }}
            </p>
            <table>
              <thead>
                <tr>
                  <th>{{ t("Date") }}</th>
                  <th>{{ t("Value") }}</th>
                  <th>{{ t("Unit") }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(record, index) in figure.unconverted" :key="index">
                  <td>{{ formatReportValue(record.date, language) }}</td>
                  <td>{{ formatReportValue(record.value, language) }}</td>
                  <td>{{ record.unit }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-if="figure" class="workspace-actions report-export">
            <Button
              variant="outline"
              @click="downloadReport(figure, language, t)"
              >{{ t("Export all data") }}</Button
            >
          </div>
          <CareInsightSections
            v-if="figure?.insights?.length"
            :sections="figure.insights"
          />
          <MilestoneReport
            v-if="selected.id === 'milestones-achieved' && figure"
            :records="figure.milestones ?? []"
            :days="days"
            :language="language"
            :t="t"
          />
          <MedicationReport
            v-else-if="medicationReport && figure"
            :groups="figure.medications ?? []"
            :treatment-access="figure.treatment_access ?? false"
            :intervals="selected.id === 'medication-intervals'"
            :days="days"
            :language="language"
            :t="t"
          />
          <PatternReport
            v-else-if="patternReport && figure"
            :blocks="figure.blocks ?? []"
            :days="days"
            :language="language"
            :t="t"
          />
          <template v-else-if="figure?.data.length">
            <DataSeriesReport
              :key="selected.id + childId"
              :figure="figure"
              :report-id="selected.id"
              :language="language"
              :days="days"
              :t="t"
            />
            <p class="report-description">
              {{
                t(
                  "Periods end at the latest record. Select a bar or point for details.",
                )
              }}
            </p>
            <Button
              variant="ghost"
              :aria-expanded="showTable"
              @click="showTable = !showTable"
              >{{
                t(showTable ? "Hide data table" : "View data table")
              }}</Button
            >
            <div
              v-if="showTable"
              class="report-table"
              tabindex="0"
              :aria-label="t('Report data')"
            >
              <table>
                <caption>
                  {{
                    t("All records")
                  }}
                </caption>
                <thead>
                  <tr>
                    <th scope="col">{{ t("Series") }}</th>
                    <th scope="col">{{ t("Date") }}</th>
                    <th scope="col">{{ t("Value") }}</th>
                    <th scope="col">{{ t("Details") }}</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(row, index) in rows" :key="index">
                    <td>{{ row.series }}</td>
                    <td>{{ formatReportValue(row.x, language) }}</td>
                    <td>{{ formatReportValue(row.y, language) }}</td>
                    <td>{{ row.detail }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </template>
          <p v-else class="workspace-empty">
            {{ t("There is not enough data to generate this report.") }}
          </p>
        </AsyncState>
      </section>
    </AsyncState>
  </section>
</template>
<style scoped>
.report-topic-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 1rem;
  margin-bottom: 1.5rem;
}
.report-topic h2 {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 1rem;
  margin: 0 0 0.75rem;
}
.report-topic a {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.65rem 0;
  border-top: 1px solid var(--border);
  color: var(--foreground);
  text-decoration: none;
  font-size: 0.875rem;
}
.report-topic a:hover {
  color: var(--primary);
}
.report-topic a:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}
@media (max-width: 600px) {
  .report-topic-grid {
    grid-template-columns: 1fr;
  }
}

.report-options {
  align-items: center;
  margin-bottom: 1rem;
}
.sleep-legend {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}
.awake-dot,
.asleep-dot {
  width: 0.7rem;
  height: 0.7rem;
  border-radius: 50%;
  background: var(--primary);
}
.asleep-dot {
  background: var(--report-series-1);
}
.reports-workspace {
  min-width: 0;
  --report-series-1: #a65b22;
  --report-series-2: #6b60b9;
  --report-series-3: #287a96;
  --report-series-4: #a94369;
  --report-series-5: #66752c;
}
:global([data-theme="dark"] .reports-workspace) {
  --report-series-1: #e8a264;
  --report-series-2: #afa2ee;
  --report-series-3: #70c5dd;
  --report-series-4: #e995b2;
  --report-series-5: #b3c774;
}
.report-intro,
.report-description {
  color: var(--muted-foreground);
  margin: 0 0 1rem;
}
.report-categories,
.report-picker,
.report-periods {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.report-categories {
  margin: 1.5rem 0 1rem;
}
.report-categories button {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
}
.report-categories button,
.report-periods button,
.report-picker a {
  border: 1px solid var(--border);
  border-radius: 0.65rem;
  background: var(--card);
  padding: 0.65rem 0.85rem;
  color: var(--foreground);
  font-size: 0.875rem;
}
.report-picker a {
  text-decoration: none;
}
.report-picker {
  margin-bottom: 1.5rem;
}
.report-categories .selected,
.report-picker .selected,
.report-periods .selected {
  background: var(--accent);
  color: var(--primary);
  border-color: var(--primary);
}
.report-categories button:hover,
.report-picker a:hover,
.report-periods button:hover {
  background: var(--muted);
}
.report-panel {
  min-width: 0;
  overflow: hidden;
}
.report-heading {
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
}
.report-heading h2 {
  font-size: 1.3rem;
  margin: 0.25rem 0 0.75rem;
}
.report-periods {
  align-content: flex-start;
}
.report-table {
  overflow: auto;
  max-height: 420px;
  margin-top: 1rem;
}
.report-table table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
}
.report-table th,
.report-table td {
  padding: 0.65rem;
  border-bottom: 1px solid var(--border);
}
@media (max-width: 600px) {
  .report-heading {
    display: block;
  }
  .report-periods {
    margin-bottom: 1rem;
  }
}
</style>
