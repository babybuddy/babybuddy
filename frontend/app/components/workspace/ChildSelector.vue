<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from "vue";
import { ChevronDown } from "lucide-vue-next";
import ChildIdentity from "./ChildIdentity.vue";
import type { Child } from "../../lib/types";
import { entryPath, type Translate } from "../../lib/workspace";
const props = defineProps<{
  children: Child[];
  modelValue: string;
  language: string;
  timeZone: string;
  t: Translate;
}>();
const emit = defineEmits<{ "update:modelValue": [value: string] }>();
const panel = ref<HTMLDetailsElement | null>(null);
const selected = computed(() =>
  props.children.find((child) => String(child.id) === props.modelValue),
);
function close(focus = false) {
  if (panel.value) {
    panel.value.open = false;
    if (focus) panel.value.querySelector("summary")?.focus();
  }
}
function choose(value: string) {
  emit("update:modelValue", value);
  close(true);
}
function outside(event: Event) {
  if (!panel.value?.contains(event.target as Node)) close();
}
onMounted(() => document.addEventListener("pointerdown", outside));
onUnmounted(() => document.removeEventListener("pointerdown", outside));
</script>
<template>
  <details
    ref="panel"
    class="child-selector"
    @keydown.esc.prevent="close(true)"
  >
    <summary :aria-label="t('Select child')">
      <ChildIdentity
        :child="selected"
        :language="language"
        :time-zone="timeZone"
        :t="t"
      />
      <ChevronDown :size="16" aria-hidden="true" />
    </summary>
    <div
      class="child-selector-options"
      role="group"
      :aria-label="t('Children')"
    >
      <button type="button" :aria-pressed="!modelValue" @click="choose('')">
        {{ t("All children") }}
      </button>
      <button
        v-for="child in children"
        :key="child.id"
        type="button"
        :aria-pressed="String(child.id) === modelValue"
        @click="choose(String(child.id))"
      >
        <ChildIdentity
          :child="child"
          :language="language"
          :time-zone="timeZone"
          :t="t"
        />
      </button>
      <a
        v-if="selected"
        :href="entryPath('children', selected.id)"
        @click="close()"
        >{{ t("Profile") }}</a
      >
    </div>
  </details>
</template>
