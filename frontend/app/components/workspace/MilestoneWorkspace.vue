<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button } from "../ui/button";
import ActivityIcon from "../ActivityIcon.vue";
import AsyncState from "./AsyncState.vue";
import { useResource } from "../../composables/useResource";
import { dayKey } from "../../lib/records";
import {
  localDate,
  interpolate,
  type Request,
  type Translate,
} from "../../lib/workspace";
import type { MilestonePage, MilestoneRow } from "../../lib/milestones";
const props = defineProps<{
  childId: string;
  request: Request;
  t: Translate;
  language: string;
  timeZone: string;
  serverNow: string;
  refreshKey: number;
  canCreate?: boolean;
}>();
const today = computed(() => dayKey(props.serverNow, props.timeZone));
const selected = ref(today.value);
const saving = ref(false),
  saveError = ref(false);
const earlierCode = ref(""),
  earlierDay = ref("");
const context = computed(() =>
  [
    props.childId,
    selected.value,
    props.language,
    props.timeZone,
    props.refreshKey,
  ].join("|"),
);
const { data, busy, error, reload } = useResource(
  () => context.value,
  () =>
    props.childId && selected.value
      ? props.request<MilestonePage>(
          "milestones?child_id=" +
            encodeURIComponent(props.childId) +
            "&day=" +
            selected.value,
        )
      : Promise.resolve(null),
);
watch(context, () => {
  saveError.value = false;
  earlierCode.value = "";
});
const format = (value: string) =>
  localDate(value, props.language, props.timeZone);
