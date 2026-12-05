import { ref, watch, onUnmounted } from "vue";
export function useCountdownClock(serverNow: () => string) {
  const now = ref(Date.parse(serverNow()));
  let anchor = now.value,
    tick = performance.now();
  watch(serverNow, (value) => {
    anchor = Date.parse(value);
    tick = performance.now();
    now.value = anchor;
  });
  const timer = setInterval(() => {
    now.value = anchor + performance.now() - tick;
  }, 250);
  onUnmounted(() => clearInterval(timer));
  return now;
}
