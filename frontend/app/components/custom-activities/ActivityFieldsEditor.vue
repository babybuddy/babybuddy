<script setup lang="ts">
import { Plus, X, ListChecks } from "lucide-vue-next";
import { Button } from "../ui/button";
import { countdownRequestId } from "../../lib/countdowns";
import type { ActivityField } from "../../lib/customActivities";
import type { Translate } from "../../lib/workspace";
const props = defineProps<{ modelValue: ActivityField[]; t: Translate }>();
const emit = defineEmits<{ "update:modelValue": [value: ActivityField[]] }>();
const kinds = {
  text: "Short text",
  multiline: "Long text",
  number: "Number",
  boolean: "Yes or no",
  choice: "Single choice",
};
function add(kind: "text" | "task") {
  emit("update:modelValue", [
    ...props.modelValue,
    {
      id: "field_" + countdownRequestId().replaceAll("-", ""),
      label: "",
      kind,
      required: false,
      options: [],
    },
  ]);
}
function change(index: number, key: string, value: unknown) {
  emit(
    "update:modelValue",
    props.modelValue.map((field, i) =>
      i === index
        ? { ...field, [key]: value, ...(key === "kind" ? { options: [] } : {}) }
        : field,
    ),
  );
}
function option(index: number) {
  change(index, "options", [
    ...props.modelValue[index]!.options,
    { id: countdownRequestId(), label: "" },
  ]);
}
function label(index: number, at: number, value: string) {
  change(
    index,
    "options",
    props.modelValue[index]!.options.map((item, i) =>
      i === at ? { ...item, label: value } : item,
    ),
  );
}
</script>
<template>
  <section class="activity-fields-editor">
    <h3>
      <ListChecks :size="19" aria-hidden="true" />{{
        t(
          modelValue.some((f) => f.kind !== "task")
            ? "Custom fields"
            : "Checklist",
        )
      }}
    </h3>
    <fieldset
      v-for="(field, index) in modelValue"
      :key="field.id"
      class="activity-panel"
      :class="{ 'task-line': field.kind === 'task' }"
    >
      <label
        ><span :class="{ 'sr-only': field.kind === 'task' }">{{
          t(field.kind === "task" ? "Task name" : "Field label")
        }}</span
        ><input
          :placeholder="field.kind === 'task' ? t('Task name') : undefined"
          :value="field.label"
          required
          maxlength="120"
          @input="
            change(index, 'label', ($event.target as HTMLInputElement).value)
          "
      /></label>
      <label v-if="field.kind !== 'task'"
        >{{ t("Field type")
        }}<select
          :value="field.kind"
          @change="
            change(index, 'kind', ($event.target as HTMLSelectElement).value)
          "
        >
          <option v-for="(name, kind) in kinds" :key="kind" :value="kind">
            {{ t(name) }}
          </option>
        </select></label
      >
      <label v-if="field.kind !== 'task'" class="activity-check"
        ><input
          type="checkbox"
          :checked="field.required"
          @change="
            change(
              index,
              'required',
              ($event.target as HTMLInputElement).checked,
            )
          "
        />{{ t("Required") }}</label
      >
      <div v-if="field.kind === 'choice'">
        <label v-for="(item, at) in field.options" :key="item.id"
          >{{ t("Option label")
          }}<input
            :value="item.label"
            required
            maxlength="120"
            @input="
              label(index, at, ($event.target as HTMLInputElement).value)
            "
        /></label>
        <Button
          type="button"
          variant="outline"
          :disabled="field.options.length >= 30"
          @click="option(index)"
          >{{ t("Add option") }}</Button
        >
        <p v-if="!field.options.length">{{ t("Add at least one option.") }}</p>
      </div>
      <Button
        type="button"
        variant="outline"
        @click="
          emit(
            'update:modelValue',
            modelValue.filter((_, i) => i !== index),
          )
        "
        ><X v-if="field.kind === 'task'" :size="18" aria-hidden="true" /><span
          :class="{ 'sr-only': field.kind === 'task' }"
          >{{ t(field.kind === "task" ? "Remove task" : "Remove field") }}</span
        ></Button
      >
    </fieldset>
    <div class="task-actions">
      <Button
        type="button"
        variant="outline"
        :disabled="modelValue.length >= 20"
        @click="add('task')"
        ><Plus aria-hidden="true" :size="17" />{{ t("Add task") }}</Button
      >
      <Button
        type="button"
        variant="ghost"
        :disabled="modelValue.length >= 20"
        @click="add('text')"
        >{{ t("Add field") }}</Button
      >
    </div>
  </section>
</template>
<style scoped>
.custom-activities .activity-fields-editor {
  gap: 9px;
  counter-reset: task;
}
.activity-fields-editor h3 {
  font-size: 1rem;
  font-weight: 650;
  margin: 0 0 4px;
}
.activity-fields-editor h3 svg {
  color: var(--primary);
}
.custom-activities .activity-panel.task-line {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  border: 0;
  background: var(--background);
  gap: 6px;
  border-radius: 12px;
  padding: 4px 6px 4px 12px;
  counter-increment: task;
}
.task-line:before {
  content: counter(task);
  display: grid;
  place-items: center;
  background: var(--accent);
  color: var(--accent-foreground);
  width: 26px;
  height: 26px;
  border-radius: 50%;
  font-size: 0.85rem;
  font-weight: 650;
}
.custom-activities .task-line input:not([type="radio"]):not([type="checkbox"]) {
  border: 0;
  background: transparent;
  padding: 9px 5px;
}
.task-line button {
  width: 40px;
  height: 40px;
  padding: 0;
  box-shadow: none;
  border: 0;
  background: transparent;
  color: var(--muted-foreground);
}
.task-line button:hover {
  color: var(--destructive);
  background: var(--card);
}
.task-actions {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.task-actions button {
  min-height: 42px;
  flex: auto;
}
.task-actions button:first-child {
  color: var(--primary);
  border-style: dashed;
}
</style>
