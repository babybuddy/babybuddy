<script setup lang="ts">
import type { ActivityField } from "../../lib/customActivities";
import type { Translate, Values } from "../../lib/workspace";
defineProps<{
  fields: ActivityField[];
  modelValue: Values;
  t: Translate;
  disabled?: boolean;
}>();
const emit = defineEmits<{ "update:modelValue": [value: Values] }>();
function update(values: Values, key: string, value: string | boolean | null) {
  emit("update:modelValue", { ...values, [key]: value });
}
</script>
<template>
  <fieldset
    v-for="field in fields"
    :key="field.id"
    :disabled="disabled"
    class="activity-answer"
  >
    <label v-if="field.kind === 'task'" class="activity-check">
      <input
        type="checkbox"
        :checked="modelValue[field.id] === true"
        @change="
          update(
            modelValue,
            field.id,
            ($event.target as HTMLInputElement).checked,
          )
        "
      />
      {{ field.label }}
    </label>
    <template v-else>
      <legend>
        {{ field.label }}
        <span v-if="field.required">({{ t("Required") }})</span>
      </legend>
      <div
        v-if="field.kind === 'boolean' || field.kind === 'choice'"
        class="choice-buttons"
      >
        <label
          v-for="option in field.kind === 'boolean'
            ? [
                { id: 'true', label: t('Yes') },
                { id: 'false', label: t('No') },
              ]
            : field.options"
          :key="option.id"
          class="choice-option"
        >
          <input
            type="radio"
            :name="'answer-' + field.id"
            :value="option.id"
            :required="field.required"
            :checked="String(modelValue[field.id]) === option.id"
            @change="
              update(
                modelValue,
                field.id,
                field.kind === 'boolean' ? option.id === 'true' : option.id,
              )
            "
          />
          <span>{{ option.label }}</span>
        </label>
        <button
          v-if="!field.required"
          type="button"
          @click="update(modelValue, field.id, null)"
        >
          {{ t("Clear") }}
        </button>
      </div>
      <textarea
        v-else-if="field.kind === 'multiline'"
        :aria-label="field.label"
        :value="String(modelValue[field.id] ?? '')"
        :required="field.required"
        maxlength="10000"
        @input="
          update(
            modelValue,
            field.id,
            ($event.target as HTMLTextAreaElement).value,
          )
        "
      />
      <input
        v-else
        :aria-label="field.label"
        :type="field.kind === 'number' ? 'number' : 'text'"
        :step="field.kind === 'number' ? '0.000001' : undefined"
        :maxlength="field.kind === 'text' ? 255 : undefined"
        :required="field.required"
        :value="modelValue[field.id]"
        @input="
          update(
            modelValue,
            field.id,
            ($event.target as HTMLInputElement).value,
          )
        "
      />
    </template>
  </fieldset>
</template>
