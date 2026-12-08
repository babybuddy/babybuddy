<script setup lang="ts">
import type { FormField } from "../../lib/workspace";
defineProps<{
  field: Pick<FormField, "name" | "type" | "required" | "disabled" | "step">;
  modelValue: string | boolean | number | null;
  invalid?: boolean;
}>();
defineEmits<{ "update:modelValue": [value: string] }>();
function openPicker(event: Event) {
  const input = event.currentTarget as HTMLInputElement;
  try {
    input.showPicker?.();
  } catch {
    input.focus();
  }
}
</script>
<template>
  <input
    :id="'field-' + field.name"
    class="date-time-input"
    :type="field.type"
    :value="modelValue"
    :required="field.required"
    :disabled="field.disabled"
    :step="field.step"
    :aria-invalid="invalid"
    :aria-describedby="'help-' + field.name"
    @click="openPicker"
    @input="
      $emit('update:modelValue', ($event.target as HTMLInputElement).value)
    "
  />
</template>
