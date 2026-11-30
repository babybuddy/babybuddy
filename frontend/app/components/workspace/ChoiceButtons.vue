<script setup lang="ts">
import type { FormField } from "../../lib/workspace";
defineProps<{
  field: FormField;
  modelValue: string | boolean | number | null;
  invalid?: boolean;
}>();
defineEmits<{ "update:modelValue": [value: string] }>();
</script>
<template>
  <div
    class="choice-buttons"
    role="radiogroup"
    :aria-labelledby="'label-' + field.name"
    :aria-describedby="'help-' + field.name"
    :aria-invalid="invalid"
  >
    <label
      v-for="(option, index) in field.options.filter(
        (item) =>
          item.value !== '' || (!field.required && field.type === 'radio'),
      )"
      :key="option.value"
      class="choice-option"
    >
      <input
        :id="index === 0 ? 'field-' + field.name : undefined"
        type="radio"
        :name="field.name"
        :value="option.value"
        :checked="String(modelValue) === option.value"
        :required="field.required"
        :disabled="field.disabled"
        @change="$emit('update:modelValue', option.value)"
      />
      <span
        ><img v-if="option.image" :src="option.image" alt="" />{{
          option.label
        }}</span
      >
    </label>
  </div>
</template>
