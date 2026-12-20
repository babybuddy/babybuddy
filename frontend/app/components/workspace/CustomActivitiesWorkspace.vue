<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from "vue";
import { Button } from "../ui/button";
import WeeklyActivity, {
  type Rule,
} from "../custom-activities/WeeklyActivity.vue";
import ActivityIcon from "../ActivityIcon.vue";
import ActivityCatalogEditor, {
  type ScheduleInput,
} from "../custom-activities/ActivityCatalogEditor.vue";
import ActivityRecordCard from "../custom-activities/ActivityRecordCard.vue";
import { useMutation } from "../../composables/useMutation";
import { countdownRequestId } from "../../lib/countdowns";
import {
  filterDefinitions,
  pendingPayload,
  type Catalog,
  type Definition,
  type Classification,
  type Realizations,
} from "../../lib/customActivities";
import { ApiError, type Request, type Translate } from "../../lib/workspace";
const props = defineProps<{
  request: Request;
  t: Translate;
  childId: string;
  language: string;
  timeZone: string;
  username: string;
  refreshKey?: number;
}>();
const rules = ref<Rule[]>([]);
const catalog = ref<Catalog | null>(null),
  records = ref<Realizations | null>(null),
  tab = ref("catalog"),
  search = ref(""),
  category = ref(""),
  area = ref(""),
  showArchived = ref(false),
  loading = ref(false),
  failed = ref(false),
  page = ref(1);
const editor = ref<{
    kind: "categories" | "areas" | "definitions";
    row?: Classification | Definition;
    confirmed?: { id: number; version: number; payload: string };
  } | null>(null),
  detail = ref<Definition | null>(null);
const { saving, errors, run } = useMutation(props.t);
const storageKey = computed(
  () =>
    `custom-activities:${location.origin}:${props.username}:${props.childId}`,
);
const definitions = computed(() =>
  filterDefinitions(
    catalog.value?.definitions ?? [],
    search.value,
    category.value,
    area.value,
    showArchived.value,
  ),
);
const tabs = {
  catalog: "Activity catalog",
  running: "In progress",
  history: "History",
  categories: "Activity categories",
  areas: "Development areas",
};
let generation = 0,
  offset = 0,
  interval: ReturnType<typeof setInterval>;
