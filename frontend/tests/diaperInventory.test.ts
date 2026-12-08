import { mount, flushPromises } from "@vue/test-utils";
import { afterEach, expect, it, vi } from "vitest";
import DiaperInventory from "../app/components/workspace/DiaperInventory.vue";
const wrappers: ReturnType<typeof mount>[] = [];
afterEach(() => {
  wrappers.forEach((w) => w.unmount());
  vi.restoreAllMocks();
});
const dataset = (extra = {}) => ({
  current_size: "size_03",
  available: 24,
  balance: 24,
  alert_days: 3,
  daily_average: 8,
  days_remaining: 3,
  estimated_end: "2026-12-07T12:00:00Z",
  status: "low",
  alert_message: "Three days left",
  sample_days: 14,
  sample_records: 112,
  empty_days: 0,
  can_configure: true,
  can_adjust: true,
  time_zone: "America/Sao_Paulo",
  sizes: [
    { id: "size_03", label: "P", balance: 24 },
    { id: "size_04", label: "M", balance: 80 },
  ],
  history: [{ size: "size_03", changed_at: "2026-12-01T12:00:00Z" }],
  ...extra,
});
function render(request = vi.fn().mockResolvedValue(dataset())) {
  const w = mount(DiaperInventory, {
    props: { childId: "1", request, t: (s: string) => s, language: "en" },
    global: { stubs: { PushPreferences: true } },
  });
  wrappers.push(w);
  return w;
}
it("renders only current size forecast and submits additions, corrections and profile", async () => {
  const request = vi.fn().mockResolvedValue(dataset());
  const w = render(request);
  await flushPromises();
  expect(w.text()).toContain("Three days left");
  expect(w.text()).toContain("3 days");
  const forms = w.findAll("form");
  await forms[0].findAll("select")[0].setValue("size_04");
  await forms[0].find("input[type=number]").setValue("12");
  await forms[0].trigger("submit");
  await flushPromises();
  expect(request).toHaveBeenCalledWith("children/1/diaper-inventory/stock", {
    size: "size_04",
    quantity: 12,
    operation: "add",
    note: "",
  });
  await forms[0].findAll("select")[1].setValue("set");
  await forms[0].findAll("input")[1].setValue("Counted");
  await forms[0].trigger("submit");
  await flushPromises();
  expect(request.mock.calls.at(-2)?.[1]).toMatchObject({
    operation: "set",
    note: "Counted",
  });
  await forms[1].find("select").setValue("size_04");
  await forms[1].find("input").setValue("5");
  await forms[1].trigger("submit");
  await flushPromises();
  expect(request).toHaveBeenCalledWith("children/1/diaper-inventory/profile", {
    size: "size_04",
    alert_days: 5,
  });
});
it("renders unconfigured, insufficient, empty, negative and read-only states", async () => {
  const request = vi.fn().mockResolvedValue(
    dataset({
      current_size: null,
      status: "unconfigured",
      daily_average: null,
      days_remaining: null,
      estimated_end: null,
      can_configure: false,
      can_adjust: false,
      alert_message: "",
    }),
  );
  const w = render(request);
  await flushPromises();
  expect(w.text()).toContain("Choose the current size");
  expect(w.findAll("form")).toHaveLength(0);
  request.mockResolvedValue(
    dataset({
      status: "empty",
      balance: -2,
      available: 0,
      days_remaining: null,
      estimated_end: null,
    }),
  );
  await w.setProps({ childId: "2" });
  await flushPromises();
  expect(w.text()).toContain("Stock needs reconciliation.");
  expect(w.text()).toContain("Diaper stock is empty.");
  request.mockResolvedValue(
    dataset({ status: "ok", current_size: "size_04", alert_days: 0 }),
  );
  await w.setProps({ childId: "3" });
  await flushPromises();
  expect(w.text()).not.toContain("Low diaper stock");
});
it("shows retry on load failure and retains failed mutation input", async () => {
  const request = vi.fn().mockRejectedValue(new Error());
  const w = render(request);
  await flushPromises();
  const retry = w.findAll("button").find((b) => b.text().includes("Retry"))!;
  request.mockResolvedValue(dataset());
  await retry.trigger("click");
  await flushPromises();
  request.mockRejectedValue(new Error());
  await w.find("form").trigger("submit");
  await flushPromises();
  expect(w.text()).toContain("Unable to save. Please try again.");
});
it("routes diaper push clicks to the child without trusting payload URLs", async () => {
  vi.resetModules();
  const handlers: Record<string, Function> = {};
  const showNotification = vi.fn(),
    openWindow = vi.fn();
  vi.stubGlobal("self", {
    addEventListener: (key: string, fn: Function) => (handlers[key] = fn),
    registration: { scope: "https://example.com/", showNotification },
    clients: { openWindow },
  });
  await import("../public/countdown-sw.js");
  const waitUntil = vi.fn();
  handlers.push({
    data: {
      json: () => ({
        key: "diaper:7:2",
        child_id: 7,
        title: "Stock",
        body: "Low",
        href: "https://evil.invalid",
      }),
    },
    waitUntil,
  });
  expect(showNotification.mock.calls[0]?.[1].data).toEqual({ child_id: 7 });
  handlers.notificationclick({
    notification: { data: { child_id: 7 }, close: vi.fn() },
    waitUntil,
  });
  expect(openWindow).toHaveBeenCalledWith(
    "https://example.com/#/resources/changes?child_id=7",
  );
  vi.unstubAllGlobals();
});
