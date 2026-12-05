<script setup lang="ts">
import { ChevronLeft, ChevronRight } from "lucide-vue-next";
import { shiftDay, weekStart } from "../../lib/activityCharts";
import { Button } from "../ui/button";
import { localDate } from "../../lib/workspace";
withDefaults(
  defineProps<{ day: string; language?: string; t: (key: string) => string }>(),
  { language: () => navigator.language },
);
defineEmits<{ change: [day: string] }>();
</script>
<template>
  <div class="week-navigation">
    <Button
      size="icon"
      variant="outline"
      :aria-label="t('Previous week')"
      @click="$emit('change', shiftDay(day, -7))"
      ><ChevronLeft :size="16" /></Button
    ><span
      >{{ localDate(weekStart(day), language, "UTC") }} —
      {{ localDate(shiftDay(weekStart(day), 6), language, "UTC") }}</span
    ><Button
      size="icon"
      variant="outline"
      :aria-label="t('Next week')"
      @click="$emit('change', shiftDay(day, 7))"
      ><ChevronRight :size="16"
    /></Button>
  </div>
</template>
