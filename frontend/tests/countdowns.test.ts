import { afterEach, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import CountdownWorkspace from "../app/components/workspace/CountdownWorkspace.vue";
import CountdownCard from "../app/components/workspace/CountdownCard.vue";
import CountdownPresetEditor from "../app/components/workspace/CountdownPresetEditor.vue";
import PushPreferences from "../app/components/workspace/PushPreferences.vue";
import { remaining, progress, clockLabel } from "../app/lib/countdowns";
import { enablePush, pushSupported } from "../app/lib/push";
const base = { t: (s: string) => s, language: "en", timeZone: "UTC" };
const preset = {
  id: 1,
  reason: "Burping",
  minutes: 20,
  active: true,
  version: 1,
};
const item = {
  id: 1,
  preset_id: 1,
  child_id: 1,
  child: "Baby",
  reason: "Burping",
  duration_seconds: 1200,
  started_at: "2026-11-29T12:00:00Z",
  due_at: "2026-11-29T12:20:00Z",
  ended_at: null,
  status: "running",
  notes: "",
  version: 1,
  owner: "Caregiver",
  elapsed_seconds: 0,
};
const dataset = () => ({
  server_now: "2026-11-29T12:00:00Z",
  items: [{ ...item }],
  presets: [{ ...preset }],
  total: 1,
  can_start: true,
  can_change: true,
  can_create_preset: true,
  can_edit_preset: true,
});
const wrappers: any[] = [];
function render(component: any, props: any, stubs: any = {}) {
  const wrapper = mount(component, { props, global: { stubs } });
  wrappers.push(wrapper);
  return wrapper;
}
function button(wrapper: any, text: string) {
  return wrapper.findAll("button").find((b: any) => b.text() === text)!;
}
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
  vi.useRealTimers();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});
