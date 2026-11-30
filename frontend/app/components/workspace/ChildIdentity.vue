<script setup lang="ts">
import { Baby } from "lucide-vue-next";
import type { Child } from "../../lib/types";
import { localDate, type Translate } from "../../lib/workspace";
defineProps<{
  child?: Child;
  language: string;
  timeZone: string;
  t: Translate;
}>();
</script>
<template>
  <span class="child-identity">
    <img v-if="child?.picture" :src="child.picture" alt="" />
    <span v-else class="child-avatar"><Baby aria-hidden="true" /></span>
    <span class="child-identity-text">
      <strong>{{ child?.name ?? t("No children yet") }}</strong>
      <small v-if="child"
        >{{ t("Born on") }}:
        {{ localDate(child.birth_date, language, timeZone) }}</small
      >
    </span>
  </span>
</template>
