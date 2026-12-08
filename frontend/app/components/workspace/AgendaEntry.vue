<script setup lang="ts">
import ActivityIcon from "../ActivityIcon.vue";
import DoseConfirmation from "./DoseConfirmation.vue";
import { localDate, type Request, type Translate } from "../../lib/workspace";
import type { AgendaItem } from "../../lib/calendar";
defineProps<{
  item: AgendaItem;
  kind: "events" | "doses";
  request: Request;
  t: Translate;
  language: string;
  timeZone: string;
}>();
defineEmits<{ changed: []; editing: [value: boolean] }>();
</script>
<template>
  <article class="agenda-entry">
    <header>
      <ActivityIcon :kind="kind === 'events' ? 'events' : 'medication'" />
      <a :href="item.href"
        ><strong>{{ item.title }}</strong></a
      >
    </header>
    <p>
      <span v-if="kind === 'doses'"
        >{{
          t(
            item.unscheduled
              ? "Time Taken"
              : item.as_needed
                ? "As-needed reminder"
                : "Scheduled time",
          )
        }}:
      </span>
      <time :datetime="item.at">{{
        localDate(item.at, language, timeZone)
      }}</time>
      <span v-if="item.end">
        — {{ localDate(item.end, language, timeZone) }}</span
      >
    </p>
    <p class="workspace-muted">{{ item.child }}</p>
    <p v-if="item.detail">{{ item.detail }}</p>
    <DoseConfirmation
      v-if="kind === 'doses'"
      :item="item"
      :request="request"
      :t="t"
      :language="language"
      :time-zone="timeZone"
      @changed="$emit('changed')"
      @editing="$emit('editing', $event)"
    />
  </article>
</template>
