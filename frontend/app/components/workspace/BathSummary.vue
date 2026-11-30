<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from "vue";
import { useResource } from "../../composables/useResource";
import { localDate, type Request, type Translate } from "../../lib/workspace";
import ActivityIcon from "../ActivityIcon.vue";
import AsyncState from "./AsyncState.vue";
const props = defineProps<{
  request: Request;
  childId: string;
  refreshKey: string;
  language: string;
  timeZone: string;
  t: Translate;
}>();
const { data, busy, error, reload } = useResource(
  () => [props.childId, props.refreshKey].join("|"),
  () =>
    props.request<{ latest_at: string | null; server_now: string }>(
      `baths/summary?child_id=${encodeURIComponent(props.childId)}`,
    ),
);
const tick = ref(0);
let timer: ReturnType<typeof setInterval>;
onMounted(() => {
  timer = setInterval(() => tick.value++, 1000);
});
onUnmounted(() => clearInterval(timer));
// The response timestamp anchors elapsed time; the device clock does not set it.
let previous: unknown;
let firstTick = 0;
const elapsed = computed(() => {
  if (previous !== data.value) {
    previous = data.value;
    firstTick = tick.value;
  }
  if (!data.value?.latest_at) return "";
  const seconds = Math.max(
    0,
    (Date.parse(data.value.server_now) - Date.parse(data.value.latest_at)) /
      1000 +
      tick.value -
      firstTick,
  );
  const unit =
    seconds >= 86400
      ? "day"
      : seconds >= 3600
        ? "hour"
        : seconds >= 60
          ? "minute"
          : "second";
  return new Intl.RelativeTimeFormat(props.language, {
    numeric: "always",
  }).format(
    -Math.floor(
      seconds / { day: 86400, hour: 3600, minute: 60, second: 1 }[unit],
    ),
    unit,
  );
});
</script>
<template>
  <section class="workspace-panel">
    <h2><ActivityIcon kind="baths" /> {{ t("Last bath") }}</h2>
    <AsyncState :busy="busy" :error="error" :t="t" @retry="reload">
      <template v-if="data?.latest_at"
        ><p>{{ elapsed }}</p>
        <time :datetime="data.latest_at">{{
          localDate(data.latest_at, language, timeZone)
        }}</time></template
      >
      <p v-else>{{ t("No baths recorded.") }}</p>
    </AsyncState>
    <p>
      <a href="#/resources/baths">{{ t("Bath history") }}</a>
    </p>
  </section>
</template>
