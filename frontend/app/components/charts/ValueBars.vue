<script setup lang="ts">
import { computed } from "vue";
const props = defineProps<{
  rows: {
    id: string;
    label: string;
    value: number;
    display: string;
    detail?: string;
  }[];
  label: string;
  selected?: string;
  maximum?: number;
}>();
defineEmits<{ select: [id: string] }>();
const maximum = computed(() =>
  Math.max(1, props.maximum ?? 0, ...props.rows.map((row) => row.value)),
);
</script>
<template>
  <div class="value-bars" role="group" :aria-label="label">
    <button
      v-for="row in rows"
      :key="row.id"
      type="button"
      class="value-row"
      :aria-pressed="selected === row.id"
      @click="$emit('select', row.id)"
    >
      <span class="value-label"
        >{{ row.label }}<small v-if="row.detail">{{ row.detail }}</small></span
      >
      <span class="value-track" aria-hidden="true"
        ><span
          :style="{ width: `${(Math.max(0, row.value) / maximum) * 100}%` }"
      /></span>
      <strong>{{ row.display }}</strong>
    </button>
  </div>
</template>
<style scoped>
.value-bars {
  display: grid;
  gap: 0.4rem;
}
.value-row {
  width: 100%;
  display: grid;
  grid-template-columns: minmax(120px, 1fr) minmax(60px, 2fr) minmax(
      65px,
      auto
    );
  gap: 1rem;
  align-items: center;
  padding: 0.8rem;
  border: 1px solid transparent;
  border-radius: 0.75rem;
  background: transparent;
  color: var(--foreground);
  text-align: left;
}
.value-row:hover,
.value-row[aria-pressed="true"] {
  background: var(--accent);
  border-color: var(--border);
}
.value-row:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}
.value-label {
  font-size: 0.875rem;
  font-weight: 500;
}
.value-label small {
  display: block;
  font-size: 0.75rem;
  font-weight: 400;
  color: var(--muted-foreground);
  margin-top: 0.25rem;
}
.value-track {
  height: 0.7rem;
  background: var(--muted);
  border-radius: 20px;
  overflow: hidden;
}
.value-track > span {
  display: block;
  height: 100%;
  background: var(--primary);
  border-radius: inherit;
}
.value-row strong {
  font-size: 0.9rem;
  text-align: right;
  font-variant-numeric: tabular-nums;
}
@media (max-width: 600px) {
  .value-row {
    grid-template-columns: minmax(100px, 1fr) minmax(35px, 1fr) auto;
    gap: 0.5rem;
    padding: 0.65rem 0.25rem;
  }
}
</style>
