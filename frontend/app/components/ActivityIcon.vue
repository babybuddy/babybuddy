<script setup lang="ts">
import {
  ShieldCheck,
  Flag,
  Bath,
  ClipboardPlus,
  ListPlus,
  Shapes,
  Footprints,
  Hand,
  Music,
  BookOpen,
  Blocks,
  Drama,
  Trees,
  HeartHandshake,
  Sprout,
  CalendarDays,
  FolderTree,
  Hourglass,
  Activity,
  Milk,
  Moon,
  Pill,
  Timer,
  Droplet,
  Smile,
  Scale,
  Ruler,
  CircleDashed,
  ChartNoAxesColumnIncreasing,
  Thermometer,
  StickyNote,
  Baby,
  Tags,
  Users,
  CircleHelp,
} from "lucide-vue-next";
withDefaults(defineProps<{ kind: string; size?: number }>(), { size: 18 });
const icons = {
  audit: ShieldCheck,
  milestones: Flag,
  baths: Bath,
  incidents: ClipboardPlus,
  "incident-types": ListPlus,
  "custom-activities": Shapes,
  movement: Footprints,
  sensory: Hand,
  music: Music,
  stories: BookOpen,
  building: Blocks,
  imagination: Drama,
  nature: Trees,
  connection: HeartHandshake,
  "development-areas": Sprout,
  countdowns: Hourglass,
  events: CalendarDays,
  treatments: Pill,
  feedings: Milk,
  sleep: Moon,
  medication: Pill,
  timers: Timer,
  pumping: Droplet,
  "tummy-times": Smile,
  weight: Scale,
  height: Ruler,
  "head-circumference": CircleDashed,
  bmi: ChartNoAxesColumnIncreasing,
  temperature: Thermometer,
  notes: StickyNote,
  children: Baby,
  tags: Tags,
  "tag-categories": FolderTree,
  users: Users,
  all: Activity,
};
</script>
<template>
  <svg
    v-if="kind === 'changes'"
    :width="size"
    :height="size"
    :style="{ width: size + 'px', height: size + 'px', flexShrink: 0 }"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.7"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    data-icon="diaper"
  >
    <path d="M3 5h18l-1.5 10a8 8 0 0 1-15 0L3 5Z" />
    <path
      d="M3.5 9h4v3h-3M20.5 9h-4v3h3M5 15c3 0 5 2 5 5M19 15c-3 0-5 2-5 5M8 5v2h8V5"
    />
  </svg>
  <component
    :is="icons[kind as keyof typeof icons] ?? CircleHelp"
    v-else
    :size="size"
    :data-icon="kind in icons ? kind : 'unknown'"
    :style="{ width: size + 'px', height: size + 'px', flexShrink: 0 }"
    aria-hidden="true"
  />
</template>
