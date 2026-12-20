import { beforeEach, afterEach, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { ref } from "vue";
import App from "../app/app.vue";
import CareDashboard from "../app/components/CareDashboard.vue";
import { Button } from "../app/components/ui/button";
import { Badge } from "../app/components/ui/badge";
import * as cards from "../app/components/ui/card";
const state = vi.hoisted(() => ({ care: null as any }));
vi.mock("../app/composables/useCare", () => ({ useCare: () => state.care }));
vi.mock("../app/components/workspace/WorkspaceShell.vue", () => ({
  default: {
    emits: ["refresh", "signOut"],
    template:
      "<section data-shell><button @click=\"$emit('refresh')\">Refresh</button><button @click=\"$emit('signOut')\">Sign out</button></section>",
  },
}));
vi.mock("../app/components/workspace/PasswordReset.vue", () => ({
  default: { template: "<section data-reset>Reset</section>" },
}));
beforeEach(() => {
  location.hash = "";
  state.care = {
    session: ref(null),
    data: ref(null),
    busy: ref(false),
    error: ref(""),
    t: (key: string) => key,
    load: vi.fn(),
    signIn: vi.fn(),
    signOut: vi.fn(),
    request: vi.fn(),
  };
});
afterEach(() => vi.restoreAllMocks());
it("connects authenticated, anonymous and password-reset routes with session actions", async () => {
  const wrapper = mount(App);
  await flushPromises();
  expect(state.care.load).toHaveBeenCalled();
  state.care.session.value = {
    username: null,
    android_version: "3.7.13",
    language: "en",
    languages: [],
  };
  await flushPromises();
  expect(wrapper.get("a[download]").text()).toContain("3.7.13");
  state.care.session.value = null;
  await flushPromises();
  state.care.error.value = "Network";
  await flushPromises();
  await wrapper.get('button[type="button"]').trigger("click");
  state.care.session.value = {
    username: "local",
    language: "en",
    time_zone: "UTC",
    sandbox: true,
  };
  await flushPromises();
  expect(wrapper.find("[data-shell]").exists()).toBe(true);
  await wrapper.get("[data-shell] button").trigger("click");
  await wrapper.get("[data-shell] button:last-child").trigger("click");
  expect(state.care.signOut).toHaveBeenCalled();
  location.hash = "#/reset/MQ/token";
  window.dispatchEvent(new Event("hashchange"));
  await flushPromises();
  expect(wrapper.find("[data-reset]").exists()).toBe(true);
  wrapper.unmount();
});
it("renders anonymous login, initial retry and all shadcn primitives", () => {
  state.care.error.value = "Failure";
  const wrapper = mount(CareDashboard);
  expect(wrapper.text()).toContain("Welcome back");
  wrapper.unmount();
  for (const component of [Button, Badge, ...Object.values(cards)]) {
    const node = mount(component, { slots: { default: "Content" } });
    expect(node.text()).toContain("Content");
    node.unmount();
  }
});
