<script setup lang="ts">
import { computed } from "vue";
import AsyncState from "./AsyncState.vue";
import DataForm from "./DataForm.vue";
import { Button } from "../ui/button";
import { useResource } from "../../composables/useResource";
import { useMutation } from "../../composables/useMutation";
import type {
  FormField,
  Request,
  Translate,
  Values,
} from "../../lib/workspace";
const props = defineProps<{
  uid?: string;
  token?: string;
  request: Request;
  t: Translate;
}>();
const path = computed(
  () =>
    "workspace/password-reset" +
    (props.uid && props.token
      ? `/${encodeURIComponent(props.uid)}/${encodeURIComponent(props.token)}`
      : ""),
);
const { data, busy, error, reload } = useResource(
  () => path.value,
  () => props.request<{ fields: FormField[] }>(path.value),
);
const { saving, errors, saved, run } = useMutation(props.t);
async function save(values: Values) {
  await run(() =>
    props.request("workspace/password-reset" + (props.uid ? "/confirm" : ""), {
      values,
      ...(props.uid ? { uid: props.uid, token: props.token } : {}),
    }),
  );
}
function back() {
  location.hash = "#/overview";
}
</script>
<template>
  <section class="workspace-panel editor-panel">
    <h1>{{ t("Reset password") }}</h1>
    <AsyncState :busy="busy" :error="error" :t="t" @retry="reload"
      ><p v-if="saved" role="status">
        {{
          t(
            uid
              ? "Your password has been changed."
              : "If an account matches this email, a reset link has been sent.",
          )
        }}
      </p>
      <DataForm
        v-else-if="data"
        :fields="data.fields"
        :errors="errors"
        :busy="saving"
        :t="t"
        @submit="save"
        @cancel="back" /></AsyncState
    ><Button variant="ghost" as="a" href="#/overview">{{
      t("Sign in")
    }}</Button>
  </section>
</template>
