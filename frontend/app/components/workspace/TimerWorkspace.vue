<script setup lang="ts">
import CountdownWorkspace from "./CountdownWorkspace.vue";
import { Button } from "../ui/button";
import RecordList from "./RecordList.vue";
import { useQuickTimer } from "../../composables/useQuickTimer";
import {
  entryPath,
  type Request,
  type Resource,
  type Translate,
} from "../../lib/workspace";
import type { Child } from "../../lib/types";
const props = defineProps<{
  resource: Resource;
  resources: Resource[];
  children: Child[];
  childId: string;
  canCountdowns?: boolean;
  request: Request;
  t: Translate;
  language: string;
  timeZone: string;
}>();
const { saving, errors, start } = useQuickTimer(props.request, props.t);
</script>
<template>
  <div>
    <CountdownWorkspace
      v-if="canCountdowns"
      :child-id="childId"
      :request="request"
      :t="t"
      :language="language"
      :time-zone="timeZone"
    />
    <h2 class="countdown-legacy-heading">{{ t("Stopwatches") }}</h2>
    <section v-if="resource.can_add" class="workspace-panel timer-start">
      <div class="workspace-toolbar">
        <h2>{{ t("Start Timer") }}</h2>
        <Button
          as="a"
          :href="
            entryPath('timers', 'new', childId ? 'child_id=' + childId : '')
          "
          variant="outline"
          >{{ t("Set name and start time") }}</Button
        >
      </div>
      <p>{{ t("Start now and choose the activity when you finish.") }}</p>
      <div class="workspace-actions">
        <Button
          v-if="childId || children.length <= 1"
          :disabled="saving"
          @click="start(childId)"
          >{{ t("Quick Start Timer") }}</Button
        ><template v-else
          ><Button
            v-for="child in children"
            :key="child.id"
            :disabled="saving"
            @click="start(String(child.id))"
            >{{ child.name }}</Button
          ></template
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
    </section>
    <RecordList
      v-if="resource.can_view"
      :resource="{ ...resource, can_add: false }"
      :resources="resources"
      :child-id="childId"
      :request="request"
      :t="t"
      :language="language"
      :time-zone="timeZone"
    />
  </div>
</template>