const labels: Record<string, string> = {
  assessment_band: "Assessment age band",
  achievement_window: "Achievement window",
  by_age: "Expected by",
  at_age: "Age reference",
  guidance_band: "Guidance age band",
};
const statuses = {
  expected: "Expected",
  overdue: "Past reference period — not yet recorded",
  achieved: "Achieved",
};
async function toggle(row: MilestoneRow, day = selected.value) {
  saving.value = true;
  saveError.value = false;
  const original = context.value;
  try {
    await props.request("milestones/observation", {
      child_id: Number(props.childId),
      code: row.code,
      day,
      achieved: row.status !== "achieved",
    });
    if (context.value === original) {
      earlierCode.value = "";
      await reload();
    }
  } catch {
    if (context.value === original) saveError.value = true;
  } finally {
    saving.value = false;
  }
}
</script>
<template>
  <section class="milestone-workspace">
    <h1>
      <ActivityIcon kind="milestones" :size="26" />
      {{ t("Developmental milestones") }}
    </h1>
    <div v-if="canCreate" class="workspace-actions">
      <Button as="a" href="#/milestones/new">{{ t("New milestone") }}</Button>
    </div>
    <p class="workspace-notice">
      {{
        t(
          "Reference periods guide observation and do not diagnose developmental delay.",
        )
      }}
    </p>
    <div class="workspace-toolbar">
      <label class="workspace-field"
        >{{ t("Tracking date") }}
        <input
          aria-describedby="milestone-date-help"
          v-model="selected"
          type="date"
          min="1901-01-01"
          max="9997-12-31"
          :disabled="saving"
        />
      </label>
      <Button variant="outline" :disabled="saving" @click="selected = today">{{
        t("Today")
      }}</Button>
    </div>
    <p id="milestone-date-help" class="workspace-notice">
      {{
        t(
          "This date determines the milestones shown and the date saved when you mark an achievement.",
        )
      }}
    </p>
    <p v-if="!childId" class="workspace-empty">
      {{ t("Select a child to view developmental milestones.") }}
    </p>
    <p v-else-if="!selected" class="workspace-empty">
      {{ t("Choose an observation date.") }}
    </p>
    <AsyncState v-else :busy="busy" :error="error" :t="t" @retry="reload">
      <template v-if="data">
        <p>
          {{
            interpolate(
              t(
                "Showing {start} to {end}, plus earlier unrecorded milestones.",
              ),
              {
                start: format(data.window_start),
                end: format(data.window_end),
              },
            )
          }}
        </p>
        <p v-if="selected > today" class="workspace-notice">
          {{
            t(
              "Future dates are available for planning. Record achievements on or before today.",
            )
          }}
        </p>
        <p v-if="selected < data.birth_date" class="workspace-notice">
          {{ t("The selected date is before this child was born.") }}
        </p>
        <p v-if="saveError" role="alert" class="workspace-alert">
          {{ t("Unable to save the milestone. Please try again.") }}
        </p>
        <p v-if="!data.items.length" class="workspace-empty">
          {{ t("No milestones in this window for the available references.") }}
        </p>
        <ol class="milestone-list" aria-live="polite">
          <li
            v-for="row in data.items"
            :key="row.code"
            class="workspace-panel milestone-card"
            :class="{ 'milestone-overdue': row.status === 'overdue' }"
            :data-code="row.code"
          >
            <div>
              <p class="milestone-status">{{ t(statuses[row.status]) }}</p>
              <h2>{{ row.text }}</h2>
              <p v-if="row.description">{{ row.description }}</p>
              <p>
                <a
                  v-if="row.source_url"
                  :href="row.source_url"
                  target="_blank"
                  rel="noopener noreferrer"
                  >{{ row.source }}</a
                ><span v-else>{{ row.source }}</span>
              </p>
              <p>
                {{ t(labels[row.reference_type]!) }}:
                <template v-if="row.starts_on"
                  >{{ format(row.starts_on) }} – </template
                >{{ format(row.expected_on) }}
              </p>
              <p v-if="row.achieved_on">
                {{
                  interpolate(t("Recorded on {date}"), {
                    date: format(row.achieved_on),
                  })
                }}
              </p>
              <p v-if="row.achieved_on && row.achieved_on > selected">
                {{
                  t("This achievement was recorded after the selected date.")
                }}
              </p>
            </div>
            <div v-if="earlierCode === row.code" class="workspace-field">
              <label
                >{{ t("First seen on")
                }}<input
                  v-model="earlierDay"
                  type="date"
                  :min="data.birth_date"
                  :max="today"
                  :disabled="saving"
              /></label>
              <Button
                :disabled="saving || !earlierDay"
                @click="toggle(row, earlierDay)"
                >{{ t("Save earlier observation") }}</Button
              >
              <Button
                variant="ghost"
                :disabled="saving"
                @click="earlierCode = ''"
                >{{ t("Cancel") }}</Button
              >
            </div>
            <div v-else class="workspace-actions">
              <Button
                v-if="!row.achieved_on && data.can_mark"
                variant="outline"
                :disabled="saving"
                :aria-label="
                  interpolate(t('Seen before: {milestone}'), {
                    milestone: row.text,
                  })
                "
                @click="
                  earlierCode = row.code;
                  earlierDay = '';
                "
                >{{ t("Seen before") }}</Button
              >
              <Button
                v-if="
                  !(row.achieved_on && row.achieved_on > selected) &&
                  (row.status === 'achieved' ? data.can_clear : data.can_mark)
                "
                :disabled="
                  saving || selected > today || selected < data.birth_date
                "
                variant="outline"
                :aria-label="
                  interpolate(
                    t(
                      row.status === 'achieved'
                        ? 'Undo achievement: {milestone}'
                        : 'Mark as achieved: {milestone}',
                    ),
                    { milestone: row.text },
                  )
                "
                @click="toggle(row)"
                >{{
                  t(
                    row.status === "achieved"
                      ? "Undo achievement"
                      : "Mark as achieved",
                  )
                }}</Button
              >
            </div>
          </li>
        </ol>
        <p class="workspace-notice">
          {{
            t(
              "Initial catalog: Brazil up to 6 months, WHO motor milestones, CDC at 4 and 6 months, and selected UNICEF and Australian references.",
            )
          }}
        </p>
      </template>
    </AsyncState>
  </section>
</template>
<style scoped>
.milestone-workspace {
  display: grid;
  gap: 1rem;
}
h1 {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}
.milestone-list {
  display: grid;
  gap: 1rem;
  padding: 0;
  margin: 0;
  list-style: none;
}
.milestone-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}
.milestone-card h2 {
  font-size: 1.1rem;
}
.milestone-card p {
  margin: 0.35rem 0;
}
.milestone-card a {
  text-decoration: underline;
}
.milestone-status {
  font-weight: 700;
}
.milestone-overdue {
  border-color: var(--destructive);
}
.milestone-overdue .milestone-status,
.milestone-overdue h2 {
  color: var(--destructive);
}
@media (max-width: 640px) {
  .milestone-card {
    align-items: stretch;
    flex-direction: column;
  }
}
</style>
