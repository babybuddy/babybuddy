<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Menu, RefreshCw } from "lucide-vue-next";
import { Button } from "../ui/button";
import AsyncState from "./AsyncState.vue";
import WorkspaceSidebar from "./WorkspaceSidebar.vue";
import CareOverview from "./CareOverview.vue";
import RecordList from "./RecordList.vue";
import ChildSelector from "./ChildSelector.vue";
import CalendarWorkspace from "./CalendarWorkspace.vue";
import MedicationWorkspace from "./MedicationWorkspace.vue";
import CountdownWorkspace from "./CountdownWorkspace.vue";
import TimerWorkspace from "./TimerWorkspace.vue";
import TimerDetail from "./TimerDetail.vue";
import RecordEditor from "./RecordEditor.vue";
import AccountPanel from "./AccountPanel.vue";
import CredentialPanel from "./CredentialPanel.vue";
import { useResource } from "../../composables/useResource";
import { useAutoRefresh } from "../../composables/useAutoRefresh";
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
const childId = ref(""),
  menuOpen = ref(false),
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
  { id: "credentials", label: "API and devices" },
];
watch(
  () => props.data?.children,
  (children) => {
    if (children?.length === 1 && !childId.value)
      childId.value = String(children[0]!.id);
    if (
      childId.value &&
      !children?.some((child) => String(child.id) === childId.value)
    )
      childId.value = "";
  },
  { immediate: true },
);
watch(
  () => props.route,
  () => (menuOpen.value = false),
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
          <CareOverview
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
            <CalendarWorkspace
              v-if="section === 'calendar'"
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
