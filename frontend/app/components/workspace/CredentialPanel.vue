<script setup lang="ts">
import { onMounted, ref } from "vue";
import { Button } from "../ui/button";
import AsyncState from "./AsyncState.vue";
import { useMutation } from "../../composables/useMutation";
import {
  interpolate,
  localDate,
  type Request,
  type Translate,
} from "../../lib/workspace";
interface ConnectedApp {
  id: number;
  name: string;
  created_at: string;
  last_used_at: string | null;
  revoked_at: string | null;
}
interface Pairing {
  app: ConnectedApp;
  key: string;
  qr: string;
}
const props = defineProps<{
  request: Request;
  t: Translate;
  language: string;
  timeZone: string;
}>();
const apps = ref<ConnectedApp[]>([]),
  busy = ref(true),
  failed = ref(false);
const name = ref(""),
  editing = ref<ConnectedApp | null>(null);
const credentials = ref<Pairing | null>(null),
  copyMessage = ref("");
const confirmation = ref<{
  app: ConnectedApp;
  action: "replace" | "revoke";
} | null>(null);
const { saving, errors, run } = useMutation(props.t);
async function load() {
  busy.value = true;
  failed.value = false;
  try {
    apps.value = await props.request("connected-apps");
  } catch {
    failed.value = true;
  } finally {
    busy.value = false;
  }
}
function hide() {
  credentials.value = null;
  copyMessage.value = "";
}
function cancelEdit() {
  editing.value = null;
  name.value = "";
  errors.value = {};
}
function edit(app: ConnectedApp) {
  editing.value = app;
  name.value = app.name;
  errors.value = {};
}
function update(app: ConnectedApp) {
  apps.value = [app, ...apps.value.filter((item) => item.id !== app.id)];
}
async function save() {
  await run(async () => {
    if (editing.value) {
      const app = await props.request<ConnectedApp>(
        `connected-apps/${editing.value.id}/rename`,
        { name: name.value },
      );
      update(app);
      if (credentials.value?.app.id === app.id) credentials.value.app = app;
    } else {
      hide();
      credentials.value = await props.request<Pairing>("connected-apps", {
        name: name.value,
      });
      update(credentials.value.app);
    }
    cancelEdit();
  });
}
function confirm(app: ConnectedApp, action: "replace" | "revoke") {
  confirmation.value = { app, action };
  errors.value = {};
}
async function perform() {
  if (!confirmation.value) return;
  const { app, action } = confirmation.value;
  await run(async () => {
    hide();
    const result = await props.request<Pairing | ConnectedApp>(
      `connected-apps/${app.id}/${action}`,
      {},
    );
    if (action === "replace") {
      credentials.value = result as Pairing;
      update(credentials.value.app);
    } else update(result as ConnectedApp);
    confirmation.value = null;
  });
}
async function copy() {
  try {
    await navigator.clipboard.writeText(credentials.value!.key);
    copyMessage.value = props.t("Token copied.");
  } catch {
    copyMessage.value = props.t(
      "Unable to copy. Select the token and copy it manually.",
    );
  }
}
onMounted(load);
</script>
<template>
  <section class="workspace-panel editor-panel connected-apps">
    <h2>{{ t("Connected apps") }}</h2>
    <p>
      {{
        t(
          "Give each app or device its own connection. Disconnect one without affecting the others.",
        )
      }}
    </p>
    <AsyncState :busy="busy" :error="failed" :t="t" @retry="load">
      <div
        v-for="(messages, field) in errors"
        :key="field"
        role="alert"
        class="workspace-alert"
      >
        <p v-for="message in messages" :key="message">{{ message }}</p>
      </div>
      <form @submit.prevent="save">
        <label class="workspace-field">
          {{ t("Connection name") }}
          <input
            v-model="name"
            required
            maxlength="100"
            :disabled="saving"
            :placeholder="t('For example, my phone')"
          />
        </label>
        <div class="workspace-actions">
          <Button type="submit" :disabled="saving || !name.trim()">{{
            t(editing ? "Save changes" : "Connect app")
          }}</Button>
          <Button
            v-if="editing"
            type="button"
            variant="outline"
            :disabled="saving"
            @click="cancelEdit"
            >{{ t("Cancel") }}</Button
          >
        </div>
      </form>
      <section
        v-if="credentials"
        class="workspace-panel pairing-panel"
        :aria-label="t('Connect app')"
      >
        <h3>{{ credentials.app.name }}</h3>
        <p>
          {{
            t(
              "Copy the token or scan this QR code in your app. They will only be shown now.",
            )
          }}
        </p>
        <label class="workspace-field"
          >{{ t("API key")
          }}<input
            readonly
            :value="credentials.key"
            autocomplete="off"
            spellcheck="false"
        /></label>
        <div class="workspace-actions">
          <Button variant="outline" @click="copy">{{ t("Copy token") }}</Button>
          <Button variant="outline" @click="hide">{{ t("Hide") }}</Button>
        </div>
        <p v-if="copyMessage" role="status">{{ copyMessage }}</p>
        <img
          :src="credentials.qr"
          :alt="t('Device login QR code')"
          class="device-qr"
        />
        <p>
          {{ t("Keep this key private. It grants access to your account.") }}
        </p>
      </section>
      <p v-if="!apps.length" class="workspace-notice">
        {{ t("No connected apps yet.") }}
      </p>
      <ul v-else class="connection-list">
        <li v-for="app in apps" :key="app.id" class="workspace-panel">
          <h3>{{ app.name }}</h3>
          <p>{{ t(app.revoked_at ? "Revoked" : "Active") }}</p>
          <dl>
            <dt>{{ t("Created") }}</dt>
            <dd>{{ localDate(app.created_at, language, timeZone) }}</dd>
            <dt>{{ t("Last used") }}</dt>
            <dd>
              {{
                app.last_used_at
                  ? localDate(app.last_used_at, language, timeZone)
                  : t("Not used yet")
              }}
            </dd>
          </dl>
          <div class="workspace-actions">
            <Button variant="outline" :disabled="saving" @click="edit(app)">{{
              t("Rename")
            }}</Button>
            <Button
              v-if="!app.revoked_at"
              variant="outline"
              :disabled="saving"
              @click="confirm(app, 'replace')"
              >{{ t("Replace token") }}</Button
            >
            <Button
              v-if="!app.revoked_at"
              variant="outline"
              :disabled="saving"
              @click="confirm(app, 'revoke')"
              >{{ t("Revoke access") }}</Button
            >
          </div>
          <div
            v-if="confirmation?.app.id === app.id"
            class="workspace-alert"
            role="alert"
          >
            <p>
              {{
                interpolate(
                  t(
                    confirmation.action === "replace"
                      ? "Replace the token for {name}? Its current token will stop working."
                      : "Revoke access for {name}? This connection will stop working.",
                  ),
                  { name: app.name },
                )
              }}
            </p>
            <div class="workspace-actions">
              <Button :disabled="saving" @click="perform">{{
                t("Confirm")
              }}</Button>
              <Button
                variant="outline"
                :disabled="saving"
                @click="confirmation = null"
                >{{ t("Cancel") }}</Button
              >
            </div>
          </div>
        </li>
      </ul>
      <p>{{ t("Last use is updated at most every five minutes.") }}</p>
    </AsyncState>
  </section>
</template>
<style scoped>
.connected-apps > p {
  margin-block: 0.5rem 1rem;
}
.connected-apps form {
  margin-block: 1rem;
}
.connection-list > li,
.pairing-panel {
  display: grid;
  gap: 0.75rem;
}
.connection-list {
  list-style: none;
  padding: 0;
  display: grid;
  gap: 1rem;
}
.connection-list h3 {
  overflow-wrap: anywhere;
}
dl {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 0.25rem 1rem;
}
dd {
  margin: 0;
}
.pairing-panel {
  margin-top: 1rem;
}
.device-qr {
  display: block;
  max-width: 100%;
  width: 280px;
  height: auto;
  margin-top: 1rem;
}
@media (max-width: 600px) {
  dl {
    grid-template-columns: 1fr;
  }
  dt {
    font-weight: 600;
  }
  dd {
    margin-bottom: 0.5rem;
  }
}
</style>
