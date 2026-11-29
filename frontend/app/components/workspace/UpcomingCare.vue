<script setup lang="ts">
import { ref } from "vue";
import AgendaEntry from "./AgendaEntry.vue";
import type { AgendaItem } from "../../lib/calendar";
import { useResource } from "../../composables/useResource";
import { useAutoRefresh } from "../../composables/useAutoRefresh";
import type { Request, Translate } from "../../lib/workspace";
import ActivityIcon from "../ActivityIcon.vue";
import AsyncState from "./AsyncState.vue";
interface Upcoming {
  server_now: string;
  until: string;
  events: AgendaItem[];
  doses: AgendaItem[];
}
const props = defineProps<{
  request: Request;
  childId: string;
  refreshKey: string;
  language: string;
  timeZone: string;
  t: Translate;
  medicationOnly?: boolean;
}>();
const editing = ref(false);
const { data, busy, error, reload } = useResource(
  () => props.childId + props.refreshKey + Boolean(props.medicationOnly),
  () =>
    props.request<Upcoming>(
      "upcoming" +
        (props.childId
          ? "?child_id=" + encodeURIComponent(props.childId)
          : "") +
        (props.medicationOnly
          ? (props.childId ? "&" : "?") + "dose_days=3"
          : ""),
    ),
);
useAutoRefresh(() => (editing.value ? 0 : 60), reload);
const groups = [
  { key: "events", title: "Events in the next 3 days", icon: "events" },
  { key: "doses", title: "Today’s medication doses", icon: "medication" },
] as const;
</script>
<template>
  <section
    class="upcoming-care"
    :aria-label="t(medicationOnly ? 'Next doses' : 'Upcoming care')"
  >
    <h2>{{ t(medicationOnly ? "Next 3 days" : "Upcoming care") }}</h2>
    <AsyncState :busy="busy" :error="error" :t="t" @retry="reload"
      ><div
        v-if="data"
        :class="medicationOnly ? 'medication-agenda' : 'resource-grid'"
      >
        <section
          v-for="group in groups.filter(
            (item) => !medicationOnly || item.key === 'doses',
          )"
          :key="group.key"
          class="workspace-panel"
        >
          <h3>
            <ActivityIcon :kind="group.icon" />{{
              t(medicationOnly ? "Next doses" : group.title)
            }}
          </h3>
          <p v-if="!data[group.key].length" class="workspace-muted">
            {{
              t(
                group.key === "doses" && !medicationOnly
                  ? "Nothing scheduled for today."
                  : "Nothing scheduled in the next 3 days.",
              )
            }}
          </p>
          <ul v-else class="upcoming-list">
            <li v-for="item in data[group.key]" :key="item.id">
              <AgendaEntry
                :item="item"
                :kind="group.key"
                :request="request"
                :t="t"
                :language="language"
                :time-zone="timeZone"
                @changed="reload"
                @editing="editing = $event"
              />
            </li>
          </ul>
        </section></div
    ></AsyncState>
  </section>
</template>
