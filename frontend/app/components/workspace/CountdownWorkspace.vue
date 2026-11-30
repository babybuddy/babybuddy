<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from "vue";
import { Button } from "../ui/button";
import ActivityIcon from "../ActivityIcon.vue";
import DateTimeField from "./DateTimeField.vue";
import CountdownCard from "./CountdownCard.vue";
import CountdownPresetEditor from "./CountdownPresetEditor.vue";
import PushPreferences from "./PushPreferences.vue";
import { useMutation } from "../../composables/useMutation";
import { countdownRequestId } from "../../lib/countdowns";
import type {
  CountdownData,
  CountdownPreset,
  CountdownActivity,
} from "../../lib/countdowns";
import type { Request, Translate } from "../../lib/workspace";
const props = defineProps<{
  childId: string;
  request: Request;
  t: Translate;
  language: string;
  timeZone: string;
  compact?: boolean;
  activityId?: string;
  history?: boolean;
}>();
const tab = ref(props.history || props.activityId ? "history" : "running"),
  page = ref(1),
  since = ref(""),
  until = ref(""),
  historyStatus = ref("history");
const data = ref<CountdownData | null>(null),
  loading = ref(false),
  error = ref(false),
  editor = ref<CountdownPreset | null | undefined>(undefined),
  editing = ref(new Set<number>()),
  completed = ref(false);
const { saving, errors, run } = useMutation(props.t);
const pending = new Map<number, string>();
let generation = 0,
  timer: ReturnType<typeof setInterval>;
