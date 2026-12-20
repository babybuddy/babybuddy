<script setup lang="ts">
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
    <h3>{{ t("Custom fields") }}</h3>
    <fieldset
      v-for="(field, index) in modelValue"
      :key="field.id"
      class="activity-panel"
    >
      <label
        >{{ t(field.kind === "task" ? "Task name" : "Field label")
        }}<input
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
        >{{ t(field.kind === "task" ? "Remove task" : "Remove field") }}</Button
      >
    </fieldset>
    <Button
      type="button"
      variant="outline"
      :disabled="modelValue.length >= 20"
      @click="add('text')"
      >{{ t("Add field") }}</Button
    >
    <Button
      type="button"
      variant="outline"
      :disabled="modelValue.length >= 20"
      @click="add('task')"
      >{{ t("Add task") }}</Button
    >
  </section>
</template>
