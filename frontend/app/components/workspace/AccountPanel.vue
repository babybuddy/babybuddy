<script setup lang="ts">
import AsyncState from "./AsyncState.vue";
import DataForm from "./DataForm.vue";
import { useResource } from "../../composables/useResource";
import { useMutation } from "../../composables/useMutation";
import type {
  FormField,
  Request,
  Translate,
  Values,
} from "../../lib/workspace";
const props = defineProps<{
  section: string;
  request: Request;
  t: Translate;
}>();
const emit = defineEmits<{ changed: [] }>();
const { data, busy, error, reload } = useResource(
  () => props.section,
  () =>
    props.request<{ fields: FormField[] }>(
      `workspace/account/${props.section}`,
    ),
);
const { saving, errors, saved, run } = useMutation(props.t);
async function save(values: Values) {
  await run(
    () => props.request(`workspace/account/${props.section}`, { values }),
    async () => {
      emit("changed");
      await reload();
    },
  );
}
function back() {
  location.hash = "#/overview";
}
</script>
<template>
  <section class="workspace-panel editor-panel">
    <AsyncState :busy="busy" :error="error" :t="t" @retry="reload"
      ><p v-if="saved" role="status" class="workspace-success">
        {{ t("Changes saved.") }}
      </p>
      <DataForm
        v-if="data"
        :fields="data.fields"
        :errors="errors"
        :busy="saving"
        :t="t"
        @submit="save"
        @cancel="back"
    /></AsyncState>
  </section>
</template>
