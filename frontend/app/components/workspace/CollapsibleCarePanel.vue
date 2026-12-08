<script setup lang="ts">
import { useId } from "vue";
import { ChevronDown, ChevronUp } from "lucide-vue-next";
import ActivityIcon from "../ActivityIcon.vue";
import type { Translate } from "../../lib/workspace";
defineProps<{
  title: string;
  icon: string;
  count: number;
  collapsed: boolean;
  language: string;
  t: Translate;
}>();
defineEmits<{ "update:collapsed": [value: boolean] }>();
const contentId = useId();
</script>
<template>
  <section class="workspace-panel collapsible-care">
    <div class="care-panel-heading">
      <h3>
        <ActivityIcon :kind="icon" />{{ title }}
        <span class="workspace-muted"
          >({{ new Intl.NumberFormat(language).format(count) }})</span
        >
      </h3>
      <button
        type="button"
        class="care-panel-toggle"
        :aria-expanded="!collapsed"
        :aria-controls="contentId"
        :aria-label="
          t(collapsed ? 'Expand {name}' : 'Collapse {name}').replace(
            '{name}',
            title,
          )
        "
        @click="$emit('update:collapsed', !collapsed)"
      >
        <component
          :is="collapsed ? ChevronDown : ChevronUp"
          :size="18"
          aria-hidden="true"
        />{{ t(collapsed ? "Expand" : "Collapse") }}
      </button>
    </div>
    <div :id="contentId" v-show="!collapsed"><slot /></div>
  </section>
</template>
<style scoped>
.care-panel-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
}
.care-panel-heading h3 {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin: 0;
}
.care-panel-toggle {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0.35rem 0.55rem;
  border: 1px solid var(--border);
  border-radius: 0.5rem;
  color: var(--foreground);
  background: var(--background);
  cursor: pointer;
}
.care-panel-toggle:hover {
  background: var(--muted);
}
.care-panel-toggle:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}
</style>
