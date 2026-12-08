import { afterEach, expect, it, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import DailyActivitySummary from "../app/components/workspace/DailyActivitySummary.vue";
import UpcomingCare from "../app/components/workspace/UpcomingCare.vue";
import CollapsibleCarePanel from "../app/components/workspace/CollapsibleCarePanel.vue";
const wrappers: any[] = [];
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
  vi.restoreAllMocks();
});
const t = (key: string) => key;
const props = {
  childId: "1",
  day: "2026-11-30",
  refreshKey: "now",
  language: "en",
  timeZone: "UTC",
  t,
};
it("loads complete daily summaries and follows child, date and refresh changes", async () => {
  const request = vi.fn().mockResolvedValue({
    incidents: {
      count: 2,
      latest_at: "2026-11-30T12:00:00Z",
      latest_name: "Reflux",
    },
    activities: { completed: 3, running: 1, duration_seconds: 120 },
  });
  const w = mount(DailyActivitySummary, { props: { ...props, request } });
  wrappers.push(w);
  await flushPromises();
  expect(request).toHaveBeenCalledWith(
    "overview/activity-summary?day=2026-11-30&child_id=1",
  );
  expect(w.text()).toContain("Reflux");
  expect(w.text()).toContain("2m");
  expect(w.text()).toContain("Currently in progress");
  expect(w.get('a[href="#/reports/incidents-daily"]').text()).toBe("Reports");
  request.mockResolvedValue({
    incidents: { count: 0, latest_at: null, latest_name: "" },
    activities: null,
  });
  await w.setProps({ childId: "", day: "2026-12-01" });
  await flushPromises();
  expect(request).toHaveBeenCalledWith(
    "overview/activity-summary?day=2026-12-01",
  );
  expect(w.text()).toContain("No incidents in the selected day.");
  expect(w.text()).not.toContain("Currently in progress");
  request.mockResolvedValue({
    incidents: null,
    activities: { completed: 0, running: 0, duration_seconds: 0 },
  });
  await w.setProps({ refreshKey: "later" });
  await flushPromises();
  expect(w.text()).not.toContain("View incidents");
  request.mockRejectedValue(new Error("network"));
  await w.setProps({ refreshKey: "error" });
  await flushPromises();
  expect(w.find('[role="alert"]').exists()).toBe(true);
  request.mockResolvedValue({ incidents: null, activities: null });
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.findAll("section")).toHaveLength(0);
});
it("collapses independently, preserves editor DOM, and keeps choices through refresh", async () => {
  const item = {
    id: "1",
    title: "Visit",
    child: "Baby",
    at: "2026-11-30T12:00:00Z",
    detail: "Clinic",
    href: "#/calendar",
  };
  const request = vi.fn().mockResolvedValue({
    events: [item],
    doses: [{ ...item, id: "2", title: "Medicine" }],
  });
  const w = mount(UpcomingCare, { props: { ...props, request } });
  wrappers.push(w);
  await flushPromises();
  const panels = w.findAllComponents(CollapsibleCarePanel);
  expect(panels).toHaveLength(2);
  const button = panels[0]!.get("button");
  expect(button.attributes("aria-expanded")).toBe("true");
  expect(button.attributes("aria-label")).toContain("Collapse Events");
  const bodyId = button.attributes("aria-controls");
  await button.trigger("click");
  expect(button.attributes("aria-expanded")).toBe("false");
  expect(panels[0]!.get(`[id="${bodyId}"]`).attributes("style")).toContain(
    "display: none",
  );
  expect(panels[0]!.text()).toContain("Visit");
  expect(panels[1]!.get("button").attributes("aria-expanded")).toBe("true");
  await panels[1]!.get("button").trigger("click");
  await w.setProps({ refreshKey: "next" });
  await flushPromises();
  expect(
    w
      .findAllComponents(CollapsibleCarePanel)
      .every((p) => p.get("button").attributes("aria-expanded") === "false"),
  ).toBe(true);
  await w.findComponent(CollapsibleCarePanel).get("button").trigger("click");
  expect(
    w
      .findComponent(CollapsibleCarePanel)
      .get("button")
      .attributes("aria-expanded"),
  ).toBe("true");
  await w.setProps({ medicationOnly: true });
  await flushPromises();
  expect(w.findAllComponents(CollapsibleCarePanel)).toHaveLength(1);
  expect(w.text()).toContain("Next doses");
});