it("derives remaining time and progress from deadlines", () => {
  expect(remaining(item.due_at, Date.parse("2026-11-29T12:05:00Z"))).toBe(900);
  expect(remaining(item.due_at, Date.parse("2026-11-30T12:00:00Z"))).toBe(0);
  expect(progress(900, 1200)).toBe(25);
  expect(progress(-5, 1200)).toBe(100);
  expect(progress(1300, 1200)).toBe(0);
  expect(clockLabel(3661, "en")).toBe("01:01:01");
});
it("renders countdown, resynchronizes and edits only terminal notes", async () => {
  vi.useFakeTimers();
  let tick = 0;
  vi.spyOn(performance, "now").mockImplementation(() => tick);
  const request = vi.fn().mockResolvedValue({});
  const w = render(CountdownCard, {
    ...base,
    item: { ...item },
    serverNow: item.started_at,
    request,
    canChange: true,
  });
  expect(w.text()).toContain("00:20:00");
  tick = 5000;
  await vi.advanceTimersByTimeAsync(250);
  expect(w.text()).toContain("00:19:55");
  await button(w, "Cancel countdown").trigger("click");
  await flushPromises();
  expect(w.emitted("changed")).toHaveLength(1);
  await w.setProps({ serverNow: item.due_at });
  expect(w.text()).toContain("waiting for server");
  await w.setProps({
    item: {
      ...item,
      status: "completed",
      ended_at: item.due_at,
      elapsed_seconds: 1200,
    },
  });
  await button(w, "Add notes").trigger("click");
  await w.find("textarea").setValue("Burped");
  await w.find("form").trigger("submit");
  await flushPromises();
  expect(request).toHaveBeenLastCalledWith("countdowns/1/notes", {
    notes: "Burped",
    version: 1,
  });
  await w.setProps({
    item: {
      ...item,
      status: "cancelled",
      notes: "Old note",
      ended_at: item.due_at,
      elapsed_seconds: 60,
    },
  });
  await button(w, "Edit notes").trigger("click");
  await button(w, "Cancel").trigger("click");
  expect(w.text()).toContain("Old note");
  request.mockRejectedValue(new Error("offline"));
  await button(w, "Edit notes").trigger("click");
  await w.find("form").trigger("submit");
  await flushPromises();
  expect(w.find("[role=alert]").exists()).toBe(true);
});
it("creates presets and preserves explicit archive choices", async () => {
  const request = vi.fn().mockResolvedValue(preset);
  const w = render(CountdownPresetEditor, { ...base, request });
  await w.find("#countdown-reason").setValue("Burping");
  await w.find("form").trigger("submit");
  await flushPromises();
  expect(request).toHaveBeenCalledWith("countdown-presets", {
    reason: "Burping",
    minutes: 20,
    active: true,
    version: null,
  });
  expect(w.emitted("saved")).toHaveLength(1);
  await button(w, "Cancel").trigger("click");
  expect(w.emitted("cancel")).toHaveLength(1);
  const edit = render(CountdownPresetEditor, { ...base, request, preset });
  await edit.find("[type=checkbox]").setValue(false);
  await edit.find("form").trigger("submit");
  await flushPromises();
  expect(request.mock.calls.at(-1)?.[1].active).toBe(false);
  request.mockRejectedValue(new Error());
  await edit.find("form").trigger("submit");
  await flushPromises();
  expect(edit.find("[role=alert]").exists()).toBe(true);
});
it("reuses presets, retains retry keys, pauses refresh during editing and filters history", async () => {
  vi.useFakeTimers();
  // Chrome over a LAN HTTP address exposes getRandomValues but not randomUUID.
  vi.stubGlobal("crypto", {
    getRandomValues: (bytes: Uint8Array) => bytes.fill(7),
  });
  const data = dataset();
  let fail = false;
  const starts: any[] = [];
  const request = vi.fn(async (path: string, body?: any) => {
    if (path === "countdowns/start") {
      starts.push(body);
      if (fail) throw new Error();
      return item;
    }
    return structuredClone(data);
  });
  const w = render(
    CountdownWorkspace,
    { ...base, request, childId: "1" },
    { PushPreferences: true },
  );
  await flushPromises();
  await button(w, "New countdown preset").trigger("click");
  let calls = request.mock.calls.length;
  await vi.advanceTimersByTimeAsync(5000);
  expect(request.mock.calls.length).toBe(calls);
  w.findComponent(CountdownPresetEditor).vm.$emit("saved");
  await flushPromises();
  await button(w, "Edit").trigger("click");
  w.findComponent(CountdownPresetEditor).vm.$emit("cancel");
  await flushPromises();
  fail = true;
  await button(w, "Start").trigger("click");
  await flushPromises();
  fail = false;
  await button(w, "Start").trigger("click");
  await flushPromises();
  expect(starts[0].request_id).toBe("07070707-0707-4707-8707-070707070707");
  expect(starts[0].request_id).toBe(starts[1].request_id);
  w.findComponent(CountdownCard).vm.$emit("editing", true);
  calls = request.mock.calls.length;
  window.dispatchEvent(new Event("focus"));
  await flushPromises();
  expect(request.mock.calls.length).toBe(calls);
  w.findComponent(CountdownCard).vm.$emit("editing", false);
  data.server_now = item.due_at;
  data.items = [];
  await vi.advanceTimersByTimeAsync(5000);
  await flushPromises();
  expect(w.text()).toContain("record is available in history");
  await button(w, "Saved countdowns").trigger("click");
  await flushPromises();
  data.total = 41;
  await button(w, "History").trigger("click");
  await flushPromises();
  await button(w, "Next").trigger("click");
  await flushPromises();
  await button(w, "Previous").trigger("click");
  await flushPromises();
  await button(w, "Cancelled").trigger("click");
  await flushPromises();
  expect(request.mock.calls.at(-1)?.[0]).toContain("status=cancelled");
  await button(w, "All").trigger("click");
  await flushPromises();
  const dates = w.findAll('input[type="datetime-local"]');
  await dates[0].setValue("2026-11-29T00:00");
  await dates[1].setValue("2026-11-30T00:00");
  await flushPromises();
  expect(request.mock.calls.at(-1)?.[0]).toContain("since=");
  await w.setProps({ childId: "" });
  await flushPromises();
  await button(w, "Running").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("Select a child");
  data.presets = [];
  document.dispatchEvent(new Event("visibilitychange"));
  await flushPromises();
  expect(w.text()).toContain("Save a countdown once");
});
it("handles details, compact states, reload failures and outdated responses", async () => {
  const request = vi.fn(async (path: string) =>
    path === "countdowns/1"
      ? { ...item, status: "completed", ended_at: item.due_at }
      : dataset(),
  );
  const detail = render(
    CountdownWorkspace,
    { ...base, request, childId: "1", activityId: "1" },
    { PushPreferences: true },
  );
  await flushPromises();
  expect(detail.text()).toContain("Completed");
  const compact = render(CountdownWorkspace, {
    ...base,
    request,
    childId: "1",
    compact: true,
  });
  await flushPromises();
  expect(compact.find("a").attributes("href")).toBe("#/countdowns");
  request.mockRejectedValue(new Error());
  window.dispatchEvent(new Event("focus"));
  await flushPromises();
  expect(compact.text()).toContain("Unable to sync");
  await button(compact, "Refresh").trigger("click");
  await flushPromises();
  let resolve: any;
  request.mockImplementation(
    () =>
      new Promise((r) => {
        resolve = r;
      }),
  );
  window.dispatchEvent(new Event("focus"));
  detail.unmount();
  resolve(dataset());
  await flushPromises();
});
function fakePush() {
  const subscription = {
    toJSON: () => ({
      endpoint: "https://fcm.googleapis.com/x",
      keys: { p256dh: "x", auth: "y" },
    }),
  };
  const manager = {
    getSubscription: vi.fn().mockResolvedValue(null),
    subscribe: vi.fn().mockResolvedValue(subscription),
  };
  vi.stubGlobal("isSecureContext", true);
  vi.stubGlobal("PushManager", class {});
  vi.stubGlobal("Notification", {
    requestPermission: vi.fn().mockResolvedValue("granted"),
  });
  const serviceWorker = {
    register: vi.fn().mockResolvedValue({ pushManager: manager }),
    ready: Promise.resolve(),
  };
  Object.defineProperty(navigator, "serviceWorker", {
    configurable: true,
    value: serviceWorker,
  });
  return { manager, subscription, serviceWorker };
}
it("subscribes only after permission and persists actual device keys", async () => {
  vi.stubGlobal("isSecureContext", false);
  expect(pushSupported()).toBe(false);
  await expect(enablePush(vi.fn(), "public")).rejects.toThrow();
  const { manager, subscription } = fakePush();
  const request = vi.fn().mockResolvedValue({ id: 1, active: true });
  expect(pushSupported()).toBe(true);
  await enablePush(request, "public");
  expect(manager.subscribe).toHaveBeenCalledWith({
    userVisibleOnly: true,
    applicationServerKey: "public",
  });
  manager.getSubscription.mockResolvedValue(subscription);
  await enablePush(request, "public");
  expect(manager.subscribe).toHaveBeenCalledTimes(1);
  vi.mocked(Notification.requestPermission).mockResolvedValue("denied");
  await expect(enablePush(request, "public")).rejects.toThrow("denied");
});
it("shows notification configuration, enables and revokes devices", async () => {
  fakePush();
  const request = vi.fn(async (path: string) =>
    path === "push"
      ? {
          configured: true,
          public_key: "public",
          devices: [{ id: 1, active: true }],
        }
      : { id: 1, active: true },
  );
  const w = render(PushPreferences, { ...base, request });
  await flushPromises();
  await button(w, "Enable on this device").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("Notifications enabled");
  await button(w, "Disable").trigger("click");
  await flushPromises();
  expect(request).toHaveBeenCalledWith("push/subscriptions/1/disable", {});
  request.mockRejectedValue(new Error());
  await button(w, "Enable on this device").trigger("click");
  await flushPromises();
  expect(w.find("[role=alert]").exists()).toBe(true);
  const bad = render(PushPreferences, { ...base, request });
  await flushPromises();
  expect(bad.find("[role=alert]").exists()).toBe(true);
  const unconfigured = render(PushPreferences, {
    ...base,
    request: vi.fn().mockResolvedValue({ configured: false, devices: [] }),
  });
  await flushPromises();
  expect(unconfigured.text()).toContain("not configured");
  vi.stubGlobal("isSecureContext", false);
  const unsupported = render(PushPreferences, {
    ...base,
    request: vi.fn().mockResolvedValue({ configured: true, devices: [] }),
  });
  await flushPromises();
  expect(unsupported.text()).toContain("does not support");
});
it("service worker displays private notifications and opens only a same-origin detail", async () => {
  const callbacks: any = {};
  const show = vi.fn().mockResolvedValue(undefined),
    open = vi.fn().mockResolvedValue(undefined);
  vi.stubGlobal("self", {
    addEventListener: (name: string, callback: any) =>
      (callbacks[name] = callback),
    registration: {
      showNotification: show,
      scope: "https://baby.example/sub/",
    },
    clients: { openWindow: open },
  });
  await import("../public/countdown-sw.js");
  const event = {
    data: { json: () => ({ activity_id: 1, title: "Finished", body: "Open" }) },
    waitUntil: vi.fn(),
  };
  callbacks.push(event);
  expect(show).toHaveBeenCalledWith("Finished", {
    body: "Open",
    tag: "countdown:1",
    data: { activity_id: 1 },
  });
  callbacks.push({ data: null });
  callbacks.push({ data: { json: () => ({ activity_id: -1 }) } });
  const close = vi.fn();
  callbacks.notificationclick({
    notification: { close, data: { activity_id: 1 } },
    waitUntil: vi.fn(),
  });
  expect(open).toHaveBeenCalledWith(
    "https://baby.example/sub/#/countdowns?activity=1",
  );
  callbacks.notificationclick({
    notification: { close, data: { activity_id: "https://evil.test" } },
  });
});

