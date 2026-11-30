<script setup lang="ts">
import { computed, ref } from "vue";
import { Button } from "../ui/button";
import { tagNames, tagValue } from "../../lib/tags";
import type { FormField, Translate } from "../../lib/workspace";
const props = defineProps<{
  field: FormField;
  modelValue: string | boolean | number | null;
  invalid?: boolean;
  t: Translate;
}>();
const emit = defineEmits<{ "update:modelValue": [value: string] }>();
const draft = ref("");
const selected = computed(() => tagNames(String(props.modelValue ?? "")));
const recent = computed(() =>
  (props.field.suggestions ?? []).filter(
    (item) => !selected.value.includes(item.name),
  ),
);
const groups = computed(() => {
  const result = new Map<
    string | number,
    { id: string | number; name: string; items: typeof recent.value }
  >();
  for (const item of recent.value) {
    const key = item.category_id ?? item.category ?? "";
    if (!result.has(key))
      result.set(key, {
        id: key,
        name: item.category || props.t("General tags"),
        items: [],
      });
    result.get(key)!.items.push(item);
  }
  return [...result.values()];
});
function add(name: string) {
  const value = name.trim();
  if (!value) return;
  emit("update:modelValue", tagValue([...new Set([...selected.value, value])]));
  draft.value = "";
}
function remove(name: string) {
  emit(
    "update:modelValue",
    tagValue(selected.value.filter((item) => item !== name)),
  );
}
</script>
<template>
  <div class="tag-picker">
    <div v-if="selected.length" class="tag-chips">
      <button
        v-for="name in selected"
        :key="name"
        type="button"
        :disabled="field.disabled"
        :aria-label="t('Remove tag') + ': ' + name"
        @click="remove(name)"
      >
        {{ name }} <span aria-hidden="true">×</span>
      </button>
    </div>
    <div class="tag-entry">
      <input
        :id="'field-' + field.name"
        v-model="draft"
        type="text"
        :disabled="field.disabled"
        :placeholder="t('Tag name')"
        :aria-invalid="invalid"
        :aria-describedby="'help-' + field.name"
        :list="'suggestions-' + field.name"
        @keydown.enter.prevent="add(draft)"
      /><Button
        type="button"
        variant="outline"
        :disabled="field.disabled || !draft.trim()"
        @click="add(draft)"
        >{{ t("Add") }}</Button
      >
    </div>
    <datalist :id="'suggestions-' + field.name">
      <option
        v-for="item in field.suggestions"
        :key="item.name"
        :value="item.name"
      />
    </datalist>
    <div v-for="group in groups" :key="group.id" class="tag-chips">
      <span class="workspace-muted">{{ group.name }}</span
      ><button
        v-for="item in group.items"
        :key="item.name"
        type="button"
        :disabled="field.disabled"
        :aria-label="t('Add tag') + ': ' + item.name"
        @click="add(item.name)"
      >
        <span
          class="tag-color"
          :style="{ backgroundColor: item.color }"
          aria-hidden="true"
        />{{ item.name }} <span aria-hidden="true">+</span>
      </button>
    </div>
  </div>
</template>
