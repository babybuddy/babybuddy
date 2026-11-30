<script setup lang="ts">
import { ref } from "vue";
import { Button } from "../ui/button";
import ActivityIcon from "../ActivityIcon.vue";
import TimerClock from "./TimerClock.vue";
import ConfirmDialog from "./ConfirmDialog.vue";
import { useTimer } from "../../composables/useTimer";
import { useMutation } from "../../composables/useMutation";
import {
  entryPath,
  localDate,
  interpolate,
  type Request,
  type Resource,
  type Translate,
} from "../../lib/workspace";
const props = defineProps<{
  id: string;
  request: Request;
  resources: Resource[];
  t: Translate;
  language: string;
  timeZone: string;
}>();
const emit = defineEmits<{ changed: [] }>();
const { data, loading, error, stopped, elapsed, reload } = useTimer(
  () => props.id,
  props.request,
);
const { saving, errors, run } = useMutation(props.t);
const deleting = ref(false);
async function restart() {
  await run(
    () => props.request(`workspace/timers/${props.id}/restart`, {}),
    reload,
  );
}
async function remove(confirmation: string) {
  await run(
    () =>
      props.request(`workspace/resources/timers/${props.id}/delete`, {
        confirmation,
      }),
    () => {
      deleting.value = false;
      emit("changed");
      location.hash = "#/timers";
    },
  );
}
</script>
<template>
  <section class="workspace-panel timer-detail">
    <div class="workspace-toolbar">
      <h2>{{ data?.name ?? t("Timer") }}</h2>
      <Button as="a" href="#/timers" variant="ghost">{{ t("Back") }}</Button>
    </div>
    <p v-if="loading" role="status">{{ t("Loading") }}</p>
    <div v-if="error" role="alert" class="workspace-alert">
      <p>{{ t("Unable to refresh this timer. Please try again.") }}</p>
      <Button variant="outline" @click="reload">{{ t("Retry") }}</Button>
    </div>
    <p v-if="stopped" role="status" class="workspace-alert">
      {{ t("This timer has already been stopped.") }}
    </p>
    <template v-if="data"
      ><TimerClock :seconds="elapsed" :language="language" :t="t" />
      <h3 v-if="data.child">{{ data.child }}</h3>
      <p class="workspace-muted">
        {{
          interpolate(t("Started {time}"), {
            time: localDate(data.start_at, language, timeZone),
          })
        }}
      </p>
      <p class="workspace-muted">
        {{ interpolate(t("Created by {user}"), { user: data.owner }) }}
      </p>
      <div v-if="!stopped" class="timer-controls">
        <div v-if="data.can_convert" class="timer-activities">
          <Button
            v-for="item in resources.filter(
              (item) =>
                ['feedings', 'pumping', 'sleep', 'tummy-times'].includes(
                  item.kind,
                ) && item.can_add,
            )"
            :key="item.kind"
            as="a"
            :href="entryPath(item.kind, 'new', 'timer_id=' + id)"
            ><ActivityIcon :kind="item.kind" :size="22" />{{
              item.label
            }}</Button
          >
          <p>{{ t("Choose the activity to record this elapsed time.") }}</p>
        </div>
        <div class="workspace-actions">
          <Button
            v-if="data.can_change"
            as="a"
            variant="outline"
            :href="entryPath('timers', id, 'edit=true')"
            >{{ t("Edit") }}</Button
          ><Button
            v-if="data.can_change"
            variant="outline"
            :disabled="saving"
            @click="restart"
            >{{ t("Restart timer") }}</Button
          ><Button
            v-if="data.can_delete"
            variant="outline"
            :disabled="saving"
            @click="deleting = true"
            >{{ t("Delete") }}</Button
          >
        </div>
      </div>
      <p
        v-for="message in errors.__all__"
        :key="message"
        role="alert"
        class="workspace-alert"
      >
        {{ message }}
      </p>
      <ConfirmDialog
        v-if="deleting"
        :label="data.name"
        :busy="saving"
        :error="(errors.confirmation ?? errors.__all__)?.join(' ')"
        :t="t"
        @confirm="remove"
        @cancel="deleting = false"
    /></template>
  </section>
</template>
