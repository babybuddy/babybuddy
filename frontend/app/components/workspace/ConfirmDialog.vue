<script setup lang="ts">
import { onMounted, onUnmounted, ref } from "vue";
import { Button } from "../ui/button";
import type { Translate } from "../../lib/workspace";
withDefaults(
  defineProps<{
    label: string;
    busy: boolean;
    error?: string;
    t: Translate;
    requireName?: boolean;
  }>(),
  { requireName: false },
);
defineEmits<{ confirm: [value: string]; cancel: [] }>();
const input = ref(""),
  panel = ref<HTMLElement | null>(null);
const previous = document.activeElement as HTMLElement | null;
onMounted(() => panel.value?.focus());
onUnmounted(() => previous?.focus());
function trap(event: KeyboardEvent) {
  const elements = Array.from(
    panel.value!.querySelectorAll<HTMLElement>("input,button:not(:disabled)"),
  );
  const index = elements.indexOf(document.activeElement as HTMLElement);
  event.preventDefault();
  elements[
    (index + (event.shiftKey ? -1 : 1) + elements.length) % elements.length
  ]?.focus();
}
</script>
<template>
  <div class="dialog-backdrop">
    <section
      ref="panel"
      role="dialog"
      aria-modal="true"
      :aria-label="t('Confirm deletion')"
      tabindex="-1"
      class="workspace-dialog"
      @keydown.esc="!busy && $emit('cancel')"
      @keydown.tab="trap"
    >
      <h2>{{ t("Confirm deletion") }}</h2>
      <p>
        {{
          t(
            requireName
              ? "To confirm this action. Type the full name of the child below."
              : "Delete this entry?",
          )
        }}
      </p>
      <strong>{{ label }}</strong><label v-if="requireName"
        >{{ t("Confirmation")
        }}<input v-model="input" autocomplete="off" :disabled="busy"
      /></label>
      <p v-if="error" role="alert" class="field-error">{{ error }}</p>
      <div class="workspace-actions">
        <Button
          variant="destructive"
          :disabled="busy || (requireName && input !== label)"
          @click="$emit('confirm', requireName ? input : '')"
          >{{ t("Delete") }}</Button><Button
          variant="outline"
          :disabled="busy"
          @click="$emit('cancel')"
          >{{ t("Cancel") }}</Button
        >
      </div>
    </section>
  </div>
</template>
