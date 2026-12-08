import { onUnmounted, ref, watch } from "vue";
import { useAutoRefresh } from "./useAutoRefresh";
import { shiftDay, weekStart, type ChartResponse } from "../lib/activityCharts";

export function useActivityCharts(
  child: () => string,
  day: () => string,
  fetcher: typeof fetch = fetch,
  language: () => string = () => navigator.language,
  refreshSeconds: () => number = () => 60,
) {
  const data = ref<ChartResponse | null>(null);
  const busy = ref(false);
  const error = ref(false);
  const now = ref(0);
  let version = 0;
  async function reload() {
    const request = ++version;
    data.value = null;
    error.value = false;
    busy.value = false;
    if (!child() || !day()) return;
    busy.value = true;
    const start = weekStart(day());
    try {
      const query = new URLSearchParams({
        child_id: child(),
        start_date: start,
        end_date: shiftDay(start, 6),
      });
      const response = await fetcher(`/api/v2/activity-charts/?${query}`, {
        credentials: "same-origin",
        headers: { "Accept-Language": language() },
      });
      if (!response.ok) throw new Error(String(response.status));
      const result: ChartResponse = await response.json();
      if (request !== version) return;
      data.value = result;
      now.value = Date.parse(result.server_now);
    } catch {
      if (request === version) error.value = true;
    } finally {
      if (request === version) busy.value = false;
    }
  }
  watch([child, () => (day() ? weekStart(day()) : ""), language], reload, {
    immediate: true,
  });
  useAutoRefresh(refreshSeconds, reload);
  onUnmounted(() => {
    version++;
  });
  return { data, busy, error, now, reload };
}
