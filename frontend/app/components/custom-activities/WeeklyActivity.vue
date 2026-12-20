<script setup lang="ts">
import { weekday } from "./weeklyDay";
import WeeklyFields from "./WeeklyFields.vue";
import { ref } from "vue";
import { Button } from "../ui/button";
import type { Translate, Request } from "../../lib/workspace";
import { useMutation } from "../../composables/useMutation";
export interface Rule {
  definition_id: number;
  version: number;
  weekdays: number[];
  at: string;
  zone: string;
  planned_at: string | null;
  today: boolean;
}
const props = defineProps<{
  rule?: Rule;
  definitionId: number;
  childId: string;
  language: string;
  timeZone: string;
  t: Translate;
  request: Request;
  edit: boolean;
  record: boolean;
}>();
const emit = defineEmits<{ refresh: [started: boolean] }>();
const { saving, errors, run } = useMutation(props.t);
const days = ref<number[]>([]),
  at = ref(""),
  editing = ref(false),
  version = ref(0),
  zone = ref("");
function open() {
  days.value = props.rule?.weekdays.slice() ?? [];
  at.value = props.rule?.at ?? "08:00";
  version.value = props.rule?.version ?? 0;
  zone.value = props.rule?.zone ?? props.timeZone;
  editing.value = true;
}
function submit(action: "save" | "pause" | "start" | "skip") {
  const save = action === "save" || action === "pause";
  const data = save
    ? {
        version: version.value,
        ...(action === "pause" ? { paused: true } : {}),
        weekdays: action === "pause" ? props.rule!.weekdays : days.value,
        at: action === "pause" ? props.rule!.at : at.value,
        zone: zone.value,
      }
    : {
        version: props.rule!.version,
        action,
        planned_at: props.rule!.planned_at,
      };
  return run(
    () =>
      props.request(
        save
          ? "custom-activities/schedules"
          : "custom-activities/schedules/decision",
        {
          child_id: Number(props.childId),
          definition_id: props.definitionId,
          ...data,
        },
      ),
    () => {
      editing.value = false;
      emit("refresh", action === "start");
    },
  );
}
</script>
<template>
  <div>
    <p v-if="rule?.planned_at">
      {{ rule.weekdays.map((i) => weekday(language, i)).join(", ") }} ·
      {{ rule.at }} ({{ rule.zone }})<br />
      {{ t("Next activity") }} ·
      {{
        new Intl.DateTimeFormat(language, {
          dateStyle: "medium",
          timeStyle: "short",
          timeZone,
        }).format(new Date(rule.planned_at))
      }}
    </p>
    <p v-else-if="rule">{{ t("Repetition paused") }}</p>
    <div v-if="rule?.today && record" class="workspace-actions">
      <Button :disabled="saving" @click="submit('start')">{{
        t("Start scheduled activity")
      }}</Button>
      <Button variant="outline" :disabled="saving" @click="submit('skip')">{{
        t("Skip today")
      }}</Button>
    </div>
    <Button v-if="edit && !editing" variant="outline" @click="open">{{
      t("Repeat weekly")
    }}</Button>
    <fieldset v-if="edit && editing" :disabled="saving">
      <legend>{{ t("Repeat weekly") }}</legend>
      <WeeklyFields
        v-model:days="days"
        v-model:at="at"
        :language="language"
        :zone="zone"
        :t="t"
      />
      <div class="workspace-actions">
        <Button :disabled="!at || !days.length" @click="submit('save')">{{
          t("Save")
        }}</Button>
        <Button
          v-if="rule?.planned_at"
          variant="outline"
          @click="submit('pause')"
          >{{ t("Pause repetition") }}</Button
        >
        <Button variant="outline" @click="editing = false">{{
          t("Cancel")
        }}</Button>
      </div>
    </fieldset>
    <p
      v-for="message in Object.values(errors).flat()"
      :key="message"
      role="alert"
    >
      {{ message }}
    </p>
  </div>
</template>
