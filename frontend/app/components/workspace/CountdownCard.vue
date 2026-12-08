<script setup lang="ts">
import { computed, ref } from "vue";
import { Button } from "../ui/button";
import ActivityIcon from "../ActivityIcon.vue";
import { useCountdownClock } from "../../composables/useCountdownClock";
import { useMutation } from "../../composables/useMutation";
import {
  remaining,
  progress,
  clockLabel,
  type CountdownActivity,
} from "../../lib/countdowns";
import { localDate, type Request, type Translate } from "../../lib/workspace";
const props = defineProps<{
  item: CountdownActivity;
  serverNow: string;
  request: Request;
  t: Translate;
  language: string;
  timeZone: string;
  canChange: boolean;
}>();
const emit = defineEmits<{ changed: []; editing: [value: boolean] }>();
const now = useCountdownClock(() => props.serverNow);
const seconds = computed(() => remaining(props.item.due_at, now.value));
const editing = ref(false),
  notes = ref(props.item.notes);
const { saving, errors, run } = useMutation(props.t);
function edit(value: boolean) {
  editing.value = value;
  notes.value = props.item.notes;
  emit("editing", value);
}
async function save() {
  await run(
    () =>
      props.request(`countdowns/${props.item.id}/notes`, {
        notes: notes.value,
        version: props.item.version,
      }),
    () => {
      edit(false);
      emit("changed");
    },
  );
}
async function cancel() {
  await run(
    () => props.request(`countdowns/${props.item.id}/cancel`, {}),
    () => emit("changed"),
  );
}
</script>
<template>
  <article class="workspace-panel countdown-card">
    <header>
      <ActivityIcon kind="countdowns" :size="24" />
      <h3>{{ item.reason }}</h3>
      <span class="countdown-status">{{
        t(
          item.status === "running"
            ? "Running"
            : item.status === "completed"
              ? "Completed"
              : "Cancelled",
        )
      }}</span>
    </header>
    <p>
      {{ item.child }} <span class="workspace-muted">· {{ item.owner }}</span>
    </p>
    <template v-if="item.status === 'running'">
      <div
        class="countdown-clock"
        role="timer"
        :aria-label="t('Time remaining')"
      >
        {{ clockLabel(seconds, language) }}
      </div>
      <progress
        :value="progress(seconds, item.duration_seconds)"
        max="100"
        :aria-label="t('Countdown progress')"
      />
      <p>{{ t("Ends at") }} {{ localDate(item.due_at, language, timeZone) }}</p>
      <p v-if="seconds === 0" role="status">
        {{ t("Time ended — waiting for server confirmation.") }}
      </p>
      <Button
        v-if="canChange && seconds > 0"
        variant="outline"
        :disabled="saving"
        @click="cancel"
        >{{ t("Cancel countdown") }}</Button
      >
    </template>
    <template v-else>
      <p>
        {{ t("Duration") }}: {{ clockLabel(item.elapsed_seconds, language) }}
      </p>
      <p class="workspace-muted">
        {{ localDate(item.started_at, language, timeZone) }} —
        {{ localDate(item.ended_at!, language, timeZone) }}
      </p>
      <p v-if="!editing" class="countdown-notes">{{ item.notes }}</p>
      <Button
        v-if="canChange && !editing"
        variant="outline"
        @click="edit(true)"
        >{{ t(item.notes ? "Edit notes" : "Add notes") }}</Button
      >
      <form v-if="editing" @submit.prevent="save">
        <label :for="'countdown-notes-' + item.id">{{ t("Notes") }}</label
        ><textarea
          :id="'countdown-notes-' + item.id"
          v-model="notes"
          maxlength="10000"
          :disabled="saving"
        />
        <div class="workspace-actions">
          <Button type="submit" :disabled="saving">{{ t("Save") }}</Button
          ><Button
            variant="outline"
            type="button"
            :disabled="saving"
            @click="edit(false)"
            >{{ t("Cancel") }}</Button
          >
        </div>
      </form>
    </template>
    <p
      v-for="message in Object.values(errors).flat()"
      :key="message"
      role="alert"
    >
      {{ message }}
    </p>
  </article>
</template>