async function reload() {
  const current = ++generation;
  loading.value = true;
  try {
    const next = await props.request<Catalog>("custom-activities");
    const schedules =
      props.childId &&
      next.permissions.entries.view &&
      next.permissions.definitions.view
        ? await props.request<Rule[]>(
            "custom-activities/schedules?child_id=" +
              encodeURIComponent(props.childId),
          )
        : [];
    const result = next.permissions.entries.view
      ? await props.request<Realizations>(
          "custom-activities/entries?" +
            new URLSearchParams({
              page: String(page.value),
              status: tab.value === "history" ? "completed" : "running",
              ...(props.childId ? { child_id: props.childId } : {}),
            }),
        )
      : null;
    if (current !== generation) return;
    rules.value = Array.isArray(schedules) ? schedules : [];
    catalog.value = next;
    records.value = result;
    if (result) offset = Date.parse(result.server_now) - Date.now();
    failed.value = false;
  } catch {
    if (current === generation) failed.value = true;
  } finally {
    if (current === generation) loading.value = false;
  }
}
watch(
  () => [
    props.childId,
    props.language,
    props.refreshKey,
    tab.value,
    page.value,
  ],
  () => {
    records.value = null;
    void reload();
  },
  { immediate: true },
);
watch(
  () => props.childId,
  () => {
    editor.value = null;
    detail.value = null;
    rules.value = [];
    page.value = 1;
    errors.value = {};
  },
);
onMounted(() => {
  interval = setInterval(() => {
    if (!document.hidden && !loading.value && !saving.value && !editor.value)
      void reload();
  }, 15000);
});
onUnmounted(() => {
  generation++;
  clearInterval(interval);
});
function choose(value: string) {
  tab.value = value;
  page.value = 1;
  editor.value = null;
  detail.value = null;
  errors.value = {};
}
async function save(value: object, schedule?: ScheduleInput) {
  const target = editor.value!;
  const child = Number(props.childId);
  generation++;
  loading.value = false;
  await run(
    async () => {
      const payload = JSON.stringify(value);
      const prior = target.confirmed;
      const id = prior?.id ?? target.row?.id;
      const path =
        target.kind === "definitions"
          ? "definitions"
          : "catalog/" + target.kind;
      if (!prior || prior.payload !== payload) {
        const result = await props.request<Definition>(
          "custom-activities/" + path + (id ? "/" + id : ""),
          prior ? { ...value, version: prior.version } : value,
        );
        if (schedule)
          target.confirmed = {
            id: result.id,
            version: result.version,
            payload,
          };
      }
      if (schedule)
        await props.request("custom-activities/schedules", {
          child_id: child,
          definition_id: target.confirmed!.id,
          ...schedule,
        });
    },
    () => {
      if (editor.value === target) editor.value = null;
      void reload();
    },
  );
}
async function start(row: Definition) {
  generation++;
  loading.value = false;
  const key = storageKey.value + ":start:" + row.id;
  await run(
    () => {
      const payload = pendingPayload(sessionStorage, key, () => ({
        revision_id: row.revision_id,
        child_id: Number(props.childId),
        request_id: countdownRequestId(),
        started_at: new Date(Date.now() + offset).toISOString(),
      }));
      return props
        .request("custom-activities/start", payload)
        .catch((error) => {
          if (
            error instanceof ApiError &&
            error.status >= 400 &&
            error.status < 500
          )
            sessionStorage.removeItem(key);
          throw error;
        });
    },
    () => {
      try {
        sessionStorage.removeItem(key);
      } catch {
        /* The server already confirmed the start. */
      }
      detail.value = null;
      choose("running");
      void reload();
    },
  );
}
</script>
<template>
  <section class="custom-activities" :aria-label="t('Custom activities')">
    <header class="workspace-toolbar">
      <div>
        <h1>
          <ActivityIcon kind="custom-activities" :size="28" />{{
            t("Custom activities")
          }}
        </h1>
        <p class="workspace-muted">
          {{ t("Discover, repeat and record activities together.") }}
        </p>
      </div>
      <Button variant="outline" :disabled="loading || saving" @click="reload">{{
        t("Refresh")
      }}</Button>
    </header>
    <p v-if="loading && !catalog" role="status">{{ t("Loading") }}</p>
    <p v-if="failed" role="alert" class="workspace-alert">
      {{ t("Unable to load data. Please try again.")
      }}<Button variant="outline" @click="reload">{{ t("Retry") }}</Button>
    </p>
    <p
      v-for="(messages, key) in errors"
      :key="key"
      role="alert"
      class="workspace-alert"
    >
      {{ messages.join(" ") }}
    </p>
    <template v-if="catalog">
      <div
        class="workspace-actions activity-tabs"
        role="group"
        :aria-label="t('Custom activities')"
      >
        <Button
          v-for="(label, key) in tabs"
          :key="key"
          :variant="tab === key ? 'default' : 'outline'"
          :aria-pressed="tab === key"
          :disabled="saving"
          @click="choose(key)"
          >{{ t(label) }}</Button
        >
      </div>
      <ActivityCatalogEditor
        v-if="editor"
        :key="editor.kind + ':' + (editor.row?.id ?? 'new')"
        :kind="editor.kind"
        :schedule="
          editor.kind === 'definitions' &&
          childId &&
          catalog.permissions.entries.view &&
          catalog.permissions.definitions.change
            ? {
                language,
                zone: timeZone,
                rule: rules.find((r) => r.definition_id === editor?.row?.id),
              }
            : undefined
        "
        :row="editor.row"
        :catalog="catalog"
        :t="t"
        :busy="saving"
        @save="save"
        @cancel="editor = null"
      />
      <template v-else-if="tab === 'catalog'">
        <div class="workspace-toolbar">
          <label
            >{{ t("Search activities")
            }}<input v-model="search" type="search" /></label
          ><Button
            v-if="catalog.permissions.definitions.add"
            @click="editor = { kind: 'definitions' }"
            >{{ t("New activity") }}</Button
          >
        </div>
        <div class="activity-columns">
          <label
            >{{ t("Activity category")
            }}<select v-model="category">
              <option value="">{{ t("All") }}</option>
              <option
                v-for="row in catalog.categories"
                :key="row.id"
                :value="String(row.id)"
              >
                {{ row.name }}
              </option>
            </select></label
          ><label
            >{{ t("Development area")
            }}<select v-model="area">
              <option value="">{{ t("All") }}</option>
              <option
                v-for="row in catalog.areas"
                :key="row.id"
                :value="String(row.id)"
              >
                {{ row.name }}
              </option>
            </select></label
          ><label class="activity-check"
            ><input v-model="showArchived" type="checkbox" />{{
              t("Show archived")
            }}</label
          >
        </div>
        <p v-if="!props.childId" class="workspace-muted">
          {{ t("Select a child to start an activity.") }}
        </p>
        <p v-if="!definitions.length" class="workspace-empty">
          {{
            t(
              "No activities found. Create categories, areas and your first activity.",
            )
          }}
        </p>
        <div class="countdown-grid">
          <article
            v-for="row in definitions"
            :key="row.id"
            class="activity-panel"
          >
            <header>
              <ActivityIcon
                :kind="
                  catalog.categories.find((c) => c.id === row.category_id)
                    ?.icon || 'custom-activities'
                "
                :size="28"
              /><span class="workspace-muted">{{ row.category_name }}</span>
            </header>
            <h2>{{ row.name }}</h2>
            <p class="activity-prose">{{ row.guidance.description }}</p>
            <div class="workspace-actions">
              <span v-for="a in row.areas" :key="a.id" class="status-badge">{{
                a.name
              }}</span>
            </div>
            <p v-if="row.archived || row.category_archived">
              {{ t("Archived") }}
            </p>
            <div class="workspace-actions">
              <Button variant="outline" @click="detail = row">{{
                t("View activity")
              }}</Button
              ><Button
                v-if="catalog.permissions.definitions.change"
                variant="outline"
                @click="editor = { kind: 'definitions', row }"
                >{{ t("Edit") }}</Button
              ><Button
                v-if="
                  catalog.permissions.entries.add &&
                  catalog.permissions.entries.view
                "
                :disabled="
                  !childId || saving || row.archived || row.category_archived
                "
                @click="start(row)"
                >{{ t("Start activity") }}</Button
              >
            </div>
            <WeeklyActivity
              v-if="
                childId &&
                catalog.permissions.entries.view &&
                !row.archived &&
                !row.category_archived
              "
              :key="childId + '-' + row.id"
              :rule="rules.find((item) => item.definition_id === row.id)"
              :definition-id="row.id"
              :child-id="childId"
              :language="language"
              :time-zone="timeZone"
              :request="request"
              :t="t"
              :edit="catalog.permissions.definitions.change"
              :record="catalog.permissions.entries.add"
              @refresh="
                (started) => {
                  if (started) choose('running');
                  void reload();
                }
              "
            />
          </article>
        </div>
        <section
          v-if="detail"
          class="activity-panel"
          :aria-label="t('Activity details')"
        >
          <header class="workspace-toolbar">
            <h2>{{ detail.name }}</h2>
            <Button variant="outline" @click="detail = null">{{
              t("Close")
            }}</Button>
          </header>
          <template
            v-for="(label, key) in {
              description: 'Description',
              materials: 'Materials',
              instructions: 'Instructions',
              precautions: 'Precautions',
            }"
            :key="key"
            ><h3>{{ t(label) }}</h3>
            <p class="activity-prose">
              {{ detail.guidance[key] || t("Not specified") }}
            </p></template
          >
          <dl>
            <template
              v-for="(label, key) in {
                minimum_age: 'Minimum age in months',
                maximum_age: 'Maximum age in months',
                suggested_minutes: 'Suggested duration in minutes',
              }"
              :key="key"
              ><dt>{{ t(label) }}</dt>
              <dd>
                {{
                  detail.guidance[key] === null
                    ? t("Not specified")
                    : new Intl.NumberFormat(language).format(
                        detail.guidance[key]!,
                      )
                }}
              </dd></template
            >
          </dl>
        </section>
      </template>
      <template v-else-if="tab === 'categories' || tab === 'areas'">
        <header class="workspace-toolbar">
          <h2>
            {{
              t(
                tab === "categories"
                  ? "Activity categories"
                  : "Development areas",
              )
            }}
          </h2>
          <Button
            v-if="catalog.permissions[tab].add"
            @click="editor = { kind: tab }"
            >{{ t("Create") }}</Button
          >
        </header>
        <p v-if="!catalog[tab].length" class="workspace-empty">
          {{ t("No records yet.") }}
        </p>
        <div class="countdown-grid">
          <article
            v-for="row in catalog[tab]"
            :key="row.id"
            class="activity-panel"
          >
            <h3>
              <ActivityIcon
                :kind="
                  row.icon ||
                  (tab === 'areas' ? 'development-areas' : 'custom-activities')
                "
                :size="24"
              />{{ row.name }}
            </h3>
            <p class="activity-prose">{{ row.description }}</p>
            <p v-if="row.archived">{{ t("Archived") }}</p>
            <Button
              v-if="catalog.permissions[tab].change"
              variant="outline"
              @click="editor = { kind: tab, row }"
              >{{ t("Edit") }}</Button
            >
          </article>
        </div>
      </template>
      <template v-else>
        <p v-if="!catalog.permissions.entries.view" role="status">
          {{ t("Permission denied.") }}
        </p>
        <p
          v-else-if="!records?.items.length && !loading"
          class="workspace-empty"
        >
          {{ t("No records yet.") }}
        </p>
        <div class="countdown-grid">
          <ActivityRecordCard
            v-for="row in records?.items ?? []"
            :key="row.id"
            :item="row"
            :server-now="records!.server_now"
            :request="request"
            :t="t"
            :language="language"
            :time-zone="timeZone"
            :can-change="catalog.permissions.entries.change"
            :storage-key="storageKey"
            @changed="reload"
          />
        </div>
        <div v-if="records" class="workspace-actions">
          <Button
            variant="outline"
            :disabled="page === 1 || loading"
            @click="page--"
            >{{ t("Previous") }}</Button
          ><span>{{ new Intl.NumberFormat(language).format(page) }}</span
          ><Button
            variant="outline"
            :disabled="page * records.page_size >= records.total || loading"
            @click="page++"
            >{{ t("Next") }}</Button
          >
        </div>
      </template>
    </template>
  </section>
