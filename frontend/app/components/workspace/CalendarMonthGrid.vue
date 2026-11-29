<script setup lang="ts">
import { computed } from "vue";
import ActivityIcon from "../ActivityIcon.vue";
import { weekdayLabels, type CalendarDay } from "../../lib/calendar";
import { localDate, type Translate } from "../../lib/workspace";
const props = defineProps<{
  days: CalendarDay[];
  selected: string;
  today: string;
  language: string;
  t: Translate;
}>();
defineEmits<{ select: [day: string] }>();
const weekdays = computed(() => weekdayLabels(props.language));
</script>
<template>
  <div class="calendar-grid">
    <div v-for="(day, index) in weekdays" :key="index" class="calendar-weekday">
      {{ day }}
    </div>
    <button
      v-for="day in days"
      :key="day.date"
      class="calendar-day"
      type="button"
      :class="{
        'calendar-outside': !day.in_month,
        'calendar-selected': day.date === selected,
        'calendar-today': day.date === today,
      }"
      :aria-pressed="day.date === selected"
      :aria-label="localDate(day.date, language, 'UTC')"
      @click="$emit('select', day.date)"
    >
      <span class="calendar-day-number">{{ Number(day.date.slice(-2)) }}</span>
      <span v-if="day.events.length" class="calendar-count"
        ><ActivityIcon kind="events" />{{ day.events.length
        }}<span class="calendar-preview">{{ t("Events") }}</span></span
      >
      <span v-if="day.doses.length" class="calendar-count"
        ><ActivityIcon kind="medication" />{{ day.doses.length
        }}<span class="calendar-preview">{{
          t("Medication doses")
        }}</span></span
      >
      <span
        v-for="item in [...day.events, ...day.doses].slice(0, 2)"
        :key="item.href + item.id"
        class="calendar-preview calendar-title"
        >{{ item.title }}</span
      >
    </button>
  </div>
</template>
