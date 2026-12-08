<script setup lang="ts">
import { ref } from "vue";
import { Button } from "../ui/button";
import { useMutation } from "../../composables/useMutation";
import type { CountdownPreset } from "../../lib/countdowns";
import type { Request, Translate } from "../../lib/workspace";
const props = defineProps<{
  preset?: CountdownPreset;
  request: Request;
  t: Translate;
}>();
const emit = defineEmits<{ saved: []; cancel: [] }>();
const reason = ref(props.preset?.reason ?? ""),
  minutes = ref(props.preset?.minutes ?? 20),
  active = ref(props.preset?.active ?? true);
const { saving, errors, run } = useMutation(props.t);
async function save() {
  await run(
    () =>
      props.request(
        "countdown-presets" + (props.preset ? "/" + props.preset.id : ""),
        {
          reason: reason.value,
          minutes: minutes.value,
          active: active.value,
          version: props.preset?.version ?? null,
        },
      ),
    () => emit("saved"),
  );
}
</script>
<template>
  <form class="workspace-panel countdown-editor" @submit.prevent="save">
    <h3>{{ t(preset ? "Edit countdown preset" : "New countdown preset") }}</h3>
    <label for="countdown-reason">{{ t("Reason") }}</label
    ><input
      id="countdown-reason"
      v-model="reason"
      required
      maxlength="255"
      :disabled="saving"
      :placeholder="t('For example, burping')"
    /><label for="countdown-minutes">{{ t("Duration in minutes") }}</label
    ><input
      id="countdown-minutes"
      v-model.number="minutes"
      type="number"
      min="1"
      max="1440"
      step="1"
      required
      :disabled="saving"
    /><label v-if="preset"
      ><input v-model="active" type="checkbox" :disabled="saving" />
      {{ t("Active preset") }}</label
    >
    <p
      v-for="message in Object.values(errors).flat()"
      :key="message"
      role="alert"
    >
      {{ message }}
    </p>
    <div class="workspace-actions">
      <Button type="submit" :disabled="saving">{{ t("Save") }}</Button
      ><Button
        variant="outline"
        type="button"
        :disabled="saving"
        @click="emit('cancel')"
        >{{ t("Cancel") }}</Button
      >
    </div>
  </form>
</template>