</template>
<style>
body:has(.custom-activities .activity-editor) .theme-toggle {
  position: static;
  width: fit-content;
  margin: 12px 18px 12px auto;
}
.custom-activities .activity-tabs {
  margin: 20px 0;
  flex-wrap: wrap;
}
.custom-activities {
  min-width: 0;
}
.custom-activities h1,
.custom-activities h3,
.custom-activities article > header {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.custom-activities .activity-panel {
  border: 1px solid var(--border);
  background: var(--card);
  color: var(--foreground);
  border-radius: 16px;
  padding: 20px;
  display: grid;
  gap: 16px;
  min-width: 0;
  overflow-wrap: anywhere;
}
.custom-activities label:not(.choice-option),
.custom-activities .activity-answer {
  display: grid;
  gap: 8px;
  min-width: 0;
}
.custom-activities input:not([type="radio"]):not([type="checkbox"]),
.custom-activities textarea,
.custom-activities select {
  width: 100%;
  min-width: 0;
  background: var(--background);
  color: var(--foreground);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 10px;
}
.custom-activities textarea {
  min-height: 90px;
  resize: vertical;
}
.custom-activities .activity-check {
  display: flex !important;
  gap: 10px;
  align-items: center;
}
.custom-activities .activity-columns {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 200px), 1fr));
  gap: 16px;
  margin: 16px 0;
}
.custom-activities .activity-prose {
  white-space: pre-wrap;
}
.custom-activities .activity-clock {
  font-size: 28px;
  font-variant-numeric: tabular-nums;
}
.custom-activities svg {
  flex-shrink: 0;
}
.custom-activities input:focus-visible,
.custom-activities textarea:focus-visible,
.custom-activities select:focus-visible {
  outline: 2px solid var(--ring);
  outline-offset: 2px;
}
.custom-activities .activity-fields-editor {
  display: grid;
  gap: 16px;
}
@media (max-width: 600px) {
  .custom-activities .form-actions {
    position: sticky;
    bottom: 0;
    background: var(--card);
    padding: 12px 0;
    z-index: 1;
  }
}
</style>
