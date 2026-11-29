<script setup lang="ts">
import { onMounted, onUnmounted, ref } from "vue";
import { SunMoon } from "lucide-vue-next";
defineProps<{ t: (key: string) => string }>();
const mode = ref("system");
let media: MediaQueryList | undefined;
function apply() {
  document.documentElement.dataset.theme =
    mode.value === "system" ? (media?.matches ? "dark" : "light") : mode.value;
}
function change() {
  apply();
  try {
    localStorage.setItem("babybuddy-theme", mode.value);
  } catch {
    /* Storage can be disabled. */
  }
}
onMounted(() => {
  try {
    const saved = localStorage.getItem("babybuddy-theme");
    if (saved === "light" || saved === "dark") mode.value = saved;
  } catch {
    /* Use the system theme. */
  }
  media = window.matchMedia?.("(prefers-color-scheme: dark)");
  media?.addEventListener("change", apply);
  apply();
});
onUnmounted(() => media?.removeEventListener("change", apply));
</script>
<template>
  <label class="theme-toggle"
    ><SunMoon :size="17" /><span class="sr-only">{{ t("Theme") }}</span
    ><select v-model="mode" :aria-label="t('Theme')" @change="change">
      <option value="system">{{ t("System theme") }}</option>
      <option value="light">{{ t("Light theme") }}</option>
      <option value="dark">{{ t("Dark theme") }}</option>
    </select></label
  >
</template>
