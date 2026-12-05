<script setup lang="ts">
import { reactive, ref } from "vue";
import { Button } from "../ui/button";
import ActivityIcon from "../ActivityIcon.vue";
import ActivityFieldsEditor from "./ActivityFieldsEditor.vue";
import ActivityAnswers from "./ActivityAnswers.vue";
import {
  definitionInput,
  iconOptions,
  iconLabels,
  type Catalog,
  type Classification,
  type Definition,
} from "../../lib/customActivities";
import type { Translate, Values } from "../../lib/workspace";
const props = defineProps<{
  kind: "categories" | "areas" | "definitions";
  row?: Classification | Definition;
  catalog: Catalog;
  t: Translate;
  busy: boolean;
}>();
const emit = defineEmits<{ save: [value: object]; cancel: [] }>();
const isDefinition = props.kind === "definitions";
const definition = reactive(
  definitionInput(isDefinition ? (props.row as Definition) : undefined),
);
const classification = reactive({
  name: props.row?.name ?? "",
  description: !isDefinition
    ? ((props.row as Classification | undefined)?.description ?? "")
    : "",
  icon: !isDefinition
    ? ((props.row as Classification | undefined)?.icon ?? "")
    : "",
  archived: props.row?.archived ?? false,
  version: props.row?.version ?? 1,
});
const preview = ref(false),
  answers = ref<Values>({});
function save() {
  if (
    isDefinition &&
    definition.fields.some(
      (field) => field.kind === "choice" && !field.options.length,
    )
  )
    return;
  emit("save", isDefinition ? definition : classification);
}
</script>
<template>
  <form class="workspace-form activity-panel" @submit.prevent="save">
    <h3>
      {{ t(row ? "Edit" : "Create") }} ·
      {{
        t(
          isDefinition
            ? "Custom activity"
            : kind === "areas"
              ? "Development area"
              : "Activity category",
        )
      }}
    </h3>
    <fieldset :disabled="busy">
      <template v-if="isDefinition">
        <label
          >{{ t("Name")
          }}<input v-model="definition.name" required maxlength="120"
        /></label>
        <fieldset>
          <legend>{{ t("Activity category") }}</legend>
          <div class="choice-buttons">
            <label
              v-for="category in catalog.categories.filter(
                (c) => !c.archived || c.id === definition.category_id,
              )"
              :key="category.id"
              class="choice-option"
              ><input
                v-model="definition.category_id"
                type="radio"
                name="activity-category"
                :value="category.id"
                required
              /><span
                ><ActivityIcon :kind="category.icon || 'custom-activities'" />{{
                  category.name
                }}</span
              ></label
            >
          </div>
          <p v-if="!catalog.categories.length">
            {{ t("Create an activity category first.") }}
          </p>
        </fieldset>
        <fieldset>
          <legend>{{ t("Development areas") }}</legend>
          <div class="choice-buttons">
            <label
              v-for="area in catalog.areas.filter(
                (a) => !a.archived || definition.area_ids.includes(a.id),
              )"
              :key="area.id"
              class="choice-option"
              ><input
                v-model="definition.area_ids"
                type="checkbox"
                :value="area.id"
              /><span>{{ area.name }}</span></label
            >
          </div>
        </fieldset>
        <label
          v-for="(name, key) in {
            description: 'Description',
            materials: 'Materials',
            instructions: 'Instructions',
            precautions: 'Precautions',
          }"
          :key="key"
          >{{ t(name)
          }}<textarea v-model="definition.guidance[key]" maxlength="10000" />
        </label>
        <div class="activity-columns">
          <label
            v-for="(name, key) in {
              minimum_age: 'Minimum age in months',
              maximum_age: 'Maximum age in months',
              suggested_minutes: 'Suggested duration in minutes',
            }"
            :key="key"
            >{{ t(name)
            }}<input
              type="number"
              :value="definition.guidance[key]"
              :min="key === 'suggested_minutes' ? 1 : 0"
              :max="key === 'suggested_minutes' ? 1440 : 216"
              step="1"
              @input="
                definition.guidance[key] =
                  ($event.target as HTMLInputElement).value === ''
                    ? null
                    : Number(($event.target as HTMLInputElement).value)
              "
          /></label>
        </div>
        <ActivityFieldsEditor v-model="definition.fields" :t="t" />
        <Button
          type="button"
          variant="outline"
          :aria-expanded="preview"
          @click="preview = !preview"
          >{{ t("Preview form") }}</Button
        >
        <section v-if="preview" class="activity-panel">
          <h4>{{ t("Preview form") }}</h4>
          <ActivityAnswers
            v-model="answers"
            :fields="
              definition.fields.map((field) => ({ ...field, required: false }))
            "
            :t="t"
          />
        </section>
        <label class="activity-check"
          ><input v-model="definition.archived" type="checkbox" />{{
            t("Archived")
          }}</label
        >
      </template>
      <template v-else>
        <label
          >{{ t("Name")
          }}<input v-model="classification.name" required maxlength="120"
        /></label>
        <label
          >{{ t("Description")
          }}<textarea v-model="classification.description" maxlength="10000" />
        </label>
        <fieldset>
          <legend>{{ t("Icon") }}</legend>
          <div class="choice-buttons">
            <label
              v-for="(icon, index) in iconOptions"
              :key="icon"
              class="choice-option"
              ><input
                v-model="classification.icon"
                type="radio"
                name="activity-icon"
                :value="icon"
              /><span
                ><ActivityIcon :kind="icon" />{{ t(iconLabels[index]!) }}</span
              ></label
            >
          </div>
        </fieldset>
        <label class="activity-check"
          ><input v-model="classification.archived" type="checkbox" />{{
            t("Archived")
          }}</label
        >
      </template>
    </fieldset>
    <div class="workspace-actions form-actions">
      <Button type="submit" :disabled="busy">{{ t("Save") }}</Button
      ><Button
        type="button"
        variant="outline"
        :disabled="busy"
        @click="emit('cancel')"
        >{{ t("Cancel") }}</Button
      >
    </div>
  </form>
</template>
