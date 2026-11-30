<script setup lang="ts">
import { useResource } from "../../composables/useResource";
import type { CareRecord } from "../../lib/types";
import type { Request, Resource, Translate } from "../../lib/workspace";
import { formatDuration } from "../../lib/activityCharts";
import { Button } from "../ui/button";
import ActivityIcon from "../ActivityIcon.vue";
import ActivityRecency from "./ActivityRecency.vue";
import AsyncState from "./AsyncState.vue";
const props = defineProps<{
  resources: Resource[];
  childId: string;
  serverNow: string;
  language: string;
  timeZone: string;
  request: Request;
  t: Translate;
}>();
const { data, busy, error, reload } = useResource(
  () => [props.childId, props.serverNow, props.language].join("|"),
  () =>
    props.childId
      ? props.request<
          (CareRecord & { elapsed_at: string; is_breastfeeding: boolean })[]
        >(
          `overview/latest-activities?child_id=${encodeURIComponent(props.childId)}`,
        )
      : Promise.resolve([]),
);
const record = (kind: string) => data.value?.find((row) => row.kind === kind);
</script>
<template>
  <AsyncState :busy="busy" :error="error" :t="t" @retry="reload">
    <div class="resource-grid">
      <section
        v-for="item in resources.filter(
          (resource) => resource.group === 'activities',
        )"
        :key="item.kind"
        class="workspace-panel"
      >
        <h2><ActivityIcon :kind="item.kind" /> {{ item.label }}</h2>
        <template v-if="item.can_view && childId">
          <ActivityRecency
            :activities="
              (data ?? []).map((row) => ({ ...row, at: row.elapsed_at }))
            "
            :kind="item.kind"
            :child-id="childId"
            :server-now="serverNow"
            :language="language"
            :time-zone="timeZone"
            :t="t"
            time-label="Last recorded activity: %(elapsed)s"
          />
          <template v-if="record(item.kind)">
            <p v-if="record(item.kind)!.duration_seconds">
              {{
                t(
                  record(item.kind)!.is_breastfeeding
                    ? "Breastfeeding duration"
                    : "Duration",
                )
              }}:
              {{
                formatDuration(
                  record(item.kind)!.duration_seconds * 1000,
                  language,
                )
              }}
            </p>
            <p v-for="detail in record(item.kind)!.details" :key="detail.label">
              {{ detail.label }}: {{ detail.value }}
            </p>
            <p v-if="record(item.kind)!.notes" class="activity-preview">
              {{ record(item.kind)!.notes }}
            </p>
          </template>
        </template>
        <div class="workspace-actions">
          <Button
            v-if="item.can_view"
            as="a"
            :href="'#/resources/' + item.kind"
            variant="outline"
            >{{ t("View records") }}</Button
          >
          <Button
            v-if="item.can_add"
            as="a"
            :href="
              '#/entries/' +
              item.kind +
              '/new' +
              (childId ? '?child_id=' + childId : '')
            "
            >{{ t("New entry") }}</Button
          >
        </div>
      </section>
    </div>
  </AsyncState>
</template>
<style scoped>
h2 {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}
.activity-preview {
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
  overflow-wrap: anywhere;
}
</style>
