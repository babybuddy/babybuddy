<script setup lang="ts">
import { ref } from "vue";
import DateTimeField from "./DateTimeField.vue";
import { Button } from "../ui/button";
import { useMutation } from "../../composables/useMutation";
import { localDate, type Request, type Translate } from "../../lib/workspace";
import type { AgendaItem } from "../../lib/calendar";
const props = defineProps<{
  item: AgendaItem;
  request: Request;
  t: Translate;
  language: string;
  timeZone: string;
}>();
const emit = defineEmits<{ changed: []; editing: [value: boolean] }>();
const mode = ref<"now" | "explicit" | null>(null),
  takenAt = ref(""),
  requestKey = ref("");
const { saving, errors, run } = useMutation(props.t);
function open(value: "now" | "explicit") {
  mode.value = value;
  requestKey.value = crypto.randomUUID();
  takenAt.value = "";
  errors.value = {};
  emit("editing", true);
}
function close() {
  mode.value = null;
  emit("editing", false);
}
async function confirm() {
  await run(
    () =>
      props.request(
        "treatments/" +
          props.item.treatment_id +
          (props.item.unscheduled ? "/record" : "/confirm"),
        {
          ...(props.item.unscheduled
            ? {}
            : {
                scheduled_at: props.item.at,
                confirm_early: Boolean(props.item.is_future),
              }),
          expected_signature: props.item.signature,
          request_key: requestKey.value,
          time_mode: mode.value,
          taken_at: mode.value === "explicit" ? takenAt.value : null,
        },
      ),
    () => {
      close();
      emit("changed");
    },
  );
}
</script>
<template>
  <div class="dose-confirmation">
    <p v-if="item.taken_at" class="dose-taken">
      {{ t("Taken") }} · {{ localDate(item.taken_at, language, timeZone) }}
      <a :href="'#/entries/medication/' + item.medication_id">{{
        t("View record")
      }}</a>
    </p>
    <p v-else-if="item.status === 'skipped'" class="workspace-muted">
      {{ t("Not given") }}
    </p>
    <template v-else-if="item.can_confirm">
      <div v-if="!mode" class="workspace-actions">
        <Button @click="open('now')">{{ t("Given now") }}</Button>
        <Button variant="outline" @click="open('explicit')">{{
          t("Given earlier")
        }}</Button>
      </div>
      <form v-else class="dose-confirm-form" @submit.prevent="confirm">
        <p v-if="item.is_future">
          {{ t("This dose is scheduled for a future time.") }}
        </p>
        <p>
          {{
            t(
              mode === "now"
                ? "Record the administration time using the server clock."
                : "Enter the actual administration time.",
            )
          }}
        </p>
        <label v-if="mode === 'explicit'" :for="'field-dose-taken-' + item.id"
          >{{ t("Time Taken") }}
          <DateTimeField
            v-model="takenAt"
            :field="{
              name: 'dose-taken-' + item.id,
              type: 'datetime-local',
              step: '1',
              required: true,
              disabled: saving,
            }"
          />
          <span class="workspace-muted">{{ timeZone }}</span>
        </label>
        <p
          v-for="message in Object.values(errors).flat()"
          :key="message"
          role="alert"
        >
          {{ message }}
        </p>
        <p v-if="Object.keys(errors).length" class="workspace-muted">
          {{
            t(
              "Refresh the list to check whether this dose was already recorded.",
            )
          }}
        </p>
        <div class="workspace-actions">
          <Button type="submit" :disabled="saving">{{
            t(saving ? "Saving" : "Confirm administration")
          }}</Button>
          <Button
            type="button"
            variant="outline"
            :disabled="saving"
            @click="close"
            >{{ t("Cancel") }}</Button
          >
        </div>
      </form>
    </template>
    <p v-else class="workspace-muted">{{ t("Scheduled dose") }}</p>
  </div>
</template>
