<script setup lang="ts">
import { computed } from "vue";
import {
  ChartNoAxesCombined,
  ClipboardPlus,
  CalendarDays,
  Activity,
  Baby,
  ClipboardList,
  Heart,
  LayoutDashboard,
  LogOut,
  Pill,
  Ruler,
  Timer,
  Settings,
  Users,
  Download,
} from "lucide-vue-next";
import ActivityIcon from "../ActivityIcon.vue";
import { Button } from "../ui/button";
import type { Workspace, Translate } from "../../lib/workspace";
const props = defineProps<{
  workspace: Workspace;
  active: string;
  username: string;
  sandbox: boolean;
  open: boolean;
  busy: boolean;
  t: Translate;
}>();
defineEmits<{ close: []; signOut: [] }>();
const icons = {
  incidents: ClipboardPlus,
  reports: ChartNoAxesCombined,
  overview: LayoutDashboard,
  calendar: CalendarDays,
  measurements: Ruler,
  activities: Activity,
  timers: Timer,
  medication: Pill,
  history: ClipboardList,
  children: Baby,
};
const groups = computed(() =>
  props.workspace.groups.filter(
    (group) =>
      ["overview", "history"].includes(group.id) ||
      (group.id === "reports" &&
        props.workspace.resources.some(
          (resource) => resource.kind === "children" && resource.can_view,
        )) ||
      (group.id === "calendar" &&
        props.workspace.resources.some(
          (resource) => resource.kind === "treatments" && resource.can_view,
        )) ||
      props.workspace.resources.some((resource) => resource.group === group.id),
  ),
);
const customActivitiesAnchor = computed(
  () =>
    groups.value.find((group) => group.id === "overview")?.id ??
    groups.value[0]?.id,
);
</script>
<template>
  <button
    v-if="open"
    class="menu-backdrop"
    :aria-label="t('Close')"
    @click="$emit('close')"
  />
  <aside class="care-sidebar" :class="{ open }">
    <a class="brand" href="#/overview" @click="$emit('close')"
      ><Heart :size="23" />babybuddy.</a
    >
    <p class="eyebrow">{{ t("Care journal") }}</p>
    <nav :aria-label="t('Menu')">
      <template v-for="group in groups" :key="group.id">
        <a
          :href="'#/' + group.id"
          :data-nav="group.id"
          class="nav-item"
          :class="{ active: active === group.id }"
          :aria-current="active === group.id ? 'page' : undefined"
          @click="$emit('close')"
          ><component
            :is="icons[group.id as keyof typeof icons]"
            :size="19"
          />{{ group.label }}</a
        >
        <a
          v-if="
            group.id === customActivitiesAnchor &&
            workspace.can_custom_activities
          "
          href="#/custom-activities"
          class="nav-item"
          :class="{ active: active === 'custom-activities' }"
          :aria-current="active === 'custom-activities' ? 'page' : undefined"
          @click="$emit('close')"
          ><ActivityIcon kind="custom-activities" :size="19" />{{
            t("Custom activities")
          }}</a
        >
        <a
          v-if="group.id === customActivitiesAnchor && workspace.can_milestones"
          href="#/milestones"
          class="nav-item"
          :class="{ active: active === 'milestones' }"
          :aria-current="active === 'milestones' ? 'page' : undefined"
          @click="$emit('close')"
        >
          <ActivityIcon kind="milestones" :size="19" />{{
            t("Developmental milestones")
          }}
        </a>
      </template>
    </nav>
    <div class="sidebar-footer">
      <nav :aria-label="t('Account and settings')">
        <a
          v-if="workspace.can_administer"
          href="#/app-updates"
          class="nav-item"
          :class="{ active: active === 'app-updates' }"
          :aria-current="active === 'app-updates' ? 'page' : undefined"
          @click="$emit('close')"
          ><Download :size="19" />{{ t("App updates") }}</a
        >
        <a
          v-if="workspace.can_administer"
          href="#/audit"
          class="nav-item"
          :class="{ active: active === 'audit' }"
          :aria-current="active === 'audit' ? 'page' : undefined"
          @click="$emit('close')"
          ><ActivityIcon kind="audit" :size="19" />{{ t("Audit trail") }}</a
        >
        <a
          v-for="item in workspace.resources.filter((item) =>
            ['tags', 'tag-categories'].includes(item.kind),
          )"
          :key="item.kind"
          :href="
            item.can_view
              ? '#/resources/' + item.kind
              : '#/entries/' + item.kind + '/new'
          "
          class="nav-item"
          :class="{ active: active === item.kind }"
          @click="$emit('close')"
          ><ActivityIcon :kind="item.kind" :size="19" />{{ item.label }}</a
        >
        <a
          href="#/account/profile"
          class="nav-item"
          :class="{ active: active === 'account' }"
          @click="$emit('close')"
          ><Settings :size="19" />{{ t("Account and settings") }}</a
        ><a
          v-if="workspace.can_administer"
          href="#/account/site"
          class="nav-item"
          @click="$emit('close')"
          >{{ t("Site settings") }}</a
        ><a
          v-if="workspace.resources.some((item) => item.kind === 'users')"
          href="#/resources/users"
          class="nav-item"
          @click="$emit('close')"
          ><Users :size="19" />{{ t("Users") }}</a
        >
      </nav>
      <p v-if="sandbox" class="sandbox-badge">
        {{ t("Local workspace") }} · {{ t("Independent test data") }}
      </p>
      <div class="user-menu">
        <span>{{ username }}</span
        ><Button
          variant="ghost"
          size="icon"
          :aria-label="t('Sign out')"
          :disabled="busy"
          @click="$emit('signOut')"
          ><LogOut :size="18"
        /></Button>
      </div>
    </div>
  </aside>
</template>
