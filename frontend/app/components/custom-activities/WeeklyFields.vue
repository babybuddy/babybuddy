<script setup lang="ts">
import { Clock3, Check } from "lucide-vue-next";
import { weekday } from "./weeklyDay";
import type { Translate } from "../../lib/workspace";
defineProps<{ language: string; zone: string; t: Translate }>();
const days = defineModel<number[]>("days", { required: true });
const at = defineModel<string>("at", { required: true });
</script>
<template>
  <div class="weekday-options">
    <label class="choice-option weekday-option" v-for="n in 7" :key="n"
      ><input v-model="days" type="checkbox" :value="n - 1" />
      <span
        >{{ weekday(language, n - 1)
        }}<Check
          v-if="days.includes(n - 1)"
          :size="13"
          aria-hidden="true" /></span
    ></label>
  </div>
  <label class="schedule-hour"
    ><Clock3 aria-hidden="true" :size="17" />{{ t("Time") }}
    <input v-model="at" type="time" required /> <small>{{ zone }}</small></label
  >
</template>
<style scoped>
.weekday-options {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
  container-type: inline-size;
}
.weekday-option > span {
  position: relative;
  min-height: 48px;
  justify-content: center;
  font-weight: 600;
  padding: 6px 2px;
  gap: 0;
  font-size: 0.88rem;
  text-transform: capitalize;
  border-radius: 12px;
}
.weekday-option input:checked + span {
  color: var(--primary-foreground);
  background: var(--primary);
  border-color: var(--primary);
}
.weekday-option svg {
  position: absolute;
  inset-block-start: 2px;
  inset-inline-end: 2px;
}
.weekday-option:hover > span {
  border-color: var(--primary);
}
.custom-activities label.schedule-hour {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  font-weight: 500;
}
.custom-activities .schedule-hour input[type="time"] {
  width: auto;
  max-width: 100%;
  font-weight: 600;
  background: var(--card);
  font-variant-numeric: tabular-nums;
}
.schedule-hour small {
  color: var(--muted-foreground);
  overflow-wrap: anywhere;
}
@container (max-width:360px) {
  .weekday-option > span {
    font-size: 0.78rem;
    min-height: 48px;
    padding-block-start: 10px;
  }
  .weekday-option svg {
    inset-inline-end: calc(50% - 6px);
    top: 1px;
  }
}
@media (max-width: 480px) {
  .weekday-options {
    gap: 3px;
  }
  .weekday-option > span {
    border-radius: 9px;
  }
}
</style>
