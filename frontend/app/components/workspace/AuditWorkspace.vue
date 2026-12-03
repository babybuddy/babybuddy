<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button } from "../ui/button";
import AsyncState from "./AsyncState.vue";
import { useResource } from "../../composables/useResource";
import { auditValue, auditSource, type AuditPage } from "../../lib/audit";
import type { Request, Translate } from "../../lib/workspace";

const props = defineProps<{
  request: Request;
  t: Translate;
  language: string;
  timeZone: string;
  childId: string;
  refreshKey: number;
}>();
const actor = ref(""),
  action = ref(""),
  since = ref(""),
  until = ref(""),
  objectId = ref(""),
  resource = ref("");
const page = ref(1),
  filters = ref("");
const selectedChild = ref(false);
watch(
  () => [props.childId, selectedChild.value],
  () => {
    page.value = 1;
  },
);
const invalid = computed(() =>
  Boolean(since.value && until.value && since.value > until.value),
);
const { data, busy, error, reload } = useResource(
  () =>
    [
      filters.value,
      page.value,
      props.childId,
      selectedChild.value,
      props.language,
      props.refreshKey,
    ].join("|"),
  () =>
    props.request<AuditPage>(
      `audit?page=${page.value}&child_id=${selectedChild.value ? encodeURIComponent(props.childId) : ""}&${filters.value}`,
    ),
);
function applyFilters() {
  if (invalid.value) return;
  page.value = 1;
  filters.value = new URLSearchParams({
    actor: actor.value,
    action: action.value,
    since: since.value,
    until: until.value,
    object_id: objectId.value,
    resource: resource.value,
  }).toString();
  // Empty dates must be omitted rather than parsed as invalid dates by the API.
  const query = new URLSearchParams(filters.value);
  for (const [key, value] of [...query.entries()])
    if (!value) query.delete(key);
  filters.value = query.toString();
}
function value(item: unknown, type: string) {
  return auditValue(item, type, props.language, props.timeZone, props.t);
}
</script>
<template>
  <section class="audit-workspace">
    <h1>{{ t("Audit trail") }}</h1>
    <p>
      {{ t("Changes and access events recorded since auditing was enabled.") }}
    </p>
    <form class="workspace-panel audit-filters" @submit.prevent="applyFilters">
      <label
        >{{ t("User") }}<input v-model="actor" name="actor" type="search"
      /></label>
      <label
        >{{ t("Action")
        }}<select v-model="action" name="action">
          <option value="">{{ t("All actions") }}</option>
          <option
            v-for="option in data?.actions ?? []"
            :key="option.value"
            :value="option.value"
          >
            {{ option.label }}
          </option>
        </select></label
      >
      <label
        >{{ t("From date") }}<input v-model="since" name="since" type="date"
      /></label>
      <label
        >{{ t("Until date") }}<input v-model="until" name="until" type="date"
      /></label>
      <label
        >{{ t("Resource")
        }}<select v-model="resource" name="resource">
          <option value="">{{ t("All resources") }}</option>
          <option
            v-for="option in data?.resources ?? []"
            :key="option.value"
            :value="option.value"
          >
            {{ option.label }}
          </option>
        </select></label
      >
      <label
        >{{ t("Record ID") }}<input v-model="objectId" name="object_id"
      /></label>
      <label class="audit-child-filter"
        ><input
          v-model="selectedChild"
          type="checkbox"
          :disabled="!childId"
        />{{ t("Only the selected child") }}</label
      >
      <p v-if="invalid" role="alert">
        {{ t("The end date must be on or after the start date.") }}
      </p>
      <Button type="submit" :disabled="busy || invalid">{{
        t("Apply filters")
      }}</Button>
    </form>
    <AsyncState :busy="busy" :error="error" :t="t" @retry="reload">
      <template v-if="data">
        <p v-if="!data.events.length" class="workspace-empty">
          {{ t("No audit events match these filters.") }}
        </p>
        <ol v-else class="audit-events">
          <li
            v-for="event in data.events"
            :key="event.id"
            class="workspace-panel"
          >
            <div class="audit-heading">
              <strong>{{ event.action_label }}</strong
              ><time :datetime="event.occurred_at">{{
                value(event.occurred_at, "DateTimeField")
              }}</time>
            </div>
            <p>
              {{ event.actor_name || t("System or unauthenticated access") }} ·
              {{ auditSource(event.source, t)
              }}<span v-if="event.app_name"> · {{ event.app_name }}</span>
            </p>
            <p>
              {{ event.resource_label }}
              <span v-if="event.object_id">#{{ event.object_id }}</span
              ><span v-if="event.child_id">
                · {{ t("Child ID") }}: {{ event.child_id }}</span
              >
            </p>
            <details v-if="event.changes.length">
              <summary>{{ t("View changes") }}</summary>
              <dl class="audit-changes">
                <div v-for="change in event.changes" :key="change.field">
                  <dt>{{ change.label }}</dt>
                  <dd>
                    <span>{{ t("Before") }}</span>
                    <pre>{{
                      change.before_label ?? value(change.before, change.type)
                    }}</pre>
                  </dd>
                  <dd>
                    <span>{{ t("After") }}</span>
                    <pre>{{
                      change.after_label ?? value(change.after, change.type)
                    }}</pre>
                  </dd>
                </div>
              </dl>
            </details>
          </li>
        </ol>
        <nav class="workspace-actions" :aria-label="t('Audit pagination')">
          <Button variant="outline" :disabled="page <= 1" @click="page--">{{
            t("Previous")
          }}</Button>
          <span>{{
            t("Page %(page)s of %(pages)s")
              .replace(
                "%(page)s",
                new Intl.NumberFormat(language).format(data.page),
              )
              .replace(
                "%(pages)s",
                new Intl.NumberFormat(language).format(data.pages),
              )
          }}</span>
          <Button
            variant="outline"
            :disabled="page >= data.pages"
            @click="page++"
            >{{ t("Next") }}</Button
          >
        </nav>
      </template>
    </AsyncState>
  </section>
