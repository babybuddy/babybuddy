<script setup lang="ts">
import { onMounted, ref } from "vue";
import { Button } from "../ui/button";
import type { Request, Translate } from "../../lib/workspace";
interface Release {
  id: number;
  version_name: string;
  version_code: number;
  size: number;
  notes: string;
  status: string;
  certificate_sha256: string;
  sha256: string;
}
const props = defineProps<{ request: Request; t: Translate }>();
const releases = ref<Release[]>([]);
const notes = ref("");
const file = ref<File | null>(null);
const input = ref<HTMLInputElement>();
const busy = ref(false);
const error = ref("");
async function load() {
  busy.value = true;
  error.value = "";
  try {
    releases.value = (
      await props.request<{ releases: Release[] }>("app-releases")
    ).releases;
  } catch {
    error.value = "Unable to load data. Please try again.";
  } finally {
    busy.value = false;
  }
}
function select(event: Event) {
  file.value = (event.target as HTMLInputElement).files?.[0] ?? null;
  error.value = "";
  if (
    file.value &&
    (!file.value.name.toLowerCase().endsWith(".apk") ||
      file.value.size > 200 * 1024 * 1024 ||
      file.value.size === 0)
  ) {
    file.value = null;
    error.value = "Select an APK up to 200 MB.";
  }
}
async function upload() {
  if (!file.value || busy.value) return;
  busy.value = true;
  error.value = "";
  const data = new FormData();
  data.append("apk", file.value);
  data.append("notes", notes.value);
  try {
    await props.request("app-releases", data);
    file.value = null;
    notes.value = "";
    if (input.value) input.value.value = "";
    await load();
  } catch {
    error.value =
      "Unable to upload APK. Check the file, version and signing certificate.";
  } finally {
    busy.value = false;
  }
}
async function change(release: Release, status: string) {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    await props.request(`app-releases/${release.id}/status`, { status });
    await load();
  } catch {
    error.value =
      "Unable to publish or withdraw this version. Check its version and signing certificate.";
  } finally {
    busy.value = false;
  }
}
onMounted(load);
</script>
<template>
  <section class="workspace-panel editor-panel app-updates" :aria-busy="busy">
    <h1>{{ t("App updates") }}</h1>
    <p>
      {{
        t(
          "Upload an APK, review its version and publish it for connected Android devices.",
        )
      }}
    </p>
    <p v-if="error" class="workspace-alert" role="alert">{{ t(error) }}</p>
    <form @submit.prevent="upload">
      <label
        >{{ t("APK file")
        }}<input
          ref="input"
          type="file"
          accept=".apk,application/vnd.android.package-archive"
          :disabled="busy"
          @change="select"
      /></label>
      <p>{{ t("Maximum size: 200 MB. Uploads are saved as drafts.") }}</p>
      <label
        >{{ t("What's new")
        }}<textarea
          v-model="notes"
          maxlength="10000"
          rows="4"
          :disabled="busy"
        />
      </label>
      <div class="workspace-actions">
        <Button type="submit" :disabled="busy || !file">{{
          t("Upload draft")
        }}</Button>
        <Button
          type="button"
          variant="outline"
          :disabled="busy"
          @click="load"
          >{{ t("Refresh") }}</Button
        >
      </div>
    </form>
    <p v-if="busy" role="status">{{ t("Loading…") }}</p>
    <p v-else-if="!releases.length">{{ t("No app releases yet.") }}</p>
    <article
      v-for="release in releases"
      :key="release.id"
      class="workspace-panel"
    >
      <h2>{{ release.version_name }} · {{ release.version_code }}</h2>
      <p>
        {{
          t(
            release.status === "published"
              ? "Published"
              : release.status === "withdrawn"
                ? "Withdrawn"
                : "Draft",
          )
        }}
      </p>
      <p class="release-notes">{{ release.notes }}</p>
      <details>
        <summary>{{ t("File details") }}</summary>
        <dl>
          <dt>{{ t("Size") }}</dt>
          <dd>{{ Math.ceil(release.size / 1024 / 1024) }} MiB</dd>
          <dt>SHA-256</dt>
          <dd>{{ release.sha256 }}</dd>
          <dt>{{ t("Signing certificate") }}</dt>
          <dd>{{ release.certificate_sha256 }}</dd>
        </dl>
      </details>
      <div class="workspace-actions">
        <Button
          v-if="release.status !== 'published'"
          :disabled="busy"
          @click="change(release, 'published')"
          >{{ t("Publish") }}</Button
        >
        <Button
          v-else
          variant="outline"
          :disabled="busy"
          @click="change(release, 'withdrawn')"
          >{{ t("Withdraw") }}</Button
        >
      </div>
    </article>
    <p>
      {{
        t(
          "Withdrawing a release stops new downloads. It does not revert installed apps.",
        )
      }}
    </p>
  </section>
</template>
<style scoped>
.app-updates {
  display: grid;
  gap: 1rem;
}
form,
label {
  display: grid;
  gap: 0.5rem;
}
form {
  gap: 1rem;
}
textarea,
input {
  max-width: 100%;
}
.release-notes {
  white-space: pre-wrap;
}
dd {
  overflow-wrap: anywhere;
  margin: 0 0 0.75rem;
}
article {
  padding: 1rem;
}
</style>
