<script setup lang="ts">
import { computed, ref } from "vue";
import { Button } from "../ui/button";
import UpcomingCare from "./UpcomingCare.vue";
import RecordList from "./RecordList.vue";
import type { Request, Translate, Resource } from "../../lib/workspace";
const props = defineProps<{
  request: Request;
  t: Translate;
  childId: string;
  language: string;
  timeZone: string;
  resources: Resource[];
  refreshKey: string;
}>();
const tab = ref("upcoming");
const treatment = computed(() =>
  props.resources.find((item) => item.kind === "treatments"),
);
const medication = computed(() =>
  props.resources.find((item) => item.kind === "medication"),
);
</script>
<template>
  <section>
    <div class="workspace-toolbar">
      <div class="workspace-tabs" role="group" :aria-label="t('Medications')">
        <button :aria-pressed="tab === 'upcoming'" @click="tab = 'upcoming'">
          {{ t("Next doses") }}
        </button>
        <button :aria-pressed="tab === 'history'" @click="tab = 'history'">
          {{ t("History") }}
        </button>
      </div>
      <div class="workspace-actions">
        <Button
          v-if="treatment?.can_view"
          as="a"
          variant="outline"
          href="#/resources/treatments"
          >{{ t("Treatments") }}</Button
        >
        <Button
          v-if="treatment?.can_add"
          as="a"
          :href="
            '#/entries/treatments/new' + (childId ? '?child_id=' + childId : '')
          "
          >{{ t("New treatment") }}</Button
        >
      </div>
    </div>
    <UpcomingCare
      v-if="tab === 'upcoming'"
      medication-only
      :request="request"
      :t="t"
      :child-id="childId"
      :language="language"
      :time-zone="timeZone"
      :refresh-key="refreshKey"
    />
    <RecordList
      v-else-if="medication?.can_view"
      :resource="{ ...medication, can_add: false }"
      :resources="resources"
      :request="request"
      :t="t"
      :child-id="childId"
      :language="language"
      :time-zone="timeZone"
    />
    <p v-else>{{ t("Permission denied.") }}</p>
  </section>
</template>
