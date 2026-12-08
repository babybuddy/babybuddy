<script setup lang="ts">
import { computed } from "vue";
import type { Child } from "../../lib/types";
import { entryPath, localDate, type Translate } from "../../lib/workspace";
import ActivityIcon from "../ActivityIcon.vue";
const props = defineProps<{
  children: Child[];
  childId: string;
  language: string;
  timeZone: string;
  t: Translate;
}>();
const children = computed(() =>
  props.children.filter(
    (child) =>
      child.breastfeeding &&
      (!props.childId || String(child.id) === props.childId),
  ),
);
</script>
<template>
  <section v-for="child in children" :key="child.id" class="workspace-panel">
    <h2 class="flex items-center gap-2">
      <ActivityIcon kind="feedings" :size="20" /> {{ t("Last breast") }} ·
      {{ child.name }}
    </h2>
    <template v-if="child.breastfeeding?.feeding_id">
      <p>
        {{
          t(
            child.breastfeeding.side === "left"
              ? "Left breast"
              : child.breastfeeding.side === "right"
                ? "Right breast"
                : "Unknown",
          )
        }}
      </p>
      <a :href="entryPath('feedings', child.breastfeeding.feeding_id)">{{
        localDate(child.breastfeeding.end!, language, timeZone)
      }}</a>
    </template>
    <p v-else class="workspace-muted">{{ t("No breastfeeding recorded") }}</p>
  </section>
</template>
