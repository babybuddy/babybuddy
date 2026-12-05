<script setup lang="ts">
import { computed, ref } from "vue";
import { ChevronLeft, ChevronRight } from "lucide-vue-next";
import { Button } from "../ui/button";
import AsyncState from "./AsyncState.vue";
import CalendarMonthGrid from "./CalendarMonthGrid.vue";
import AgendaEntry from "./AgendaEntry.vue";
import { useResource } from "../../composables/useResource";
import { useAutoRefresh } from "../../composables/useAutoRefresh";
import { dayKey } from "../../lib/records";
import {
  shiftMonth,
  monthLabel,
  initialCalendarDay,
  type CalendarData,
} from "../../lib/calendar";
import {
  localDate,
  type Request,
  type Translate,
  type Resource,
} from "../../lib/workspace";
const props = defineProps<{
  request: Request;
  t: Translate;
  childId: string;
  language: string;
  timeZone: string;
  serverNow: string;
  initialDay?: string;
  resources: Resource[];
  refreshKey: number;
}>();
const today = computed(() => dayKey(props.serverNow, props.timeZone));
const selected = ref(initialCalendarDay(props.initialDay, today.value));
const month = ref(selected.value.slice(0, 7)),
  editing = ref(false);
const { data, busy, error, reload } = useResource(
  () =>
    [
      month.value,
      props.childId,
      props.language,
      props.timeZone,
      props.refreshKey,
    ].join("|"),
  () =>
    props.request<CalendarData>(
      "calendar?year=" +
        month.value.slice(0, 4) +
        "&month=" +
        Number(month.value.slice(5)) +
        (props.childId ? "&child_id=" + encodeURIComponent(props.childId) : ""),
    ),
);
useAutoRefresh(() => (editing.value ? 0 : 60), reload);
const selectedDay = computed(() =>
  data.value?.days.find((day) => day.date === selected.value),
);
function move(offset: number) {
  month.value = shiftMonth(month.value, offset);
  selected.value = month.value + "-01";
  editing.value = false;
}
function goToday() {
  month.value = today.value.slice(0, 7);
  selected.value = today.value;
  editing.value = false;
}
function select(day: string) {
  selected.value = day;
  editing.value = false;
}
const canAddEvent = computed(() =>
  props.resources.some((item) => item.kind === "events" && item.can_add),
);
const canAddTreatment = computed(() =>
  props.resources.some((item) => item.kind === "treatments" && item.can_add),
);
</script>
<template>
  <section class="calendar-workspace">
    <div class="workspace-toolbar">
      <div class="workspace-actions">
        <Button
          variant="outline"
          :aria-label="t('Previous month')"
          @click="move(-1)"
          ><ChevronLeft
        /></Button>
        <h2 aria-live="polite">{{ monthLabel(month, language) }}</h2>
        <Button variant="outline" :aria-label="t('Next month')" @click="move(1)"
          ><ChevronRight
        /></Button>
        <Button variant="outline" @click="goToday">{{ t("Today") }}</Button>
      </div>
      <div class="workspace-actions">
        <Button
          v-if="canAddEvent"
          as="a"
          :href="
            '#/entries/events/new' + (childId ? '?child_id=' + childId : '')
          "
          >{{ t("New event") }}</Button
        >
        <Button
          v-if="canAddTreatment"
          as="a"
          variant="outline"
          :href="
            '#/entries/treatments/new' + (childId ? '?child_id=' + childId : '')
          "
          >{{ t("New treatment") }}</Button
        >
      </div>
    </div>
    <AsyncState :busy="busy" :error="error" :t="t" @retry="reload">
      <template v-if="data">
        <CalendarMonthGrid
          :days="data.days"
          :selected="selected"
          :today="today"
          :language="language"
          :t="t"
          @select="select"
        />
        <section
          class="workspace-panel calendar-agenda"
          :aria-label="t('Daily agenda')"
        >
          <div class="workspace-toolbar">
            <h2>{{ localDate(selected, language, timeZone) }}</h2>
            <Button variant="outline" @click="reload">{{
              t("Refresh")
            }}</Button>
          </div>
          <p
            v-if="
              !selectedDay ||
              (!selectedDay.events.length && !selectedDay.doses.length)
            "
            class="workspace-muted"
          >
            {{ t("Nothing scheduled for this day.") }}
          </p>
          <template v-if="selectedDay">
            <h3 v-if="selectedDay.events.length">{{ t("Events") }}</h3>
            <AgendaEntry
              v-for="item in selectedDay.events"
              :key="'event-' + item.id"
              :item="item"
              kind="events"
              :request="request"
              :t="t"
              :language="language"
              :time-zone="timeZone"
            />
            <h3 v-if="selectedDay.doses.length">{{ t("Medication doses") }}</h3>
            <AgendaEntry
              v-for="item in selectedDay.doses"
              :key="'dose-' + item.id"
              :item="item"
              kind="doses"
              :request="request"
              :t="t"
              :language="language"
              :time-zone="timeZone"
              @changed="reload"
              @editing="editing = $event"
            />
          </template>
        </section>
      </template>
    </AsyncState>
  </section>
</template>
