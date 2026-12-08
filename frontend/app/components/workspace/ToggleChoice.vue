<script setup lang="ts">
import type { FormField } from "../../lib/workspace";
defineProps<{
  field: FormField;
  modelValue: string | boolean | number | null;
  invalid?: boolean;
}>();
defineEmits<{ "update:modelValue": [value: boolean] }>();
</script>
<template>
  <div class="choice-buttons">
    <label class="choice-option toggle-choice"
      ><input
        :id="'field-' + field.name"
        type="checkbox"
        :checked="Boolean(modelValue)"
        :disabled="field.disabled"
        :required="field.required"
        :aria-invalid="invalid"
        :aria-describedby="'help-' + field.name"
        @change="
          $emit(
            'update:modelValue',
            ($event.target as HTMLInputElement).checked,
          )
        "
      /><span>{{ field.label }}</span></label
    >
  </div>
</template>
