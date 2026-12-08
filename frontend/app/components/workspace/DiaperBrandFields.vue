<script setup lang="ts">
import { computed } from "vue";
import FormField from "./FormField.vue";
import type {
  FormField as Field,
  Translate,
  Values,
} from "../../lib/workspace";
const props = defineProps<{
  fields: Field[];
  values: Values;
  errors?: Record<string, string[]>;
  t: Translate;
}>();
const emit = defineEmits<{ update: [name: string, value: string | boolean] }>();
const visible = computed(() =>
  props.fields.filter(
    (field) =>
      field.name === "diaper_limit_mode" ||
      props.values.diaper_limit_mode === "custom",
  ),
);
</script>
<template>
  <div class="diaper-brand-fields">
    <FormField
      v-for="field in visible"
      :key="field.name"
      :field="field"
      :class="{ 'full-width': !field.name.startsWith('diaper_size_') }"
      :model-value="values[field.name] ?? ''"
      :errors="errors?.[field.name]"
      :t="t"
      @update:model-value="emit('update', field.name, $event)"
    />
  </div>
</template>
<style scoped>
.diaper-brand-fields {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
}
.full-width {
  grid-column: 1 / -1;
}
@media (max-width: 480px) {
  .diaper-brand-fields {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
