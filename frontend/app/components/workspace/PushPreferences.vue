<script setup lang="ts">
import { ref } from "vue";
import { Button } from "../ui/button";
import { enablePush, pushSupported, type PushSettings } from "../../lib/push";
import { useResource } from "../../composables/useResource";
import { useMutation } from "../../composables/useMutation";
import type { Request, Translate } from "../../lib/workspace";
const props = defineProps<{ request: Request; t: Translate }>();
const { data, error, reload } = useResource(
  () => "push",
  () => props.request<PushSettings>("push"),
);
const { saving, errors, run } = useMutation(props.t);
const enabled = ref(false);
async function enable() {
  await run(
    () => enablePush(props.request, data.value!.public_key),
    () => {
      enabled.value = true;
      reload();
    },
  );
}
async function disable(id: number) {
  await run(
    () => props.request("push/subscriptions/" + id + "/disable", {}),
    () => {
      enabled.value = false;
      reload();
    },
  );
}
</script>
<template>
  <details class="workspace-panel push-preferences">
    <summary>{{ t("Countdown notifications") }}</summary>
    <p>
      {{
        t(
          "Enable notifications on this device to receive the end alert with the page closed.",
        )
      }}
    </p>
    <p v-if="error" role="alert">
      {{ t("Unable to load. Please try again.") }}
    </p>
    <p v-else-if="data && !data.configured">
      {{ t("Notifications are not configured on this server.") }}
    </p>
    <p v-else-if="!pushSupported()">
      {{ t("This browser does not support push notifications here.") }}
    </p>
    <Button v-else-if="data" :disabled="saving" @click="enable">{{
      t(
        enabled
          ? "Notifications enabled on this device"
          : "Enable on this device",
      )
    }}</Button>
    <ul v-if="data">
      <li
        v-for="device in data.devices.filter((d) => d.active)"
        :key="device.id"
      >
        {{ t("Registered device") }} #{{ device.id }}
        <Button
          variant="outline"
          :disabled="saving"
          @click="disable(device.id)"
          >{{ t("Disable") }}</Button
        >
      </li>
    </ul>
    <p
      v-for="message in Object.values(errors).flat()"
      :key="message"
      role="alert"
    >
      {{ message }}
    </p>
  </details>
</template>
