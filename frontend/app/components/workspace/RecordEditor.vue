<script setup lang="ts">
import DiaperInventory from "./DiaperInventory.vue";
import { computed, ref, watch } from "vue";
import { breastFields } from "../../lib/breastSide";
import { validateNoteUpload } from "../../lib/noteUploads";
import NoteAttachments from "./NoteAttachments.vue";
import AsyncState from "./AsyncState.vue";
import DataForm from "./DataForm.vue";
import ConfirmDialog from "./ConfirmDialog.vue";
import { Button } from "../ui/button";
import { useResource } from "../../composables/useResource";
import { useMutation } from "../../composables/useMutation";
import {
  entryPath,
  fieldDisplay,
  type Entry,
  type Request,
  type Resource,
  type Translate,
  type Values,
} from "../../lib/workspace";
const props = defineProps<{
  kind: string;
  id: string;
  query: URLSearchParams;
  request: Request;
  t: Translate;
  resources: Resource[];
  language: string;
  childId?: string;
}>();
const emit = defineEmits<{ changed: []; childContext: [childId: string] }>();
const editing = ref(props.id === "new" || props.query.get("edit") === "true"),
  deleting = ref(false);
const path = computed(() =>
  props.id === "new"
    ? `workspace/forms/${props.kind}?${props.query}`
    : `workspace/resources/${props.kind}/${props.id}`,
);
const { data, busy, error, reload } = useResource(
  () => path.value,
  () => props.request<Entry>(path.value),
);
const preserveChild = computed(
  () =>
    props.id !== "new" ||
    !!(
      props.query.get("timer_id") &&
      data.value?.fields.find((field) => field.name === "child")?.value
    ),
);
watch(data, (entry) => {
  const child = entry?.fields.find((field) => field.name === "child");
  if (child && preserveChild.value) emit("childContext", String(child.value));
});
const editorFields = computed(
  () =>
    data.value?.fields.filter(
      (field) =>
        props.kind !== "notes" || field.name !== "image" || field.file_url,
    ) ?? [],
);
const recordFields = computed(() => {
  const fields = data.value?.fields ?? [];
  const visible = new Set(
    breastFields(
      fields,
      Object.fromEntries(fields.map((field) => [field.name, field.value])),
    ).map((field) => field.name),
  );
  return fields.filter(
    (field) =>
      visible.has(field.name) && !["password", "hidden"].includes(field.type),
  );
});
const { saving, errors, run } = useMutation(props.t);
const attachmentFiles = ref<File[]>([]);
const removedAttachments = ref<number[]>([]);
function back() {
  location.hash =
    props.kind === "medication"
      ? "#/medication/history"
      : `#/resources/${props.kind}`;
}
function cancel() {
  attachmentFiles.value = [];
  removedAttachments.value = [];
  if (props.query.get("timer_id"))
    location.hash = entryPath("timers", props.query.get("timer_id")!);
  else if (props.kind === "timers" && props.id !== "new")
    location.hash = entryPath("timers", props.id);
  else if (props.id === "new") back();
  else editing.value = false;
}
async function save(values: Values, files: Record<string, File>) {
  const body = new FormData();
  body.append("values", JSON.stringify(values));
  attachmentFiles.value.forEach((file) => body.append("attachments", file));
  removedAttachments.value.forEach((id) =>
    body.append("remove_attachments", String(id)),
  );
  Object.entries(files).forEach(([name, file]) => body.append(name, file));
  if (props.id === "new")
    ["timer_id", "bottle"].forEach((name) => {
      const value = props.query.get(name);
      if (value) body.append(name, value);
    });
  await run(async () => {
    if (props.kind === "notes") validateNoteUpload(body, props.t);
    const saved = await props.request<{ id: number }>(
      `workspace/resources/${props.kind}${props.id === "new" ? "" : "/" + props.id}`,
      body,
    );
    attachmentFiles.value = [];
    removedAttachments.value = [];
    editing.value = false;
    emit("changed");
    if (props.id === "new") location.hash = entryPath(props.kind, saved.id);
    else if (props.kind === "timers")
      location.hash = entryPath("timers", props.id);
    else await reload();
  });
}
async function remove(confirmation: string) {
  await run(
    () =>
      props.request(`workspace/resources/${props.kind}/${props.id}/delete`, {
        confirmation,
      }),
    () => {
      deleting.value = false;
      emit("changed");
      back();
    },
  );
}
async function action(name: string) {
  await run(
    () => props.request(`workspace/${props.kind}/${props.id}/${name}`, {}),
    reload,
  );
}
</script>
<template>
  <DiaperInventory
    :refresh-key="data"
    v-if="
      (kind === 'changes' && childId) || (kind === 'children' && id !== 'new')
    "
    :child-id="kind === 'children' ? id : childId!"
    :request="request"
    :t="t"
    :language="language"
  />
  <AsyncState :busy="busy" :error="error" :t="t" @retry="reload"
    ><section v-if="data" class="workspace-panel editor-panel">
      <div class="workspace-toolbar">
        <h2>{{ data.label }}</h2>
        <Button variant="ghost" @click="back">{{ t("Back") }}</Button>
      </div>
      <DataForm
        v-if="editing && data.can_change"
        :fields="editorFields"
        :child-id="childId"
        :preserve-child="preserveChild"
        :lang="language"
        sticky-actions
        :submit-label="
          kind === 'timers' && id === 'new' ? 'Start Timer' : undefined
        "
        :errors="errors"
        :busy="saving"
        :t="t"
        @submit="save"
        @cancel="cancel"
        ><NoteAttachments
          v-if="kind === 'notes'"
          :attachments="data.attachments ?? []"
          v-model:files="attachmentFiles"
          v-model:removed="removedAttachments"
          editing
          :uploads-enabled="data.uploads_enabled ?? true"
          :disabled="saving"
          :errors="errors.attachments"
          :language="language"
          :t="t"
        />
      </DataForm>
      <template v-else
        ><dl class="record-details">
          <div v-for="field in recordFields" :key="field.name">
            <dt>{{ field.label }}</dt>
            <dd v-if="field.type === 'file'">
              <a
                v-if="field.file_url"
                :href="field.file_url"
                target="_blank"
                rel="noopener"
                >{{ t("View attachment")
                }}<img :src="field.file_url" alt="" class="record-image"
              /></a>
            </dd>
            <dd v-else>
              {{ fieldDisplay(field, field.value, t, language)
              }}<template v-if="field.unit"> {{ field.unit }}</template>
            </dd>
          </div>
        </dl>
        <NoteAttachments
          v-if="kind === 'notes'"
          :attachments="data.attachments ?? []"
          :files="[]"
          :removed="[]"
          :editing="false"
          :uploads-enabled="false"
          :language="language"
          :t="t"
        />
        <p
          v-for="message in errors.__all__"
          :key="message"
          role="alert"
          class="workspace-alert"
        >
          {{ message }}
        </p>
        <div class="workspace-actions">
          <Button v-if="data.can_change" @click="editing = true">{{
            t("Edit")
          }}</Button
          ><Button
            v-if="data.can_delete"
            variant="outline"
            @click="deleting = true"
            >{{ t("Delete") }}</Button
          ><Button
            v-if="kind === 'users' && data.can_change"
            variant="outline"
            :disabled="saving"
            @click="action('unlock')"
            >{{ t("Unlock user") }}</Button
          >
        </div>
      </template>
      <ConfirmDialog
        v-if="deleting"
        :label="data.label"
        :require-name="kind === 'children'"
        :busy="saving"
        :error="(errors.confirmation ?? errors.__all__)?.join(' ')"
        :t="t"
        @confirm="remove"
        @cancel="deleting = false"
      /></section
  ></AsyncState>
</template>
