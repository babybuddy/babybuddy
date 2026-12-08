<script setup lang="ts">
import DiaperInventory from "./DiaperInventory.vue";
import { computed, ref, watch } from "vue";
import CountdownWorkspace from "./CountdownWorkspace.vue";
import AsyncState from "./AsyncState.vue";
import RecordFacts from "./RecordFacts.vue";
import Pagination from "./Pagination.vue";
import ActivityIcon from "../ActivityIcon.vue";
import { Button } from "../ui/button";
import { useResource } from "../../composables/useResource";
import {
  interpolate,
  entryPath,
  localDate,
  type Request,
  type Resource,
  type ResourceRow,
  type Translate,
} from "../../lib/workspace";
import type { CareRecord } from "../../lib/types";
const props = defineProps<{
  resource?: Resource;
  history?: boolean;
  childId: string;
  canCountdowns?: boolean;
  request: Request;
  t: Translate;
  language: string;
  timeZone: string;
  resources: Resource[];
}>();
const page = ref(1),
  search = ref(""),
  filter = ref("");
const query = computed(() =>
  new URLSearchParams({
    page: String(page.value),
    ...(props.childId ? { child_id: props.childId } : {}),
    search: search.value,
    kind: filter.value,
  }).toString(),
);
const path = computed(() =>
  props.history
    ? "workspace/history"
    : `workspace/resources/${props.resource!.kind}`,
);
const { data, busy, error, reload } = useResource(
  () => path.value + query.value,
  () =>
    props.request<{
      count: number;
      page_size: number;
      rows?: ResourceRow[];
      records?: CareRecord[];
    }>(path.value + "?" + query.value),
);
const rows = computed(
  () =>
    data.value?.rows ??
    data.value?.records?.map((record) => ({
      id: Number(record.id.split(":").pop()),
      kind: record.kind,
      name: record.label,
      at: record.at,
      child: "",
      summary:
        record.notes ||
        record.details
          .map((detail) => `${detail.label}: ${detail.value}`)
          .join(" · "),
      active: false,
      details: record.details,
      duration_seconds: record.duration_seconds,
      tags: record.tags,
      notes: record.notes,
      owner: "",
    })) ??
    [],
);
watch(
  () => [props.childId, props.resource?.kind, search.value, filter.value],
  () => (page.value = 1),
);
</script>
<template>
  <DiaperInventory
    :refresh-key="data"
    v-if="resource?.kind === 'changes' && childId"
    :child-id="childId"
    :request="request"
    :t="t"
    :language="language"
  />
  <CountdownWorkspace
    v-if="history && canCountdowns"
    history
    :child-id="childId"
    :request="request"
    :t="t"
    :language="language"
    :time-zone="timeZone"
  />
  <section class="workspace-panel">
    <div class="workspace-toolbar">
      <label class="grow"
        ><span class="sr-only">{{ t("Search records") }}</span
        ><input
          v-model="search"
          type="search"
          :placeholder="t('Search records')" /></label
      ><select v-if="history" v-model="filter" :aria-label="t('Activity')">
        <option value="">{{ t("All activities") }}</option>
        <option
          v-for="item in resources.filter(
            (item) =>
              ![
                'children',
                'users',
                'tags',
                'tag-categories',
                'timers',
              ].includes(item.kind) && item.can_view,
          )"
          :key="item.kind"
          :value="item.kind"
        >
          {{ item.label }}
        </option></select
      ><Button
        v-if="resource?.can_add"
        as="a"
        :href="
          entryPath(resource.kind, 'new', childId ? 'child_id=' + childId : '')
        "
        >{{ t("New entry") }}</Button
      ><Button
        v-if="resource?.kind === 'feedings' && resource.can_add"
        variant="outline"
        as="a"
        :href="
          entryPath(
            'feedings',
            'new',
            'bottle=true' + (childId ? '&child_id=' + childId : ''),
          )
        "
        >{{ t("Bottle feeding") }}</Button
      >
    </div>
    <AsyncState :busy="busy" :error="error" :t="t" @retry="reload">
      <p v-if="!rows.length" class="workspace-empty">
        {{ t("No records found") }}
      </p>
      <ul v-else class="record-list">
        <li v-for="row in rows" :key="row.kind + ':' + row.id">
          <a :href="entryPath(row.kind, row.id)"
            ><ActivityIcon :kind="row.kind" :size="22" />
            <div class="record-copy">
              <strong>{{ row.name }}</strong>
              <p>
                {{ row.child }}<span v-if="row.child"> · </span
                >{{ localDate(row.at, language, timeZone) }}
              </p>
              <RecordFacts
                :details="row.details ?? []"
                :duration="row.duration_seconds ?? 0"
                :tags="row.tags ?? []"
                :language="language"
                :t="t"
              />
              <p v-if="row.owner">
                {{ interpolate(t("Created by {user}"), { user: row.owner }) }}
              </p>
              <p v-if="row.notes">{{ row.notes }}</p>
              <p v-else-if="!row.details?.length && row.summary !== row.name">
                {{ row.summary }}
              </p>
            </div>
            <span v-if="row.active" class="status-badge">{{
              t("In progress")
            }}</span
            ><span class="sr-only">{{ t("Open record") }}</span
            ><span aria-hidden="true">→</span></a
          >
        </li>
      </ul>
      <Pagination
        v-if="data"
        :page="page"
        :count="data.count"
        :page-size="data.page_size"
        :t="t"
        @change="page = $event"
      />
    </AsyncState>
  </section>
</template>
