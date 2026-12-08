import { onUnmounted, ref, watch } from "vue";
import { ApiError, type Request } from "../lib/workspace";

export interface TimerStatus {
  id: number;
  name: string;
  child: string;
  owner: string;
  start_at: string;
  server_now: string;
  duration_seconds: number;
  active: boolean;
  can_change: boolean;
  can_delete: boolean;
  can_convert: boolean;
}

export function useTimer(id: () => string, request: Request) {
  const data = ref<TimerStatus | null>(null),
    loading = ref(true),
    error = ref(false),
    stopped = ref(false),
    elapsed = ref(0);
  let version = 0,
    anchor = Date.now();
  async function reload() {
    const current = ++version;
    error.value = false;
    try {
      const result = await request<TimerStatus>(
        `workspace/timers/${id()}/status`,
      );
      if (version !== current) return;
      data.value = result;
      elapsed.value = result.duration_seconds;
      anchor = Date.now();
      stopped.value = !result.active;
    } catch (failure) {
      if (version !== current) return;
      if (failure instanceof ApiError && failure.status === 404)
        stopped.value = true;
      else {
        error.value = true;
        if (failure instanceof ApiError && [401, 403].includes(failure.status))
          data.value = null;
      }
    } finally {
      if (version === current) loading.value = false;
    }
  }
  watch(
    id,
    () => {
      data.value = null;
      loading.value = true;
      stopped.value = false;
      elapsed.value = 0;
      void reload();
    },
    { immediate: true },
  );
  const tick = setInterval(() => {
    if (data.value && !stopped.value)
      elapsed.value =
        data.value.duration_seconds +
        Math.max(0, Math.floor((Date.now() - anchor) / 1000));
  }, 1000);
  function resume() {
    if (!document.hidden && !stopped.value) void reload();
  }
  const poll = setInterval(resume, 30000);
  window.addEventListener("focus", resume);
  document.addEventListener("visibilitychange", resume);
  onUnmounted(() => {
    version++;
    clearInterval(tick);
    clearInterval(poll);
    window.removeEventListener("focus", resume);
    document.removeEventListener("visibilitychange", resume);
  });
  return { data, loading, error, stopped, elapsed, reload };
}