it("shows an error if request key generation fails instead of silently ignoring Start", async () => {
  vi.stubGlobal("crypto", {
    getRandomValues: () => {
      throw new Error("Unavailable");
    },
  });
  const request = vi.fn(async () => dataset());
  const w = render(
    CountdownWorkspace,
    { ...base, request, childId: "1" },
    { PushPreferences: true },
  );
  await flushPromises();
  await button(w, "Start").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("Unable to save. Please try again.");
  expect(request.mock.calls.length).toBe(1);
  expect(button(w, "Start").attributes("disabled")).toBeUndefined();
});

it("keeps the live card and controls during a slow refresh without overlapping polls", async () => {
  vi.useFakeTimers();
  const request = vi.fn().mockResolvedValue(dataset());
  const w = render(
    CountdownWorkspace,
    { ...base, childId: "1", request },
    { PushPreferences: true },
  );
  await flushPromises();
  const card = w.getComponent(CountdownCard).element;
  let resolve!: (value: unknown) => void;
  request.mockImplementationOnce(
    () =>
      new Promise((done) => {
        resolve = done;
      }),
  );
  await vi.advanceTimersByTimeAsync(5000);
  const calls = request.mock.calls.length;
  await vi.advanceTimersByTimeAsync(10000);
  expect(request.mock.calls.length).toBe(calls);
  expect(w.getComponent(CountdownCard).element).toBe(card);
  expect(button(w, "Cancel countdown").attributes("disabled")).toBeUndefined();
  resolve(dataset());
  await flushPromises();
  expect(w.getComponent(CountdownCard).element).toBe(card);
});
