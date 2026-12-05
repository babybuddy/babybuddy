<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Menu, RefreshCw } from "lucide-vue-next";
import { Button } from "../ui/button";
import AsyncState from "./AsyncState.vue";
import WorkspaceSidebar from "./WorkspaceSidebar.vue";
import CareOverview from "./CareOverview.vue";
import RecordList from "./RecordList.vue";
import ChildSelector from "./ChildSelector.vue";
import EstimatedBmi from "./EstimatedBmi.vue";
import ReportsWorkspace from "./ReportsWorkspace.vue";
import CalendarWorkspace from "./CalendarWorkspace.vue";
import MedicationWorkspace from "./MedicationWorkspace.vue";
import CountdownWorkspace from "./CountdownWorkspace.vue";
import MilestoneEditor from "./MilestoneEditor.vue";
import MilestoneWorkspace from "./MilestoneWorkspace.vue";
import CustomActivitiesWorkspace from "./CustomActivitiesWorkspace.vue";
import TimerWorkspace from "./TimerWorkspace.vue";
import TimerDetail from "./TimerDetail.vue";
import RecordEditor from "./RecordEditor.vue";
import AccountPanel from "./AccountPanel.vue";
import CredentialPanel from "./CredentialPanel.vue";
import AuditWorkspace from "./AuditWorkspace.vue";
import AppUpdates from "./AppUpdates.vue";
import { useResource } from "../../composables/useResource";
import { useAutoRefresh } from "../../composables/useAutoRefresh";
import ActivityResourceCards from "./ActivityResourceCards.vue";
import { useSelectedChild } from "../../composables/useSelectedChild";
import type { Dashboard, Session } from "../../lib/types";
import type { Workspace, Request, Translate } from "../../lib/workspace";
const props = defineProps<{
  session: Session;
  data: Dashboard | null;
  request: Request;
  t: Translate;
  busy: boolean;
  route: { parts: string[]; query: URLSearchParams };
}>();
const emit = defineEmits<{ refresh: []; signOut: [] }>();
const childId = useSelectedChild(
  () => props.data?.children,
  () => props.session.username,
);
const menuOpen = ref(false),
  refreshKey = ref(0);
const {
  data: workspace,
  busy: loading,
  error,
  reload,
} = useResource(
  () => props.session.language,
  () => props.request<Workspace>("workspace"),
  true,
);
const section = computed(() => props.route.parts[0] ?? "overview");
useAutoRefresh(
  () =>
    section.value === "overview"
      ? (workspace.value?.preferences?.refresh_seconds ?? 0)
      : 0,
  () => emit("refresh"),
);
const resource = computed(() =>
  workspace.value?.resources.find((item) => item.kind === props.route.parts[1]),
);
const group = computed(() =>
  section.value === "resources" || section.value === "entries"
    ? (resource.value?.group ?? "")
    : section.value === "countdowns"
      ? "timers"
      : section.value,
);
const title = computed(
  () =>
    (section.value === "app-updates" ? props.t("App updates") : undefined) ??
    (section.value === "audit" ? props.t("Audit trail") : undefined) ??
    (section.value === "milestones"
      ? props.t("Developmental milestones")
      : undefined) ??
    (section.value === "custom-activities"
      ? props.t("Custom activities")
      : undefined) ??
    resource.value?.label ??
    workspace.value?.groups.find((item) => item.id === group.value)?.label ??
    props.t("Account and settings"),
);
const direct = computed(() =>
  workspace.value?.resources.find(
    (item) =>
      item.group === section.value &&
      ["timers", "children"].includes(section.value),
  ),
);
const accountSection = computed(() => props.route.parts[1] ?? "profile");
const tabs = [
  { id: "profile", label: "Profile" },
  { id: "password", label: "Password" },
  { id: "credentials", label: "Connected apps" },
];

