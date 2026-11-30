<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import ToggleChoice from "./ToggleChoice.vue";
import FormField from "./FormField.vue";
import { Button } from "../ui/button";
import type {
  FormField as Field,
  Translate,
  Values,
} from "../../lib/workspace";
const props = defineProps<{
  fields: Field[];
  errors?: Record<string, string[]>;
  busy: boolean;
  t: Translate;
  submitLabel?: string;
  stickyActions?: boolean;
}>();
const emit = defineEmits<{
  submit: [values: Values, files: Record<string, File>];
  cancel: [];
}>();
function savedAdvanced() {
  try {
    return localStorage.getItem("advancedForm") === "open";
  } catch {
    return false;
  }
}
const advancedOpen = ref(savedAdvanced());
function toggleAdvanced(event: Event) {
  advancedOpen.value = (event.target as HTMLDetailsElement).open;
  try {
    localStorage.setItem(
      "advancedForm",
      advancedOpen.value ? "open" : "closed",
    );
  } catch {
    /* Storage may be unavailable in private browsing. */
  }
}
const sections = computed(() => {
  const result: { key: string; group: string | null; fields: Field[] }[] = [];
  for (const field of props.fields.filter((item) => !item.advanced)) {
    if (field.group) {
      if (!result.some((item) => item.group === field.group))
        result.push({
          key: "group-" + field.group,
          group: field.group,
          fields: props.fields.filter(
            (item) => !item.advanced && item.group === field.group,
          ),
        });
    } else result.push({ key: field.name, group: null, fields: [field] });
  }
  return result;
});
watch(
  () => props.errors,
  (errors) => {
    if (
      props.fields.some(
        (field) => field.advanced && errors?.[field.name]?.length,
      )
    )
      advancedOpen.value = true;
  },
);
const values = reactive<Values>({}),
  files = reactive<Record<string, File>>({});
watch(
  () => props.fields,
  (fields) => {
    Object.keys(values).forEach((key) => delete values[key]);
    Object.keys(files).forEach((key) => delete files[key]);
    advancedOpen.value =
      savedAdvanced() ||
      fields.some(
        (field) =>
          field.advanced && field.value !== "" && field.value !== false,
      );
    fields.forEach((field) => {
      if (field.type !== "file" && !field.disabled)
        values[field.name] = field.value;
    });
  },
  { immediate: true },
);
function selectFile(name: string, file: File | null) {
  if (file) files[name] = file;
  else delete files[name];
}
function submit() {
  emit("submit", { ...values }, { ...files });
}
</script>
<template>
  <form
    class="workspace-form"
    :class="{ 'sticky-actions': stickyActions }"
    @submit.prevent="submit"
  >
    <p
      v-for="message in errors?.__all__"
      :key="message"
      role="alert"
      class="workspace-alert"
    >
      {{ message }}
    </p>
    <fieldset :disabled="busy">
      <template v-for="section in sections" :key="section.key">
        <div v-if="section.group" class="workspace-field choice-group">
          <span :id="section.key" class="choice-group-label">{{
            section.group
          }}</span>
          <div
            class="choice-buttons"
            role="group"
            :aria-labelledby="section.key"
          >
            <div v-for="field in section.fields" :key="field.name">
              <ToggleChoice
                :field="field"
                :model-value="
                  field.disabled ? field.value : (values[field.name] ?? '')
                "
                :invalid="!!errors?.[field.name]?.length"
                @update:model-value="values[field.name] = $event"
              />
              <div :id="'help-' + field.name">
                <p v-if="field.help" class="field-help">{{ field.help }}</p>
                <p
                  v-for="message in errors?.[field.name]"
                  :key="message"
                  role="alert"
                  class="field-error"
                >
                  {{ message }}
                </p>
              </div>
            </div>
          </div>
        </div>
        <FormField
          v-else
          :field="section.fields[0]!"
          :model-value="
            section.fields[0]!.disabled
              ? section.fields[0]!.value
              : (values[section.fields[0]!.name] ?? '')
          "
          :errors="errors?.[section.fields[0]!.name]"
          :t="t"
          @update:model-value="values[section.fields[0]!.name] = $event"
          @file="selectFile(section.fields[0]!.name, $event)"
        /> </template
      ><label
        v-for="field in fields.filter(
          (item) => item.type === 'file' && item.file_url && !item.required,
        )"
        :key="field.name + '-clear'"
        class="file-clear"
        ><input type="checkbox" v-model="values[field.name + '-clear']" />{{
          t("Remove attachment")
        }}: {{ field.label }}</label
      >
      <details
        v-if="fields.some((item) => item.advanced)"
        class="advanced-fields"
        :open="advancedOpen"
        @toggle="toggleAdvanced"
      >
        <summary>{{ t("Advanced fields") }}</summary>
        <div class="advanced-content">
          <FormField
            v-for="field in fields.filter((item) => item.advanced)"
            :key="field.name"
            :field="field"
            :model-value="
              field.disabled ? field.value : (values[field.name] ?? '')
            "
            :errors="errors?.[field.name]"
            :t="t"
            @update:model-value="values[field.name] = $event"
            @file="selectFile(field.name, $event)"
          />
        </div>
      </details>
      <slot />
    </fieldset>
    <div class="workspace-actions form-actions">
      <Button type="submit" :disabled="busy">{{
        t(busy ? "Saving" : (submitLabel ?? "Save"))
      }}</Button
      ><Button
        type="button"
        variant="outline"
        :disabled="busy"
        @click="$emit('cancel')"
        >{{ t("Cancel") }}</Button
      >
    </div>
  </form>
</template>
