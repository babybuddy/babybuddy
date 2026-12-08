import { ref, watch } from "vue";
import type { Child } from "../lib/types";
export function useSelectedChild(
  children: () => Child[] | undefined,
  username: () => string | null,
) {
  const selected = ref("");
  let owner: string | null | undefined;
  watch(
    [children, username],
    ([items, user]) => {
      if (!items) return;
      let candidate = selected.value;
      if (owner !== user) {
        owner = user;
        try {
          candidate = localStorage.getItem(`babybuddy-child:${user}`) ?? "";
        } catch {
          candidate = "";
        }
      }
      selected.value = items.some((child) => String(child.id) === candidate)
        ? candidate
        : String(items[0]?.id ?? "");
    },
    { immediate: true },
  );
  watch(selected, (value) => {
    const items = children();
    if (items?.length && !items.some((child) => String(child.id) === value)) {
      selected.value = String(items[0]!.id);
      return;
    }
    try {
      localStorage.setItem(`babybuddy-child:${username()}`, value);
    } catch {
      /* Selection still works when storage is unavailable. */
    }
  });
  return selected;
}
