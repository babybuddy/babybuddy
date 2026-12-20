<script setup lang="ts">
import { onMounted } from "vue";
import { useCare } from "../composables/useCare";
import { useWorkspaceRoute } from "../composables/useWorkspaceRoute";
import LanguageSelect from "./workspace/LanguageSelect.vue";
import ThemeToggle from "./ThemeToggle.vue";
import LoginPanel from "./workspace/LoginPanel.vue";
import WorkspaceShell from "./workspace/WorkspaceShell.vue";
import PasswordReset from "./workspace/PasswordReset.vue";
const {
  session,
  data,
  busy,
  error,
  t,
  load,
  signIn,
  signOut,
  request,
  changeLanguage,
} = useCare();
const route = useWorkspaceRoute();
onMounted(load);
</script>
<template>
  <ThemeToggle :t="t" />
  <LanguageSelect
    v-if="session && !session.username"
    :language="session.language"
    :languages="session.languages ?? []"
    :busy="busy"
    :t="t"
    @change="changeLanguage"
  />
  <div v-if="route.parts[0] === 'reset' && session" class="login-panel">
    <p v-if="error" role="alert" class="workspace-alert">{{ t(error) }}</p>
    <PasswordReset
      :key="route.parts.join('/')"
      :uid="route.parts[1]"
      :token="route.parts[2]"
      :request="request"
      :t="t"
    />
  </div>
  <LoginPanel
    v-else-if="!session?.username"
    :busy="busy"
    :error="error"
    :ready="!!session"
    :android-version="session?.android_version"
    :sandbox="!!session?.sandbox"
    :t="t"
    :sign-in="signIn"
    @retry="load"
  /><template v-else
    ><p v-if="error" role="alert" class="workspace-alert">{{ t(error) }}</p>
    <WorkspaceShell
      :session="session"
      :data="data"
      :request="request"
      :t="t"
      :busy="busy"
      :route="route"
      @refresh="load"
      @sign-out="signOut"
  /></template>
</template>
