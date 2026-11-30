<script setup lang="ts">
import { computed, ref, watch } from "vue";
import FormField from "./FormField.vue";
import { Button } from "../ui/button";
import type { FormField as Field, Translate } from "../../lib/workspace";
interface Portion {
  name: string;
  amount: string | number;
  unit: string;
  rating?: number | null;
}
const props = defineProps<{
  field: Field;
  modelValue: string | boolean | number | null;
  invalid?: boolean;
  t: Translate;
}>();
const emit = defineEmits<{ "update:modelValue": [value: string] }>();
const draft = ref("");
const rows = computed<Portion[]>(() => {
  try {
    const value = JSON.parse(String(props.modelValue || "[]"));
    return Array.isArray(value) ? value : [];
  } catch {
    return [];
  }
});
const key = (name: string) =>
  name.normalize("NFKC").trim().replace(/\s+/g, " ").toLocaleLowerCase();
const searchOpen = ref(false),
  active = ref(0);
const searchKey = (text: string) =>
  key(text)
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "");
const matches = computed(() =>
  (props.field.suggestions ?? []).filter((food) =>
    searchKey(food.name).includes(searchKey(draft.value)),
  ),
);
const quickFoods = computed(() =>
  (props.field.quick_options ?? [])
    .filter((name) => !rows.value.some((row) => key(row.name) === key(name)))
    .slice(0, 5),
);
const selected = (name: string) =>
  rows.value.some((row) => key(row.name) === key(name));
watch(draft, () => {
  active.value = 0;
});
function choose(name?: string) {
  if (name) draft.value = name;
  add();
  searchOpen.value = false;
}
function move(direction: number) {
  searchOpen.value = true;
  active.value =
    (active.value + direction + matches.value.length) %
    Math.max(1, matches.value.length);
}
const exists = computed(() =>
  rows.value.some((row) => key(row.name) === key(draft.value)),
);
function publish(value: Portion[]) {
  emit("update:modelValue", JSON.stringify(value));
}
function add() {
  const name = draft.value.trim();
  if (!name || exists.value || rows.value.length >= 50) return;
  publish([
    ...rows.value,
    {
      name,
      amount: "",
      unit:
        props.field.options.find((option) => ["g", "oz"].includes(option.value))
          ?.value ??
        props.field.options[0]?.value ??
        "",
    },
  ]);
  draft.value = "";
  searchOpen.value = false;
}
function update(
  index: number,
  field: "amount" | "unit" | "rating",
  value: string | boolean | number | null,
) {
  publish(
    rows.value.map((row, i) =>
      i === index
        ? { ...row, [field]: field === "rating" ? value : String(value) }
        : row,
    ),
  );
}
function quantity(index: number): Field {
  return {
    ...props.field,
    name: `food-amount-${index}`,
    label: props.t("Amount"),
    type: "number",
    unit: null,
    required: false,
    options: [],
    help: "",
    min: "0",
    step: "any",
  };
}
function unit(index: number): Field {
  return {
    ...props.field,
    name: `food-unit-${index}`,
    label: props.t("Unit"),
    type: "select",
    help: "",
    required: false,
  };
}
</script>
<template>
  <div class="food-portions">
    <div class="food-add">
      <div class="food-search">
        <input
          :id="'field-' + field.name"
          v-model="draft"
          type="text"
          role="combobox"
          aria-autocomplete="list"
          :aria-expanded="searchOpen"
          :aria-controls="'foods-' + field.name"
          :aria-activedescendant="
            searchOpen && matches.length ? 'food-option-' + active : undefined
          "
          maxlength="120"
          :disabled="field.disabled"
          :placeholder="t('Search foods')"
          :aria-invalid="invalid"
          :aria-describedby="'help-' + field.name"
          @input="searchOpen = true"
          @focus="searchOpen = true"
          @blur="searchOpen = false"
          @keydown.down.prevent="move(1)"
          @keydown.up.prevent="move(-1)"
          @keydown.esc.prevent="searchOpen = false"
          @keydown.enter.prevent="
            draft.trim() || searchOpen
              ? choose(matches[active]?.name)
              : undefined
          "
        />
        <div
          v-if="searchOpen"
          :id="'foods-' + field.name"
          role="listbox"
          :aria-label="t('Foods')"
          class="food-results"
        >
          <button
            v-for="(food, index) in matches"
            :id="'food-option-' + index"
            :key="food.name"
            type="button"
            role="option"
            tabindex="-1"
            :aria-selected="index === active"
            :disabled="selected(food.name) || field.disabled"
            @pointerdown.prevent
            @click="choose(food.name)"
          >
            {{ food.name }}
          </button>
          <p v-if="!matches.length" role="status">
            {{ t("No food found. Use Add food to create it.") }}
          </p>
        </div>
      </div>
      <Button
        type="button"
        variant="outline"
        :disabled="
          field.disabled ||
          !draft.trim() ||
          exists ||
          matches.length > 0 ||
          rows.length >= 50
        "
        @click="choose()"
        >{{ t("Add food") }}</Button
      >
    </div>
    <div v-if="quickFoods.length" class="food-suggestions">
      <span class="workspace-muted">{{ t("Quick access") }}</span>
      <button
        v-for="name in quickFoods"
        :key="name"
        type="button"
        :disabled="field.disabled"
        @click="choose(name)"
      >
        {{ name }} <span aria-hidden="true">+</span>
      </button>
    </div>
    <section
      v-for="(row, index) in rows"
      :key="key(row.name)"
      class="food-portion"
    >
      <div class="food-heading">
        <strong>{{ row.name }}</strong
        ><Button
          type="button"
          variant="ghost"
          :disabled="field.disabled"
          :aria-label="t('Remove food') + ': ' + row.name"
          @click="publish(rows.filter((_, i) => i !== index))"
          >{{ t("Remove") }}</Button
        >
      </div>
      <FormField
        :field="quantity(index)"
        :model-value="row.amount"
        :unit-field="unit(index)"
        :unit-value="row.unit"
        :t="t"
        @update:model-value="update(index, 'amount', $event)"
        @update:unit-value="update(index, 'unit', $event)"
      />
      <fieldset class="food-rating" :disabled="field.disabled">
        <legend>{{ t("How much did the child like it?") }}</legend>
        <div class="rating-options">
          <label
            v-for="rating in 5"
            :key="rating"
            :class="{ selected: row.rating === rating }"
          >
            <input
              type="radio"
              :name="'food-rating-' + index"
              :value="rating"
              :checked="row.rating === rating"
              :aria-label="
                t('Rating %(rating)s out of 5').replace(
                  '%(rating)s',
                  String(rating),
                )
              "
              @change="update(index, 'rating', rating)"
            />
            <span aria-hidden="true">★</span><span>{{ rating }}</span>
          </label>
          <button
            v-if="row.rating"
            type="button"
            :disabled="field.disabled"
            @click="update(index, 'rating', null)"
          >
            {{ t("Clear rating") }}
          </button>
        </div>
      </fieldset>
    </section>
  </div>
