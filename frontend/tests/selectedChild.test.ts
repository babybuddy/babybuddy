import { afterEach, expect, it, vi } from "vitest";
import { effectScope, ref, nextTick } from "vue";
import { useSelectedChild } from "../app/composables/useSelectedChild";
import type { Child } from "../app/lib/types";
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  localStorage.clear();
});
it("selects first, restores account selection, follows removals and rejects empty selection", async () => {
  localStorage.setItem("babybuddy-child:one", "2");
  const items = ref<Child[] | undefined>(undefined),
    user = ref("one");
  const scope = effectScope();
  const selected = scope.run(() =>
    useSelectedChild(
      () => items.value,
      () => user.value,
    ),
  )!;
  items.value = [{ id: 1 }, { id: 2 }] as Child[];
  await nextTick();
  expect(selected.value).toBe("2");
  selected.value = "1";
  await nextTick();
  expect(localStorage.getItem("babybuddy-child:one")).toBe("1");
  selected.value = "";
  await nextTick();
  expect(selected.value).toBe("1");
  user.value = "two";
  await nextTick();
  expect(selected.value).toBe("1");
  items.value = [{ id: 2 }] as Child[];
  await nextTick();
  expect(selected.value).toBe("2");
  items.value = [];
  await nextTick();
  expect(selected.value).toBe("");
  scope.stop();
});
it("works without browser storage", async () => {
  vi.stubGlobal("localStorage", {
    getItem: () => {
      throw Error("blocked");
    },
    setItem: () => {
      throw Error("blocked");
    },
  });
  const items = ref([{ id: 1 }, { id: 2 }] as Child[]);
  const scope = effectScope();
  const selected = scope.run(() =>
    useSelectedChild(
      () => items.value,
      () => null,
    ),
  )!;
  expect(selected.value).toBe("1");
  selected.value = "2";
  await nextTick();
  expect(selected.value).toBe("2");
  scope.stop();
});
