<script setup lang="ts">
import { Languages } from "lucide-vue-next";
import type { Translate } from "../../lib/workspace";
defineProps<{
  language: string;
  languages: { code: string; label: string }[];
  busy: boolean;
  t: Translate;
}>();
defineEmits<{ change: [language: string] }>();
</script>
<template>
  <label class="login-language">
    <Languages :size="18" aria-hidden="true" />
    <span>{{ t("Language") }}</span>
    <select
      :value="language"
      :disabled="busy"
      @change="$emit('change', ($event.target as HTMLSelectElement).value)"
    >
      <option
        v-for="option in languages"
        :key="option.code"
        :value="option.code"
      >
        {{ option.label }}
      </option>
    </select>
  </label>
</template>
<style scoped>
.login-language {
  position: absolute;
  top: 1rem;
  right: 1rem;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  max-width: calc(100% - 2rem);
  padding: 0.5rem 0.75rem;
  border: 1px solid var(--border);
  border-radius: 0.75rem;
  color: var(--foreground);
  background: var(--background);
  z-index: 2;
}
select {
  min-width: 0;
  max-width: 15rem;
  color: inherit;
  background: inherit;
}
select:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}
</style>
