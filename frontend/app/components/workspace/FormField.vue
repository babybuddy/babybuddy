<script setup lang="ts">
import MultiChoice from "./MultiChoice.vue";
import ToggleChoice from "./ToggleChoice.vue";
import ChoiceButtons from "./ChoiceButtons.vue";
import DateTimeField from "./DateTimeField.vue";
import TagPicker from "./TagPicker.vue";
import type { FormField, Translate } from "../../lib/workspace";
defineProps<{
  field: FormField;
  modelValue: string | boolean | number | null;
  errors?: string[];
  t: Translate;
}>();
defineEmits<{
  "update:modelValue": [value: string | boolean];
  file: [file: File | null];
}>();
function inputValue(event: Event) {
  const target = event.target as HTMLInputElement;
  return target.value;
}
</script>
<template>
  <div
    class="workspace-field"
    :class="{ 'field-checkbox': field.type === 'checkbox' }"
  >
    <label :id="'label-' + field.name" :for="'field-' + field.name"
      >{{ field.label
      }}<span v-if="field.required" aria-hidden="true"> *</span></label
    >
    <ToggleChoice
      v-if="field.type === 'checkbox'"
      :field="field"
      :model-value="modelValue"
      :invalid="!!errors?.length"
      @update:model-value="$emit('update:modelValue', $event)"
    />
    <MultiChoice
      v-else-if="field.type === 'multi-choice'"
      :field="field"
      :model-value="modelValue"
      :invalid="!!errors?.length"
      @update:model-value="$emit('update:modelValue', $event)"
    />
    <ChoiceButtons
      v-else-if="['radio', 'child-choice'].includes(field.type)"
      :field="field"
      :model-value="modelValue"
      :invalid="!!errors?.length"
      @update:model-value="$emit('update:modelValue', $event)"
    />
    <DateTimeField
      v-else-if="['date', 'time', 'datetime-local'].includes(field.type)"
      :field="field"
      :model-value="modelValue"
      :invalid="!!errors?.length"
      @update:model-value="$emit('update:modelValue', $event)"
    />
    <TagPicker
      v-else-if="field.type === 'tags'"
      :field="field"
      :model-value="modelValue"
      :invalid="!!errors?.length"
      :t="t"
      @update:model-value="$emit('update:modelValue', $event)"
    />
    <select
      v-else-if="['select', 'nullable-boolean'].includes(field.type)"
      :id="'field-' + field.name"
      :value="modelValue"
      :required="field.required"
      :disabled="field.disabled"
      :aria-invalid="!!errors?.length"
      :aria-describedby="'help-' + field.name"
      @change="
        $emit('update:modelValue', ($event.target as HTMLSelectElement).value)
      "
    >
      <option
        v-for="option in field.options"
        :key="String(option.value)"
        :value="option.value"
      >
        {{ option.label }}
      </option>
    </select>
    <textarea
      v-else-if="field.type === 'textarea'"
      :id="'field-' + field.name"
      :value="String(modelValue ?? '')"
      :required="field.required"
      :disabled="field.disabled"
      :maxlength="field.max_length ?? undefined"
      :aria-invalid="!!errors?.length"
      :aria-describedby="'help-' + field.name"
      rows="4"
      @input="
        $emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)
      "
    />
    <div v-else-if="field.type === 'file'" class="field-attachment">
      <a
        v-if="field.file_url"
        :href="field.file_url"
        target="_blank"
        rel="noopener"
        >{{ t("View attachment") }}</a
      ><input
        :id="'field-' + field.name"
        type="file"
        accept="image/*"
        :required="field.required && !field.file_url"
        :disabled="field.disabled"
        :aria-invalid="!!errors?.length"
        :aria-describedby="'help-' + field.name"
        @change="
          $emit('file', ($event.target as HTMLInputElement).files?.[0] ?? null)
        "
      />
    </div>
    <input
      v-else
      :id="'field-' + field.name"
      :type="field.type"
      :value="modelValue"
      :required="field.required"
      :disabled="field.disabled"
      :maxlength="field.max_length ?? undefined"
      :step="field.step"
      :min="field.min ?? undefined"
      :max="field.max ?? undefined"
      :inputmode="field.type === 'number' ? 'decimal' : undefined"
      :aria-invalid="!!errors?.length"
      :aria-describedby="'help-' + field.name"
      :autocomplete="field.type === 'password' ? 'new-password' : undefined"
      @input="$emit('update:modelValue', inputValue($event))"
    />
    <div :id="'help-' + field.name">
      <p v-if="field.help" class="field-help">{{ field.help }}</p>
      <p
        v-for="message in errors"
        :key="message"
        class="field-error"
        role="alert"
      >
        {{ message }}
      </p>
    </div>
  </div>
</template>
