<script setup lang="ts">
import { computed } from "vue";
import type { FormField } from "../../lib/workspace";
const props = defineProps<{
  field: FormField;
  modelValue: string | boolean | number | null;
  invalid?: boolean;
}>();
const emit = defineEmits<{ "update:modelValue": [value: string] }>();
const selected = computed(() =>
  String(props.modelValue ?? "")
    .split(",")
    .map((v) => v.trim())
    .filter(Boolean),
);
function toggle(value: string) {
  if (value === "*") return emit("update:modelValue", "");
  const values = selected.value.filter((item) => item !== "*");
  emit(
    "update:modelValue",
    (values.includes(value)
      ? values.filter((item) => item !== value)
      : [...values, value]
    ).join(","),
  );
}
</script>
<template>
  <div
    class="tag-chips"
    role="group"
    :aria-labelledby="'label-' + field.name"
    :aria-invalid="invalid"
    :aria-describedby="'help-' + field.name"
  >
    <button
      v-for="option in field.options"
      :key="option.value"
      type="button"
      :disabled="field.disabled"
      :aria-pressed="
        option.value === '*'
          ? selected.length === 0
          : selected.includes(option.value)
      "
      @click="toggle(option.value)"
    >
      {{ option.label }}
    </button>
  </div>
</template>
