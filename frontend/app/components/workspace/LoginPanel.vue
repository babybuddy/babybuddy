<script setup lang="ts">
import { ref } from "vue";
import { Download, Heart } from "lucide-vue-next";
import { Button } from "../ui/button";
import type { Translate } from "../../lib/workspace";
const props = defineProps<{
  androidVersion?: string | null;
  busy: boolean;
  error: string;
  ready: boolean;
  sandbox: boolean;
  t: Translate;
  signIn: (username: string, password: string) => Promise<void>;
}>();
defineEmits<{ retry: [] }>();
const username = ref(""),
  password = ref("");
async function submit() {
  await props.signIn(username.value, password.value);
  password.value = "";
}
</script>
<template>
  <div class="login-panel">
    <div class="brand"><Heart :size="26" />babybuddy.</div>
    <section class="workspace-panel login-card">
      <h1>{{ t("Welcome back") }}</h1>
      <p>{{ t("Sign in to follow your baby's routine.") }}</p>
      <form class="workspace-form" @submit.prevent="submit">
        <label class="workspace-field"
          >{{ t("Username")
          }}<input
            v-model="username"
            name="username"
            autocomplete="username"
            required
            :disabled="busy" /></label
        ><label class="workspace-field"
          >{{ t("Password")
          }}<input
            v-model="password"
            name="password"
            type="password"
            autocomplete="current-password"
            required
            :disabled="busy"
        /></label>
        <p v-if="error" role="alert" class="workspace-alert">{{ t(error) }}</p>
        <Button type="submit" :disabled="busy || !ready">{{
          t(busy ? "Loading" : "Sign in")
        }}</Button
        ><Button
          v-if="error && !ready"
          type="button"
          variant="outline"
          @click="$emit('retry')"
          >{{ t("Retry") }}</Button
        ><a href="#/reset">{{ t("Forgot password?") }}</a>
      </form>
      <p v-if="sandbox" class="workspace-muted">{{ t("Local workspace") }}</p>
      <Button
        v-if="androidVersion"
        as="a"
        variant="outline"
        class="android-download mt-5 h-auto w-full whitespace-normal py-3"
        href="/api/v2/app-releases/latest/download/"
        download
      >
        <Download aria-hidden="true" />
        <span>{{ t("Download for Android") }} · {{ androidVersion }}</span>
      </Button>
    </section>
  </div>
</template>
<style scoped>
.login-card a.android-download {
  text-decoration: none;
  text-align: center;
  overflow-wrap: anywhere;
}
</style>
