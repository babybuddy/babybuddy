import { onUnmounted, watch } from "vue";

export function useAutoRefresh(seconds: () => number, refresh: () => unknown) {
  let timer: ReturnType<typeof setInterval> | undefined;
  watch(
    seconds,
    (value) => {
      clearInterval(timer);
      if (value > 0)
        timer = setInterval(() => {
          if (!document.hidden && document.hasFocus()) refresh();
        }, value * 1000);
    },
    { immediate: true },
  );
  onUnmounted(() => clearInterval(timer));
}