const query = computed(() =>
  new URLSearchParams({
    status:
      tab.value === "presets"
        ? "running"
        : tab.value === "history"
          ? historyStatus.value
          : tab.value,
    page: String(page.value),
    ...(props.childId ? { child_id: props.childId } : {}),
    ...(since.value ? { since: new Date(since.value).toISOString() } : {}),
    ...(until.value ? { until: new Date(until.value).toISOString() } : {}),
  }).toString(),
);
async function reload(reset = false) {
  const version = ++generation;
  if (reset) data.value = null;
  loading.value = true;
  try {
    const value = await props.request<CountdownData>(
      "countdowns?" + query.value,
    );
    if (props.activityId)
      value.items = [
        await props.request<CountdownActivity>(
          "countdowns/" + props.activityId,
        ),
      ];
    if (version !== generation) return;
    if (
      data.value &&
      tab.value === "running" &&
      data.value.items.some(
        (old) =>
          old.status === "running" &&
          Date.parse(old.due_at) <= Date.parse(value.server_now) &&
          !value.items.some((row) => row.id === old.id),
      )
    )
      completed.value = true;
    data.value = value;
    error.value = false;
  } catch {
    if (version === generation) error.value = true;
  } finally {
    if (version === generation) loading.value = false;
  }
}
function refresh() {
  if (
    !document.hidden &&
    !loading.value &&
    editor.value === undefined &&
    editing.value.size === 0 &&
    !saving.value
  )
    reload();
}
watch(
  () => query.value + (props.activityId ?? ""),
  () => reload(true),
  { immediate: true },
);
watch(
  () => props.childId,
  () => {
    pending.clear();
    page.value = 1;
    editor.value = undefined;
    editing.value.clear();
  },
);
onMounted(() => {
  timer = setInterval(refresh, 5000);
  window.addEventListener("focus", refresh);
  document.addEventListener("visibilitychange", refresh);
});
onUnmounted(() => {
  generation++;
  clearInterval(timer);
  window.removeEventListener("focus", refresh);
  document.removeEventListener("visibilitychange", refresh);
});
function editSession(id: number, active: boolean) {
  if (active) editing.value.add(id);
  else editing.value.delete(id);
}
async function start(preset: CountdownPreset) {
  await run(
    () => {
      if (!pending.has(preset.id)) pending.set(preset.id, countdownRequestId());
      return props.request("countdowns/start", {
        preset_id: preset.id,
        child_id: Number(props.childId),
        request_id: pending.get(preset.id),
      });
    },
    () => {
      pending.delete(preset.id);
      tab.value = "running";
      page.value = 1;
      reload();
    },
  );
}
function saved() {
  editor.value = undefined;
  reload();
}
function chooseTab(value: string) {
  tab.value = value;
  page.value = 1;
  editing.value.clear();
  completed.value = false;
}
</script>
<template>
  <section class="countdown-workspace" :aria-label="t('Countdowns')">
    <div class="workspace-toolbar">
      <h2>
        <ActivityIcon kind="countdowns" :size="24" /> {{ t("Countdowns") }}
      </h2>
      <a v-if="compact" href="#/countdowns">{{ t("View all") }}</a
      ><Button
        v-else-if="data?.can_create_preset && editor === undefined"
        @click="editor = null"
        >{{ t("New countdown preset") }}</Button
      >
    </div>
    <p v-if="completed" role="status" class="workspace-alert">
      {{ t("Countdown finished. The record is available in history.") }}
    </p>
    <p v-if="error" role="alert">
      {{ t("Unable to sync. The countdown continues on the server.") }}
      <Button variant="outline" @click="reload()">{{ t("Refresh") }}</Button>
    </p>
    <p v-if="loading && !data">{{ t("Loading") }}</p>
    <template v-if="data">
      <div
        v-if="!compact && !activityId"
        class="workspace-actions countdown-tabs"
        role="group"
        :aria-label="t('Countdowns')"
      >
        <Button
          v-for="value in ['running', 'presets', 'history']"
          :key="value"
          :variant="tab === value ? 'default' : 'outline'"
          :aria-pressed="tab === value"
          @click="chooseTab(value)"
          >{{
            t(
              value === "running"
                ? "Running"
                : value === "presets"
                  ? "Saved countdowns"
                  : "History",
            )
          }}</Button
        >
      </div>
      <CountdownPresetEditor
        v-if="editor !== undefined"
        :key="editor?.id ?? 'new'"
        :preset="editor ?? undefined"
        :request="request"
        :t="t"
        @saved="saved"
        @cancel="editor = undefined"
      />
      <template v-if="!compact && tab !== 'history'">
        <p v-if="!childId">
          {{ t("Select a child above to start a countdown.") }}
        </p>
        <div class="countdown-grid">
          <article
            v-for="preset in data.presets.filter(
              (p) => tab === 'presets' || p.active,
            )"
            :key="preset.id"
            class="workspace-panel countdown-preset"
          >
            <h3>
              <ActivityIcon kind="countdowns" :size="24" /> {{ preset.reason }}
            </h3>
            <p>
              {{
                new Intl.NumberFormat(language, {
                  style: "unit",
                  unit: "minute",
                  unitDisplay: "long",
                }).format(preset.minutes)
              }}
              <span v-if="!preset.active">· {{ t("Archived") }}</span>
            </p>
            <div class="workspace-actions">
              <Button
                v-if="data.can_start && preset.active"
                :disabled="saving || !childId"
                @click="start(preset)"
                >{{ t("Start") }}</Button
              ><Button
                v-if="data.can_edit_preset"
                variant="outline"
                @click="editor = preset"
                >{{ t("Edit") }}</Button
              >
            </div>
          </article>
        </div>
        <p v-if="!data.presets.length" class="workspace-muted">
          {{ t("Save a countdown once and reuse it whenever you need.") }}
        </p>
      </template>
      <div
        v-if="tab === 'history' && !activityId"
        class="workspace-actions"
        role="group"
        :aria-label="t('Status')"
      >
        <Button
          v-for="state in ['history', 'completed', 'cancelled']"
          :key="state"
          :variant="historyStatus === state ? 'default' : 'outline'"
          @click="
            historyStatus = state;
            page = 1;
          "
          >{{
            t(
              state === "history"
                ? "All"
                : state === "completed"
                  ? "Completed"
                  : "Cancelled",
            )
          }}</Button
        >
      </div>
      <div
        v-if="tab === 'history' && !activityId"
        class="workspace-actions countdown-filters"
      >
        <label
          >{{ t("From")
          }}<DateTimeField
            v-model="since"
            :field="{
              name: 'countdown-from',
              type: 'datetime-local',
              required: false,
              disabled: false,
              step: '1',
            }" /></label
        ><label
          >{{ t("Until")
          }}<DateTimeField
            v-model="until"
            :field="{
              name: 'countdown-until',
              type: 'datetime-local',
              required: false,
              disabled: false,
              step: '1',
            }"
        /></label>
      </div>
      <div class="countdown-grid">
        <CountdownCard
          v-for="item in data.items"
          :key="item.id"
          :item="item"
          :server-now="data.server_now"
          :request="request"
          :t="t"
          :language="language"
          :time-zone="timeZone"
          :can-change="data.can_change"
          @changed="reload()"
          @editing="editSession(item.id, $event)"
        />
      </div>
      <p v-if="!data.items.length" class="workspace-muted">
        {{
          t(
            tab === "history"
              ? "No countdown records yet."
              : "No countdowns running.",
          )
        }}
      </p>
      <div v-if="!activityId && data.total > 20" class="workspace-actions">
        <Button :disabled="page === 1" @click="page--">{{
          t("Previous")
        }}</Button
        ><span>{{ page }}</span
        ><Button :disabled="page * 20 >= data.total" @click="page++">{{
          t("Next")
        }}</Button>
      </div>
      <p
        v-for="message in Object.values(errors).flat()"
        :key="message"
        role="alert"
      >
        {{ message }}
      </p>
      <PushPreferences v-if="!compact" :request="request" :t="t" />
    </template>
  </section>
</template>
