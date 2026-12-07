<script setup lang="ts">
import { ref, watch, onUnmounted } from "vue";
import { useResource } from "../../composables/useResource";
import { ApiError, type Request, type Translate } from "../../lib/workspace";
import { Button } from "../ui/button";
import AsyncState from "./AsyncState.vue";
const props = defineProps<{
  request: Request;
  t: Translate;
  childId: string;
  language: string;
}>();
interface PdfReport {
  id: string;
  days: number;
  end_date: string;
  status: string;
  theme?: string;
}
interface ReportList {
  languages: { code: string; label: string }[];
  enabled: boolean;
  today: string;
  reports: PdfReport[];
}
const reportLanguage = ref(
  props.language.toLowerCase() === "en"
    ? "en-us"
    : props.language.toLowerCase(),
);
const days = ref(30),
  theme = ref("current"),
  endDate = ref(""),
  sending = ref(false),
  failure = ref("");
const { data, busy, error, reload } = useResource(
  () => props.childId + props.language,
  () =>
    props.childId
      ? props.request<ReportList>(
          `pdf-reports?child_id=${encodeURIComponent(props.childId)}`,
        )
      : Promise.resolve(null),
  true,
);
watch(
  () => data.value?.today,
  (today) => {
    if (today && !endDate.value) endDate.value = today;
  },
);
let timer: ReturnType<typeof setTimeout> | undefined;
watch(
  () => data.value,
  (value) => {
    clearTimeout(timer);
    if (
      value?.enabled &&
      value.reports.some((r) =>
        ["queued", "analyzing", "rendering"].includes(r.status),
      )
    )
      timer = setTimeout(reload, 5000);
  },
);
onUnmounted(() => clearTimeout(timer));
const labels: Record<string, string> = {
  queued: "Queued",
  analyzing: "Analyzing records",
  rendering: "Building PDF",
  ready: "Ready to download",
  failed: "Report generation failed. Please try again.",
};
async function generate() {
  if (sending.value || !props.childId || !data.value?.enabled || !endDate.value)
    return;
  sending.value = true;
  failure.value = "";
  const child = props.childId;
  try {
    await props.request("pdf-reports", {
      child_id: Number(child),
      days: days.value,
      end_date: endDate.value,
      language: reportLanguage.value,
      theme: theme.value,
    });
    if (child === props.childId) await reload();
  } catch (error) {
    failure.value =
      error instanceof ApiError
        ? (error.fields.__all__?.[0] ??
          props.t("Unable to generate the report."))
        : props.t("Unable to generate the report.");
  } finally {
    sending.value = false;
  }
}
function dateLabel(value: string) {
  return new Intl.DateTimeFormat(props.language, {
    dateStyle: "medium",
  }).format(new Date(value + "T12:00:00"));
}
</script>
<template>
  <section
    class="workspace-panel pdf-panel"
    :aria-label="t('PDF care reports')"
  >
    <h2>{{ t("A story of care") }}</h2>
    <p>
      {{
        t(
          "Generate a visual PDF with the meaningful moments and patterns in your records.",
        )
      }}
    </p>
    <p v-if="!childId">{{ t("Select a child to view reports.") }}</p>
    <AsyncState
      v-else
      :busy="busy && !data"
      :error="error"
      :t="t"
      @retry="reload"
    >
      <p v-if="data && !data.enabled">
        {{ t("Report generation is disabled.") }}
      </p>
      <form
        v-if="data?.enabled"
        @submit.prevent="generate"
        class="pdf-controls"
      >
        <fieldset :disabled="sending">
          <legend>{{ t("Period") }}</legend>
          <label
            v-for="option in [
              { days: 7, label: '7 days' },
              { days: 30, label: '30 days' },
              { days: 90, label: '90 days' },
              { days: 180, label: '180 days' },
              { days: 365, label: '365 days (1 year)' },
            ]"
            :key="option.days"
          >
            <input
              type="radio"
              v-model="days"
              :value="option.days"
              name="pdf-period"
            />{{ t(option.label) }}
          </label>
        </fieldset>
        <fieldset :disabled="sending">
          <legend>{{ t("PDF theme") }}</legend>
          <label
            v-for="option in [
              { value: 'current', label: 'Current theme' },
              { value: 'blue', label: 'Blue keepsake' },
              { value: 'pink', label: 'Pink keepsake' },
            ]"
            :key="option.value"
          >
            <input
              type="radio"
              v-model="theme"
              :value="option.value"
              name="pdf-theme"
            />
            {{ t(option.label) }}
          </label>
        </fieldset>
        <label
          >{{ t("End date")
          }}<input
            type="date"
            v-model="endDate"
            :max="data.today"
            required
            :disabled="sending"
        /></label>
        <label
          >{{ t("PDF language")
          }}<select v-model="reportLanguage" :disabled="sending">
            <option
              v-for="language in data.languages"
              :key="language.code"
              :value="language.code"
            >
              {{ language.label }}
            </option>
          </select></label
        >
        <Button type="submit" :disabled="sending || !endDate">{{
          t(sending ? "Requesting report…" : "Generate PDF")
        }}</Button>
      </form>
      <p v-if="failure" role="alert">{{ failure }}</p>
      <div aria-live="polite">
        <ul v-if="data?.reports.length" class="pdf-history">
          <li v-for="report in data.reports" :key="report.id">
            <div>
              <strong>{{ t("Care report") }}</strong>
              <span class="report-theme">
                ·
                {{
                  t(
                    report.theme === "blue"
                      ? "Blue keepsake"
                      : report.theme === "pink"
                        ? "Pink keepsake"
                        : "Current theme",
                  )
                }}</span
              >
              <p>
                {{
                  t("%(days)s days ending %(date)s")
                    .replace(
                      "%(days)s",
                      new Intl.NumberFormat(language).format(report.days),
                    )
                    .replace("%(date)s", dateLabel(report.end_date))
                }}
              </p>
              <span>{{ t(labels[report.status] ?? report.status) }}</span>
            </div>
            <a
              v-if="report.status === 'ready'"
              :href="`/api/v2/pdf-reports/${report.id}/download/`"
              >{{ t("Download PDF") }}</a
            >
          </li>
        </ul>
        <p v-else>{{ t("Your generated PDFs will appear here.") }}</p>
      </div>
    </AsyncState>
  </section>
</template>
<style scoped>
.pdf-panel {
  margin-bottom: 1.5rem;
}
h2 {
  margin: 0 0 0.5rem;
}
p {
  color: var(--muted-foreground);
}
.pdf-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  gap: 1rem;
}
fieldset {
  border: 1px solid var(--border);
  border-radius: 0.6rem;
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  padding: 0.75rem;
}
label {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}
input {
  accent-color: var(--primary);
}
input[type="date"],
select {
  border: 1px solid var(--border);
  border-radius: 0.5rem;
  background: var(--background);
  color: var(--foreground);
  padding: 0.6rem;
}
.pdf-history {
  list-style: none;
  padding: 0;
}
.pdf-history li {
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  align-items: center;
  gap: 1rem;
  padding: 1rem 0;
  border-bottom: 1px solid var(--border);
}
.pdf-history p {
  margin: 0.25rem 0;
}
a {
  color: var(--primary);
  text-decoration: underline;
}
:focus-visible {
  outline: 2px solid var(--ring);
  outline-offset: 3px;
}
:disabled {
  opacity: 0.6;
}
</style>
