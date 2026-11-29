<script setup lang="ts">
import { computed } from "vue";
import type { Translate } from "../../lib/workspace";
const props = defineProps<{
  seconds: number;
  language: string;
  t: Translate;
}>();
const units = computed(() => {
  const total = Math.max(0, Math.floor(props.seconds));
  return [
    { unit: "hour", value: Math.floor(total / 3600) },
    { unit: "minute", value: Math.floor(total / 60) % 60 },
    { unit: "second", value: total % 60 },
  ].map((item) =>
    new Intl.NumberFormat(props.language, {
      style: "unit",
      unit: item.unit,
      unitDisplay: "narrow",
      minimumIntegerDigits: 2,
    }).format(item.value),
  );
});
</script>
<template>
  <div class="timer-clock" role="timer" :aria-label="t('Elapsed time')">
    <span v-for="(unit, index) in units" :key="index">{{ unit }}</span>
  </div>
</template>
