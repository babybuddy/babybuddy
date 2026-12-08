<script setup lang="ts">
import { computed, ref } from "vue";
import { dayKey } from "../../lib/records";
import AsyncState from "./AsyncState.vue";
import DataForm from "./DataForm.vue";
import ToggleChoice from "./ToggleChoice.vue";
import { useResource } from "../../composables/useResource";
import { useMutation } from "../../composables/useMutation";
import type {
  FormField,
  Request,
  Translate,
  Values,
} from "../../lib/workspace";
const props = defineProps<{
  request: Request;
  t: Translate;
  language: string;
  childId: string;
  serverNow: string;
  timeZone: string;
}>();
const seenBefore = ref(false),
  observedOn = ref("");
const today = computed(() => dayKey(props.serverNow, props.timeZone));
const { data, busy, error, reload } = useResource(
  () => props.language,
  () => props.request<{ fields: FormField[] }>("milestones/definitions/form"),
);
const { saving, errors, run } = useMutation(props.t);
const seenField = computed<FormField>(() => ({
  name: "seen_before",
  label: props.t("Seen before"),
  type: "checkbox",
  required: false,
  disabled: saving.value,
  help: "",
  value: false,
  options: [],
  file_url: null,
  max_length: null,
  step: "any",
}));
function back() {
  location.hash = "#/milestones";
}
async function save(values: Values) {
  await run(
    () =>
      props.request("milestones/definitions", {
        ...values,
        seen_before: seenBefore.value,
        child_id: props.childId ? Number(props.childId) : null,
        achieved_on:
          seenBefore.value && observedOn.value ? observedOn.value : null,
      }),
    back,
  );
}
</script>
<template>
  <section class="workspace-panel editor-panel">
    <h1>{{ t("New developmental milestone") }}</h1>
    <p>
      {{
        t(
          "This milestone will be available for all children. Achievements are recorded separately for each child.",
        )
      }}
    </p>
    <AsyncState :busy="busy" :error="error" :t="t" @retry="reload">
      <DataForm
        v-if="data"
        :fields="data.fields"
        :errors="errors"
        :busy="saving"
        :t="t"
        :submit-label="t('Create milestone')"
        :sticky-actions="true"
        @submit="save"
        @cancel="back"
      >
        <ToggleChoice :field="seenField" v-model="seenBefore" />
        <div v-if="seenBefore" class="workspace-field">
          <label for="milestone-earlier-date">{{ t("First seen on") }}</label>
          <div>
            <input
              id="milestone-earlier-date"
              v-model="observedOn"
              type="date"
              required
              :max="today"
              :disabled="saving"
              aria-describedby="earlier-observation-help earlier-observation-error"
            />
            <p id="earlier-observation-help">
              {{
                t(
                  "Record an earlier observation for the child selected in the header.",
                )
              }}
            </p>
            <p v-if="!childId">
              {{ t("Select a child to record an earlier observation.") }}
            </p>
            <p id="earlier-observation-error" role="alert" class="field-error">
              {{
                [
                  ...(errors.achieved_on ?? []),
                  ...(errors.child_id ?? []),
                ].join(" ")
              }}
            </p>
          </div>
        </div>
      </DataForm>
    </AsyncState>
  </section>
</template>