</template>
<style scoped>
.food-portions {
  min-width: 0;
  display: grid;
  gap: 0.75rem;
}
.food-add {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}
.food-search {
  position: relative;
  min-width: 0;
  flex: 1;
}
.food-search input {
  width: 100%;
  min-width: 0;
}
.food-results {
  position: absolute;
  inset-inline: 0;
  top: calc(100% + 0.25rem);
  z-index: 20;
  max-height: 16rem;
  overflow: auto;
  border: 1px solid var(--border);
  border-radius: 0.65rem;
  background: var(--card);
  box-shadow: 0 6px 18px color-mix(in srgb, var(--foreground) 12%, transparent);
}
.food-results button {
  display: block;
  width: 100%;
  text-align: start;
  border: 0;
  border-radius: 0;
  padding: 0.65rem 0.8rem;
  background: var(--card);
  color: var(--foreground);
}
.food-results button[aria-selected="true"],
.food-results button:hover {
  background: var(--accent);
}
.food-results button:disabled {
  opacity: 0.5;
}
.food-results p {
  padding: 0.65rem 0.8rem;
  margin: 0;
  color: var(--muted-foreground);
  font-size: 0.875rem;
}
.food-portion {
  border: 1px solid var(--border);
  border-radius: 0.75rem;
  padding: 0.75rem;
  background: var(--background);
}
.food-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 0.5rem;
}
.food-heading strong {
  overflow-wrap: anywhere;
}
.food-suggestions {
  display: flex;
  gap: 0.4rem;
  flex-wrap: wrap;
  align-items: center;
}
.food-suggestions button {
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 0.3rem 0.6rem;
  background: var(--card);
  color: var(--foreground);
}
.food-suggestions button:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}
@media (max-width: 480px) {
  .food-add {
    flex-wrap: wrap;
  }
  .food-search {
    flex-basis: 60%;
  }
}
.food-rating {
  border: 0;
  padding: 0;
  margin: 0.75rem 0 0;
  min-width: 0;
}
.food-rating legend {
  font-size: 0.875rem;
  color: var(--muted-foreground);
  margin-bottom: 0.4rem;
}
.rating-options {
  display: flex;
  gap: 0.35rem;
  flex-wrap: wrap;
  align-items: center;
}
.rating-options label {
  position: relative;
  display: flex;
  gap: 0.25rem;
  align-items: center;
  padding: 0.4rem 0.65rem;
  border: 1px solid var(--border);
  border-radius: 0.5rem;
  cursor: pointer;
  color: var(--muted-foreground);
  background: var(--card);
}
.rating-options label.selected {
  color: var(--primary);
  border-color: var(--primary);
  background: var(--accent);
}
.rating-options input {
  position: absolute;
  opacity: 0;
  width: 1px;
  height: 1px;
}
.rating-options label:focus-within {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}
.rating-options button {
  color: var(--primary);
  font-size: 0.875rem;
  background: transparent;
  border: 0;
  padding: 0.4rem;
}
.food-rating:disabled {
  opacity: 0.6;
}
</style>
