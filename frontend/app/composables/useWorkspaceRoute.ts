import { onUnmounted, ref } from "vue";
export function useWorkspaceRoute() {
  const route = ref(read());
  function read() {
    const url = new URL(
      window.location.hash.slice(1) || "/overview",
      window.location.origin,
    );
    return {
      parts: url.pathname.split("/").filter(Boolean),
      query: url.searchParams,
    };
  }
  function update() {
    route.value = read();
  }
  window.addEventListener("hashchange", update);
  onUnmounted(() => window.removeEventListener("hashchange", update));
  return route;
}