</template>
<style scoped>
.audit-workspace {
  display: grid;
  gap: 1rem;
  min-width: 0;
}
.audit-filters {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 12rem), 1fr));
  gap: 1rem;
  align-items: end;
}
.audit-filters label {
  display: grid;
  gap: 0.4rem;
}
.audit-filters .audit-child-filter {
  display: flex;
  align-items: center;
  align-self: center;
}
.audit-filters input[type="checkbox"] {
  width: 1.1rem;
  height: 1.1rem;
  min-height: 1.1rem;
  flex-shrink: 0;
  padding: 0;
  accent-color: var(--primary);
}
.audit-filters input,
.audit-filters select {
  width: 100%;
  min-width: 0;
  padding: 0.6rem;
  border: 1px solid var(--border);
  border-radius: 0.5rem;
  background: var(--background);
  color: var(--foreground);
}
.audit-events {
  display: grid;
  gap: 1rem;
  padding: 0;
  list-style: none;
}
.audit-heading {
  display: flex;
  justify-content: space-between;
  gap: 0.5rem;
  flex-wrap: wrap;
}
.audit-events p {
  overflow-wrap: anywhere;
}
summary {
  cursor: pointer;
  padding-block: 0.5rem;
}
.audit-changes > div {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.5rem;
  border-top: 1px solid var(--border);
  padding-block: 0.7rem;
}
.audit-changes dt {
  grid-column: 1 / -1;
  font-weight: 600;
}
.audit-changes dd {
  min-width: 0;
  margin: 0;
}
.audit-changes pre {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  font-family: inherit;
}
@media (max-width: 480px) {
  .audit-changes > div {
    grid-template-columns: 1fr;
  }
}
</style>
