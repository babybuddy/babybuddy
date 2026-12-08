<script setup lang="ts">
import { ref } from "vue";
import { Button } from "../ui/button";
import AsyncState from "./AsyncState.vue";
import DoseConfirmation from "./DoseConfirmation.vue";
import { useResource } from "../../composables/useResource";
import { localDate, type Request, type Translate } from "../../lib/workspace";
interface Treatment {
  id: number;
  name: string;
  detail: string;
  mode: string;
  active: boolean;
  end: string | null;
  signature: string;
  can_change: boolean;
  can_record: boolean;
}
const props = defineProps<{
  request: Request;
  t: Translate;
  childId: string;
  language: string;
  timeZone: string;
}>();
const emit = defineEmits<{ changed: [] }>();
const sending = ref<number | null>(null),
  failed = ref(false);
const { data, busy, error, reload } = useResource(
  () => props.childId,
  () =>
    props.request<{ items: Treatment[] }>(
      "treatments" +
        (props.childId ? "?child_id=" + encodeURIComponent(props.childId) : ""),
    ),
);
async function changed() {
  await reload();
  emit("changed");
}
async function toggle(item: Treatment) {
  sending.value = item.id;
  failed.value = false;
  try {
    await props.request(`treatments/${item.id}/activation`, {
      active: !item.active,
      expected_signature: item.signature,
    });
    await changed();
  } catch {
    failed.value = true;
  } finally {
    sending.value = null;
  }
}
</script>
<template>
  <AsyncState :busy="busy" :error="error" :t="t" @retry="reload">
    <p v-if="failed" role="alert">
      {{ t("Could not save. Refresh and try again.") }}
    </p>
    <p v-if="data && !data.items.length">{{ t("No treatments.") }}</p>
    <div v-if="data" class="resource-grid">
      <article v-for="item in data.items" :key="item.id" class="agenda-entry">
        <h3>{{ item.name }}</h3>
        <p>{{ item.detail }}</p>
        <p>
          {{ t(item.active ? "Active" : "Inactive") }} ·
          {{
            t(
              item.mode === "manual"
                ? "Record only, without reminders"
                : item.mode === "when_needed"
                  ? "As needed with reminders"
                  : "Scheduled",
            )
          }}
        </p>
        <p>
          {{
            item.end
              ? localDate(item.end, language, timeZone)
              : t("No end date")
          }}
        </p>
        <div class="workspace-actions">
          <Button
            v-if="item.can_change"
            variant="outline"
            :disabled="sending !== null"
            @click="toggle(item)"
            >{{ t(item.active ? "Deactivate" : "Activate") }}</Button
          >
          <Button
            v-if="item.can_change"
            as="a"
            variant="outline"
            :href="'#/entries/treatments/' + item.id"
            >{{ t("Edit") }}</Button
          >
        </div>
        <DoseConfirmation
          v-if="item.can_record"
          :item="{
            id: String(item.id),
            title: item.name,
            child: '',
            at: '',
            detail: item.detail,
            href: '',
            treatment_id: item.id,
            signature: item.signature,
            can_confirm: true,
            unscheduled: true,
          }"
          :request="request"
          :t="t"
          :language="language"
          :time-zone="timeZone"
          @changed="changed"
        />
      </article>
    </div>
  </AsyncState>
</template>
