<script setup lang="ts">
import { ref, watch } from "vue";
import { Button } from "../ui/button";
import ActivityIcon from "../ActivityIcon.vue";
import ActivityAnswers from "./ActivityAnswers.vue";
import { useCountdownClock } from "../../composables/useCountdownClock";
import { useMutation } from "../../composables/useMutation";
import { clockLabel } from "../../lib/countdowns";
import { elapsedSeconds, type Realization } from "../../lib/customActivities";
import {
  localDate,
  type Request,
  type Translate,
  type Values,
} from "../../lib/workspace";
const props = defineProps<{
  item: Realization;
  serverNow: string;
  request: Request;
  t: Translate;
  language: string;
  timeZone: string;
  canChange: boolean;
  storageKey: string;
}>();
const emit = defineEmits<{ changed: [] }>();
const now = useCountdownClock(() => props.serverNow);
const editing = ref(false),
  notes = ref(""),
  answers = ref<Values>({}),
  endedAt = ref("");
const { saving, errors, run } = useMutation(props.t);
const key = props.storageKey + ":finish:" + props.item.id;
function edit() {
  try {
    const saved = sessionStorage.getItem(key);
    const draft = saved
      ? JSON.parse(saved)
      : {
          notes: "",
          answers: {},
          ended_at: new Date(
            Math.max(now.value, Date.parse(props.item.started_at)),
          ).toISOString(),
        };
    notes.value = draft.notes;
    answers.value = draft.answers;
    endedAt.value =
      draft.ended_at ||
      new Date(
        Math.max(now.value, Date.parse(props.item.started_at)),
      ).toISOString();
    errors.value = {};
    editing.value = true;
  } catch {
    errors.value = {
      __all__: [props.t("Unable to restore the activity draft.")],
    };
  }
}
watch(
  [notes, answers, endedAt],
  () => {
    if (editing.value) {
      try {
        sessionStorage.setItem(
          key,
          JSON.stringify({
            notes: notes.value,
            answers: answers.value,
            ended_at: endedAt.value,
          }),
        );
      } catch {
        errors.value = {
          __all__: [props.t("Unable to save the activity draft.")],
        };
      }
    }
  },
  { deep: true },
);
function cancel() {
  editing.value = false;
  endedAt.value = "";
  try {
    sessionStorage.setItem(
      key,
      JSON.stringify({
        notes: notes.value,
        answers: answers.value,
        ended_at: null,
      }),
    );
  } catch {
    errors.value = { __all__: [props.t("Unable to save the activity draft.")] };
  }
}
async function finish() {
  await run(
    () =>
      props.request(`custom-activities/entries/${props.item.id}/finish`, {
        version: props.item.version,
        ended_at: endedAt.value,
        notes: notes.value,
        answers: answers.value,
      }),
    () => {
      try {
        sessionStorage.removeItem(key);
      } catch {
        /* The server already confirmed the save. */
      }
      editing.value = false;
      emit("changed");
    },
  );
}
</script>
<template>
  <article class="activity-panel">
    <header class="workspace-toolbar">
      <h3>
        <ActivityIcon kind="custom-activities" :size="24" />{{ item.name }}
      </h3>
      <span class="status-badge">{{
        t(item.ended_at ? "Completed" : "Running")
      }}</span>
    </header>
    <p class="workspace-muted">
      {{ item.child_name }} · {{ item.category_name }}
    </p>
    <p>
      {{ t("Start time") }}:
      {{ localDate(item.started_at, language, timeZone) }}
    </p>
    <p v-if="item.ended_at">
      {{ t("End time") }}: {{ localDate(item.ended_at, language, timeZone) }}
    </p>
    <p class="activity-clock" :aria-label="t('Duration')">
      {{
        clockLabel(
          elapsedSeconds(item, endedAt ? Date.parse(endedAt) : now),
          language,
        )
      }}
    </p>
    <p v-if="item.notes" class="activity-prose">{{ item.notes }}</p>
    <dl v-if="item.ended_at">
      <template v-for="field in item.fields" :key="field.id"
        ><dt>{{ field.label }}</dt>
        <dd>
          {{
            field.kind === "boolean" &&
            typeof item.answers[field.id] === "boolean"
              ? t(item.answers[field.id] ? "Yes" : "No")
              : field.kind === "choice"
                ? field.options.find(
                    (option) => option.id === item.answers[field.id],
                  )?.label
                : field.kind === "number" && item.answers[field.id] != null
                  ? new Intl.NumberFormat(language, {
                      maximumFractionDigits: 6,
                    }).format(Number(item.answers[field.id]))
                  : item.answers[field.id]
          }}
        </dd></template
      >
    </dl>
    <p
      v-for="(messages, keyName) in errors"
      :key="keyName"
      role="alert"
      class="workspace-alert"
    >
      {{ messages.join(" ") }}
    </p>
    <Button v-if="!item.ended_at && canChange && !editing" @click="edit">{{
      t("Finish activity")
    }}</Button>
    <form v-if="editing" class="workspace-form" @submit.prevent="finish">
      <p>{{ t("End time") }}: {{ localDate(endedAt, language, timeZone) }}</p>
      <ActivityAnswers
        v-model="answers"
        :fields="item.fields"
        :t="t"
        :disabled="saving"
      />
      <label
        >{{ t("Notes")
        }}<textarea v-model="notes" maxlength="10000" :disabled="saving" />
      </label>
      <div class="workspace-actions">
        <Button type="submit" :disabled="saving">{{
          t("Finish and save")
        }}</Button
        ><Button
          type="button"
          variant="outline"
          :disabled="saving"
          @click="cancel"
          >{{ t("Cancel") }}</Button
        >
      </div>
    </form>
  </article>
</template>
