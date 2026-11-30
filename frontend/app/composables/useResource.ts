import { onUnmounted, ref, watch } from "vue";
export function useResource<T>(
  key: () => string,
  load: () => Promise<T>,
  preserveOnReload = false,
) {
  const data = ref<T | null>(null),
    busy = ref(false),
    error = ref(false);
  let version = 0;
  async function fetchResource(reset: boolean) {
    const current = ++version;
    if (reset) data.value = null;
    error.value = false;
    busy.value = true;
    try {
      const value = await load();
      if (current === version) data.value = value;
    } catch {
      if (current === version) error.value = true;
    } finally {
      if (current === version) busy.value = false;
    }
  }
  const reload = () => fetchResource(!preserveOnReload);
  watch(key, () => fetchResource(true), { immediate: true });
  onUnmounted(() => {
    version++;
  });
  return { data, busy, error, reload };
}
