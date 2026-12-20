<script setup lang="ts">
import { CalendarDays, ChevronDown, NotebookPen, Check } from "lucide-vue-next";
import WeeklyFields from "./WeeklyFields.vue";
import type { Rule } from "./WeeklyActivity.vue";
export type ScheduleInput = Pick<
  Rule,
  "weekdays" | "at" | "zone" | "version"
> & { paused: boolean };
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
  schedule?: { language: string; zone: string; rule?: Rule };
}>();
const emit = defineEmits<{
  save: [value: object, schedule?: ScheduleInput];
  cancel: [];
}>();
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
const rule = props.schedule?.rule;
const repeat = ref(!!rule?.planned_at);
const days = ref(rule?.weekdays.slice() ?? []);
const at = ref(rule?.at ?? "08:00");
function save() {
  if (
    isDefinition &&
    definition.fields.some(
      (field) => field.kind === "choice" && !field.options.length,
    )
  )
    return;
  if (
    isDefinition &&
    props.schedule &&
    !definition.archived &&
    (repeat.value || rule?.planned_at)
  ) {
    if (repeat.value && (!days.value.length || !at.value)) return;
    const weekdays = repeat.value ? [...days.value].sort() : rule!.weekdays;
    if (
      !repeat.value ||
      !rule?.planned_at ||
      rule.at !== at.value ||
      weekdays.join() !== rule.weekdays.join()
    ) {
      emit("save", definition, {
        weekdays,
        at: repeat.value ? at.value : rule!.at,
        zone: rule?.zone ?? props.schedule.zone,
        version: rule?.version ?? 0,
        paused: !repeat.value,
      });
      return;
    }
  }
  emit("save", isDefinition ? definition : classification);
}
</script>
<template>
  <form
    class="workspace-form activity-panel"
    :class="{ 'activity-editor': isDefinition }"
    @submit.prevent="save"
  >
    <h3 v-if="isDefinition" class="editor-title">
      <NotebookPen aria-hidden="true" />{{ t(row ? "Edit" : "New activity") }}
    </h3>
    <h3 v-else>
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
        <div class="editor-main">
          <ActivityFieldsEditor v-model="definition.fields" :t="t" />
        </div>
        <fieldset
          v-if="schedule && !definition.archived"
          class="activity-weekly"
        >
          <label class="activity-check weekly-switch"
            ><CalendarDays aria-hidden="true" :size="20" /><input
              v-model="repeat"
              type="checkbox"
              role="switch"
            />{{ t("Repeat weekly") }}</label
          >
          <WeeklyFields
            v-if="repeat"
            v-model:days="days"
            v-model:at="at"
            :language="schedule.language"
            :zone="rule?.zone ?? schedule.zone"
            :t="t"
          />
        </fieldset>
        <fieldset
          v-if="
            catalog.areas.some(
              (a) => !a.archived || definition.area_ids.includes(a.id),
            )
          "
        >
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
        <details
          class="activity-details"
          @invalid.capture="
            ($event.currentTarget as HTMLDetailsElement).open = true
          "
        >
          <summary>
            {{ t("Details") }}<ChevronDown :size="18" aria-hidden="true" />
          </summary>
          <div class="details-body">
            <label
              v-for="(name, key) in {
                description: 'Description',
                materials: 'Materials',
                instructions: 'Instructions',
                precautions: 'Precautions',
              }"
              :key="key"
              >{{ t(name)
              }}<textarea
                v-model="definition.guidance[key]"
                maxlength="10000"
              />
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
          </div>
        </details>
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
        <label v-if="row" class="activity-check"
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
      <Button
        type="submit"
        :disabled="busy || (repeat && !definition.archived && !days.length)"
        ><Check v-if="isDefinition" :size="18" aria-hidden="true" />{{
          t("Save")
        }}</Button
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
<style scoped>
.custom-activities .activity-editor {
  padding: clamp(14px, 3vw, 28px);
  border-radius: 22px;
  gap: 18px;
  font-family: var(--font-sans);
}
.editor-title {
  font-weight: 700;
  font-size: 1.4rem;
  letter-spacing: -0.025em;
}
.editor-title svg,
.weekly-switch svg {
  color: var(--primary);
}
.activity-editor > fieldset {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 18px;
}
.activity-editor legend,
.activity-editor > fieldset > label:first-child {
  font-weight: 600;
  font-size: 0.94rem;
}
.activity-editor legend {
  margin-bottom: 8px;
}
.editor-main {
  border-top: 1px solid var(--border);
  padding-top: 18px;
  min-width: 0;
}
.activity-editor fieldset.activity-weekly {
  padding: 16px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: var(--background);
  gap: 14px;
}
.weekly-switch {
  font-weight: 650;
  cursor: pointer;
}
.custom-activities .weekly-switch input[type="checkbox"] {
  appearance: none;
  order: 1;
  margin-inline-start: auto;
  flex: none;
  display: flex;
  align-items: center;
  width: 46px;
  height: 27px;
  min-height: 0;
  padding: 3px;
  border: 1px solid var(--muted-foreground);
  background: var(--muted);
  border-radius: 50px;
  cursor: pointer;
}
.weekly-switch input:before {
  content: "";
  background: var(--muted-foreground);
  width: 19px;
  height: 19px;
  border-radius: 50%;
}
.custom-activities .weekly-switch input:checked {
  background: var(--primary);
  border-color: var(--primary);
  justify-content: flex-end;
}
.weekly-switch input:checked:before {
  background: var(--primary-foreground);
}
.activity-details summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  cursor: pointer;
  font-weight: 600;
  padding-block: 10px;
  border-block: 1px solid var(--border);
}
.activity-details[open] summary svg {
  transform: rotate(180deg);
}
.details-body {
  display: grid;
  gap: 14px;
  padding-top: 12px;
}
.activity-editor .form-actions {
  display: flex;
  flex-direction: row-reverse;
  gap: 10px;
  justify-content: flex-start;
  padding-bottom: max(8px, env(safe-area-inset-bottom));
}
.activity-editor .form-actions button {
  min-height: 44px;
  min-width: 110px;
}
@media (max-width: 520px) {
  .activity-editor fieldset.activity-weekly {
    padding: 10px;
  }
  .activity-editor .form-actions button {
    flex: 1;
    min-width: 0;
  }
}
</style>