watch(
  () => props.route,
  (route) => {
    menuOpen.value = false;
    const requested = route.query.get("child_id");
    if (
      route.parts[0] === "entries" &&
      requested &&
      props.data?.children.some((child) => String(child.id) === requested)
    )
      childId.value = requested;
  },
  { immediate: true },
);
function refresh() {
  refreshKey.value++;
  void reload();
  emit("refresh");
}
</script>
<template>
  <AsyncState
    :busy="loading && !workspace"
    :error="error && !workspace"
    :t="t"
    @retry="reload"
    ><div v-if="workspace" class="care-layout">
      <WorkspaceSidebar
        :workspace="workspace"
        :active="group"
        :username="session.username!"
        :sandbox="session.sandbox"
        :open="menuOpen"
        :busy="busy"
        :t="t"
        @close="menuOpen = false"
        @sign-out="$emit('signOut')"
      />
      <div class="care-main">
        <header class="care-header">
          <div class="workspace-actions">
            <Button
              class="mobile-menu"
              variant="ghost"
              size="icon"
              :aria-label="t('Menu')"
              @click="menuOpen = true"
              ><Menu :size="22" /></Button
            ><span>{{ title }}</span>
          </div>
          <div class="workspace-actions">
            <ChildSelector
              v-model="childId"
              :children="data?.children ?? []"
              :language="session.language"
              :time-zone="session.time_zone"
              :t="t"
            />
            <Button
              variant="ghost"
              size="icon"
              :aria-label="t('Refresh')"
              :disabled="busy"
              @click="refresh"
              ><RefreshCw :size="18"
            /></Button>
          </div>
        </header>
        <main class="care-content">
          <p v-if="error" role="alert" class="workspace-alert">
            {{ t("Unable to load data. Please try again.") }}
            <Button @click="reload">{{ t("Retry") }}</Button>
          </p>

          <CountdownWorkspace
            v-if="section === 'countdowns'"
            :child-id="childId"
            :activity-id="route.query.get('activity') ?? undefined"
            :request="request"
            :t="t"
            :language="session.language"
            :time-zone="session.time_zone"
          />
          <AppUpdates
            v-else-if="section === 'app-updates' && workspace.can_administer"
            :request="request"
            :t="t"
          />
          <AuditWorkspace
            v-else-if="section === 'audit' && workspace.can_administer"
            :request="request"
            :t="t"
            :language="session.language"
            :time-zone="session.time_zone"
            :child-id="childId"
            :refresh-key="refreshKey"
          />
          <CustomActivitiesWorkspace
            v-else-if="section === 'custom-activities'"
            :request="request"
            :t="t"
            :child-id="childId"
            :language="session.language"
            :time-zone="session.time_zone"
            :username="session.username!"
            :refresh-key="refreshKey"
          />
          <MilestoneEditor
            v-else-if="section === 'milestones' && route.parts[1] === 'new'"
            :request="request"
            :t="t"
            :language="session.language"
            :child-id="childId"
            :time-zone="session.time_zone"
            :server-now="data?.server_now ?? new Date().toISOString()"
          />
          <MilestoneWorkspace
            v-else-if="section === 'milestones'"
            :child-id="childId"
            :request="request"
            :t="t"
            :can-create="workspace.can_create_milestones ?? false"
            :language="session.language"
            :time-zone="session.time_zone"
            :server-now="data?.server_now ?? new Date().toISOString()"
            :refresh-key="refreshKey"
          />
          <CareOverview
            :can-milestones="workspace.can_milestones"
            :can-countdowns="workspace.can_countdowns"
            v-else-if="section === 'overview' && data"
            :data="data"
            :child-id="childId"
            :language="session.language"
            :time-zone="session.time_zone"
            :t="t"
            :preferences="workspace.preferences"
            :resources="workspace.resources"
            :request="request"
            :can-add-child="
              workspace.resources.some(
                (item) => item.kind === 'children' && item.can_add,
              )
            "
          />
          <template v-else
            ><h1>{{ title }}</h1>
            <EstimatedBmi
              v-if="
                section === 'measurements' ||
                (section === 'resources' &&
                  ['bmi', 'weight', 'height', 'head-circumference'].includes(
                    resource?.kind ?? '',
                  ))
              "
              :kinds="
                section === 'measurements'
                  ? ['bmi', 'weight', 'height', 'head-circumference'].filter(
                      (kind) =>
                        kind === 'bmi'
                          ? ['weight', 'height'].every((measure) =>
                              workspace?.resources.some(
                                (item) =>
                                  item.kind === measure && item.can_view,
                              ),
                            )
                          : workspace?.resources.some(
                              (item) => item.kind === kind && item.can_view,
                            ),
                    )
                  : [resource!.kind]
              "
              :request="request"
              :t="t"
              :child-id="childId"
              :language="session.language"
              :refresh-key="refreshKey"
            />
            <ReportsWorkspace
              v-if="section === 'reports'"
              :child-id="childId"
              :report-id="route.parts[1]"
              :request="request"
              :t="t"
              :language="session.language"
              :refresh-key="refreshKey"
            />
            <CalendarWorkspace
              v-else-if="section === 'calendar'"
              :key="route.query.get('date') ?? ''"
              :initial-day="route.query.get('date') ?? undefined"
              :server-now="data?.server_now ?? new Date().toISOString()"
              :request="request"
              :t="t"
              :child-id="childId"
              :resources="workspace.resources"
              :language="session.language"
              :time-zone="session.time_zone"
              :refresh-key="refreshKey"
            />
            <MedicationWorkspace
              v-else-if="section === 'medication'"
              :request="request"
              :t="t"
              :child-id="childId"
              :resources="workspace.resources"
              :language="session.language"
              :time-zone="session.time_zone"
              :refresh-key="String(refreshKey)"
            />
            <TimerDetail
              v-else-if="
                section === 'entries' &&
                resource?.kind === 'timers' &&
                route.parts[2] !== 'new' &&
                route.query.get('edit') !== 'true'
              "
              :id="route.parts[2]!"
              :request="request"
              :resources="workspace.resources"
              :t="t"
              :language="session.language"
              :time-zone="session.time_zone"
              @changed="$emit('refresh')"
            />
            <RecordEditor
              v-else-if="section === 'entries'"
              :key="route.parts.join('/') + route.query.toString()"
              :kind="route.parts[1]!"
              :child-id="childId"
              @child-context="childId = $event"
              :id="route.parts[2]!"
              :query="route.query"
              :resources="workspace.resources"
              :request="request"
              :t="t"
              :language="session.language"
              @changed="$emit('refresh')"
            />
            <template v-else-if="section === 'account'"
              ><nav
                v-if="accountSection !== 'site'"
                class="workspace-tabs"
                :aria-label="t('Account and settings')"
              >
                <a
                  v-for="tab in tabs"
                  :key="tab.id"
                  :href="'#/account/' + tab.id"
                  :aria-current="accountSection === tab.id ? 'page' : undefined"
                  >{{ t(tab.label) }}</a
                >
              </nav>
              <CredentialPanel
                v-if="accountSection === 'credentials'"
                :request="request"
                :language="session.language"
                :time-zone="session.time_zone"
                :t="t" /><AccountPanel
                v-else
                :key="accountSection"
                :section="accountSection"
                :request="request"
                :t="t"
                @changed="$emit('refresh')"
            /></template>
            <TimerWorkspace
              :can-countdowns="workspace.can_countdowns"
              v-else-if="(direct ?? resource)?.kind === 'timers'"
              :resource="(direct ?? resource)!"
              :resources="workspace.resources"
              :children="data?.children ?? []"
              :child-id="childId"
              :request="request"
              :t="t"
              :language="session.language"
              :time-zone="session.time_zone"
            />
            <RecordList
              :can-countdowns="workspace.can_countdowns"
              v-else-if="
                section === 'history' ||
                (section === 'resources' && resource?.can_view) ||
                direct?.can_view
              "
              :key="section + (resource?.kind ?? '') + refreshKey"
              :history="section === 'history'"
              :resource="direct ?? resource"
              :child-id="childId"
              :request="request"
              :t="t"
              :language="session.language"
              :time-zone="session.time_zone"
              :resources="workspace.resources"
            />
            <ActivityResourceCards
              v-else-if="section === 'activities' && data"
              :resources="workspace.resources"
              :child-id="childId"
              :server-now="data.server_now"
              :language="session.language"
              :time-zone="session.time_zone"
              :request="request"
              :t="t"
            />
            <div v-else class="resource-grid">
              <section
                v-for="item in workspace.resources.filter(
                  (item) => item.group === section,
                )"
                :key="item.kind"
                class="workspace-panel"
              >
                <h2>{{ item.label }}</h2>
                <div class="workspace-actions">
                  <Button
                    v-if="item.can_view"
                    as="a"
                    :href="'#/resources/' + item.kind"
                    variant="outline"
                    >{{ t("View records") }}</Button
                  ><Button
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
              <p
                v-if="
                  !workspace.groups.some((item) => item.id === section) &&
                  section !== 'resources'
                "
                class="workspace-empty"
              >
                {{ t("Page not found.") }}
              </p>
            </div></template
          >
        </main>
      </div>
    </div></AsyncState
  >
</template>
