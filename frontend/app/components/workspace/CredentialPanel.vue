<script setup lang="ts">
import { ref } from "vue";
import { Button } from "../ui/button";
import { useMutation } from "../../composables/useMutation";
import type { Request, Translate } from "../../lib/workspace";
const props = defineProps<{ request: Request; t: Translate }>();
const credentials = ref<{ key: string; device: string; qr: string } | null>(
    null,
  ),
  confirming = ref(false);
const { saving, errors, run } = useMutation(props.t);
async function reveal(regenerate = false) {
  await run(async () => {
    credentials.value = await props.request(
      "workspace/credentials" + (regenerate ? "?regenerate=true" : ""),
      {},
    );
    confirming.value = false;
  });
}
</script>
<template>
  <section class="workspace-panel editor-panel">
    <h2>{{ t("API and devices") }}</h2>
    <p>{{ t("Keep this key private. It grants access to your account.") }}</p>
    <p
      v-for="message in errors.__all__"
      :key="message"
      role="alert"
      class="workspace-alert"
    >
      {{ message }}
    </p>
    <Button v-if="!credentials" :disabled="saving" @click="reveal()">{{
      t("Show API key")
    }}</Button
    ><template v-else
      ><label class="workspace-field"
        >{{ t("API key") }}<input readonly :value="credentials.key" /></label
      ><img
        :src="credentials.qr"
        :alt="t('Device login QR code')"
        class="device-qr"
      />
      <p>{{ t("Scan this code with a compatible Baby Buddy client.") }}</p>
      <div class="workspace-actions">
        <Button
          variant="outline"
          :disabled="saving"
          @click="credentials = null"
          >{{ t("Hide") }}</Button
        ><Button
          variant="outline"
          :disabled="saving"
          @click="confirming = true"
          >{{ t("Replace API key") }}</Button
        >
      </div>
      <div v-if="confirming" class="workspace-alert">
        <p>
          {{
            t("Replacing the key disconnects devices using the previous key.")
          }}
        </p>
        <div class="workspace-actions">
          <Button :disabled="saving" @click="reveal(true)">{{
            t("Confirm replacement")
          }}</Button
          ><Button
            variant="outline"
            :disabled="saving"
            @click="confirming = false"
            >{{ t("Cancel") }}</Button
          >
        </div>
      </div></template
    >
  </section>
</template>
