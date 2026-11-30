<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from "vue";
import { Plus, Timer } from "lucide-vue-next";
import ActivityIcon from "../ActivityIcon.vue";
import { useQuickTimer } from "../../composables/useQuickTimer";
import {
  entryPath,
  type Request,
  type Resource,
  type Translate,
} from "../../lib/workspace";
import type { Child } from "../../lib/types";
const props = defineProps<{
  resources: Resource[];
  children: Child[];
  childId: string;
  request: Request;
  t: Translate;
}>();
const panel = ref<HTMLDetailsElement | null>(null);
const activityOrder = [
  "changes",
  "feedings",
  "medication",
  "pumping",
  "notes",
  "sleep",
  "tummy-times",
];
const entries = computed(() => {
  const permitted = props.resources.filter(
    (item) =>
      item.can_add &&
      item.kind !== "medication" &&
      ["activities", "measurements", "medication", "calendar"].includes(
        item.group,
      ),
  );
  return [
    ...activityOrder.flatMap((kind) =>
      permitted.filter((item) => item.kind === kind),
    ),
    ...permitted.filter((item) => !activityOrder.includes(item.kind)),
  ];
});
const canStart = computed(() =>
  props.resources.some((item) => item.kind === "timers" && item.can_add),
);
const { start, saving, errors } = useQuickTimer(props.request, props.t);
function close(focus = false) {
  if (panel.value) {
    panel.value.open = false;
    if (focus) panel.value.querySelector("summary")?.focus();
  }
}
function outside(event: PointerEvent) {
  if (!panel.value?.contains(event.target as Node)) close();
}
async function quickStart(childId: string) {
  await start(childId);
  if (!errors.value.__all__) close();
}
onMounted(() => document.addEventListener("pointerdown", outside));
onUnmounted(() => document.removeEventListener("pointerdown", outside));
</script>
<template>
  <details
    v-if="entries.length || canStart"
    ref="panel"
    class="quick-add"
    @keydown.esc.prevent="close(true)"
  >
    <summary class="quick-add-trigger">
      <Plus :size="18" aria-hidden="true" />{{ t("Add") }}
    </summary>
    <nav class="quick-add-panel" :aria-label="t('Add')">
      <template v-for="item in entries" :key="item.kind"
        ><a
          :href="
            entryPath(item.kind, 'new', childId ? 'child_id=' + childId : '')
          "
          @click="close()"
          ><ActivityIcon :kind="item.kind" :size="20" />{{ item.label }}</a
        ><a
          v-if="item.kind === 'feedings'"
          :href="
            entryPath(
              'feedings',
              'new',
              'bottle=true' + (childId ? '&child_id=' + childId : ''),
            )
          "
          @click="close()"
          ><ActivityIcon kind="feedings" :size="20" />{{
            t("Bottle feeding")
          }}</a
        ></template
      >
      <div v-if="canStart" class="quick-timer-actions">
        <button
          v-if="childId || children.length <= 1"
          type="button"
          :disabled="saving"
          @click="quickStart(childId)"
        >
          <Timer :size="20" aria-hidden="true" />{{
            t("Quick Start Timer")
          }}</button
        ><template v-else
          ><p>{{ t("Quick Start Timer") }}</p>
          <button
            v-for="child in children"
            :key="child.id"
            type="button"
            :disabled="saving"
            @click="quickStart(String(child.id))"
          >
            {{ child.name }}
          </button></template
        >
      </div>
      <p
        v-for="message in errors.__all__"
        :key="message"
        role="alert"
        class="workspace-alert"
      >
        {{ message }}
      </p>
    </nav>
  </details>
</template>
