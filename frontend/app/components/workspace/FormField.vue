<script setup lang="ts">
import FoodPortions from "./FoodPortions.vue";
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
  unitField?: FormField;
  unitValue?: string | boolean | number | null;
  unitErrors?: string[];
  t: Translate;
}>();
defineEmits<{
  "update:modelValue": [value: string | boolean];
  file: [file: File | null];
  "update:unitValue": [value: string];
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
    <FoodPortions
      v-else-if="field.type === 'foods'"
      :field="field"
      :model-value="modelValue"
      :invalid="!!errors?.length"
      :t="t"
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
    <div v-else class="field-input-with-unit" :class="{ combined: unitField }">
      <input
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
        :aria-describedby="
          'help-' + field.name + (field.unit ? ' unit-' + field.name : '')
        "
        :autocomplete="field.type === 'password' ? 'new-password' : undefined"
        @input="$emit('update:modelValue', inputValue($event))"
      />
      <select
        v-if="unitField"
        :id="'field-' + unitField.name"
        :aria-label="unitField.label"
        :value="unitValue"
        :required="unitField.required"
        :disabled="unitField.disabled"
        :aria-invalid="!!unitErrors?.length"
        :aria-describedby="'help-' + unitField.name"
        @change="
          $emit('update:unitValue', ($event.target as HTMLSelectElement).value)
        "
      >
        <option
          v-for="option in unitField.options"
          :key="option.value"
          :value="option.value"
        >
          {{ option.label }}
        </option>
      </select>
      <span
        v-else-if="field.unit"
        :id="'unit-' + field.name"
        class="field-unit"
        >{{ field.unit }}</span
      >
    </div>
    <div v-if="unitField" :id="'help-' + unitField.name">
      <p v-if="unitField.help" class="field-help">{{ unitField.help }}</p>
      <p
        v-for="message in unitErrors"
        :key="message"
        class="field-error"
        role="alert"
      >
        {{ message }}
      </p>
    </div>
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

<style scoped>
.field-input-with-unit {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  min-width: 0;
}
.field-input-with-unit input {
  flex: 1;
}
.field-unit {
  flex: none;
  color: var(--muted-foreground);
  white-space: nowrap;
}
.field-input-with-unit.combined {
  gap: 0;
  border: 1px solid var(--border);
  border-radius: 0.65rem;
  background: var(--background);
  overflow: hidden;
}
.field-input-with-unit.combined:focus-within {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}
.field-input-with-unit.combined input,
.field-input-with-unit.combined select {
  border: 0;
  border-radius: 0;
  box-shadow: none;
  outline: none;
  background: transparent;
  min-width: 0;
}
.field-input-with-unit.combined select {
  width: auto;
  max-width: 50%;
  flex: none;
  border-inline-start: 1px solid var(--border);
  color: var(--foreground);
}
</style>
