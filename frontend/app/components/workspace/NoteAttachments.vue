<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from "vue";
import { Paperclip, Image as ImageIcon, X } from "lucide-vue-next";
import {
  interpolate,
  type NoteAttachment,
  type Translate,
} from "../../lib/workspace";
const props = defineProps<{
  attachments: NoteAttachment[];
  files: File[];
  removed: number[];
  editing: boolean;
  uploadsEnabled: boolean;
  disabled?: boolean;
  errors?: string[];
  language: string;
  t: Translate;
}>();
const emit = defineEmits<{
  "update:files": [files: File[]];
  "update:removed": [ids: number[]];
}>();
const previews = ref<string[]>([]);
function release() {
  previews.value.forEach((url) => {
    if (url) URL.revokeObjectURL(url);
  });
}
watch(
  () => props.files,
  (files) => {
    release();
    previews.value = files.map((file) =>
      /^image\/(jpeg|png|gif|webp)$/.test(file.type)
        ? URL.createObjectURL(file)
        : "",
    );
  },
  { immediate: true },
);
onBeforeUnmount(release);
function select(event: Event) {
  const input = event.target as HTMLInputElement;
  emit("update:files", [...props.files, ...Array.from(input.files ?? [])]);
  input.value = "";
}
function size(bytes: number) {
  return (
    new Intl.NumberFormat(props.language).format(Math.ceil(bytes / 1024)) +
    " " +
    props.t("KB")
  );
}
</script>
<template>
  <section class="note-attachments" :aria-label="t('Attachments')">
    <h3>{{ t("Attachments") }}</h3>
    <label v-if="editing && uploadsEnabled" class="workspace-field">
      <span>{{ t("Add files or photos") }}</span>
      <input type="file" multiple :disabled="disabled" @change="select" />
      <span class="field-help">{{
        t("Up to 20 files per upload, 10 MB each, 90 MB total.")
      }}</span>
    </label>
    <ul class="attachment-list">
      <li
        v-for="item in attachments.filter((item) => !removed.includes(item.id))"
        :key="item.id"
        class="attachment-item"
      >
        <img
          v-if="item.is_image"
          :src="item.url + '?preview=true'"
          :alt="item.name"
          class="attachment-preview"
          loading="lazy"
        />
        <Paperclip v-else :size="24" aria-hidden="true" />
        <div class="attachment-info">
          <span>{{ item.name }}</span
          ><small>{{ size(item.size) }}</small>
          <a :href="item.url" target="_blank" rel="noopener">{{
            t("Download attachment")
          }}</a>
        </div>
        <button
          v-if="editing"
          type="button"
          :disabled="disabled"
          :aria-label="
            interpolate(t('Remove attachment: {name}'), { name: item.name })
          "
          @click="emit('update:removed', [...removed, item.id])"
        >
          <X :size="20" aria-hidden="true" />
        </button>
      </li>
      <li
        v-for="(file, index) in files"
        :key="'pending-' + index"
        class="attachment-item"
      >
        <img
          v-if="previews[index]"
          :src="previews[index]"
          :alt="file.name"
          class="attachment-preview"
        />
        <ImageIcon
          v-else-if="file.type.startsWith('image/')"
          :size="24"
          aria-hidden="true"
        />
        <Paperclip v-else :size="24" aria-hidden="true" />
        <div class="attachment-info">
          <span>{{ file.name }}</span
          ><small>{{ size(file.size) }} · {{ t("Pending save") }}</small>
        </div>
        <button
          type="button"
          :disabled="disabled"
          :aria-label="
            interpolate(t('Remove attachment: {name}'), { name: file.name })
          "
          @click="
            emit(
              'update:files',
              files.filter((_, i) => i !== index),
            )
          "
        >
          <X :size="20" aria-hidden="true" />
        </button>
      </li>
    </ul>
    <p v-if="removed.length" class="field-help">
      {{ t("Attachments marked for removal will be removed when you save.") }}
      <button
        type="button"
        :disabled="disabled"
        @click="emit('update:removed', [])"
      >
        {{ t("Undo removals") }}
      </button>
    </p>
    <p v-for="error in errors" :key="error" role="alert" class="field-error">
      {{ error }}
    </p>
  </section>
</template>
