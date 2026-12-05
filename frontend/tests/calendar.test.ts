import { config } from "@vue/test-utils";
config.global.stubs.CountdownWorkspace = true;
import { afterEach, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import CalendarWorkspace from "../app/components/workspace/CalendarWorkspace.vue";
import CalendarMonthGrid from "../app/components/workspace/CalendarMonthGrid.vue";
import MedicationWorkspace from "../app/components/workspace/MedicationWorkspace.vue";
import ChildSelector from "../app/components/workspace/ChildSelector.vue";
import ChildIdentity from "../app/components/workspace/ChildIdentity.vue";
import DoseConfirmation from "../app/components/workspace/DoseConfirmation.vue";
import AgendaEntry from "../app/components/workspace/AgendaEntry.vue";
import UpcomingCare from "../app/components/workspace/UpcomingCare.vue";
import RecordList from "../app/components/workspace/RecordList.vue";
import {
  initialCalendarDay,
  shiftMonth,
  monthLabel,
  weekdayLabels,
  type AgendaItem,
} from "../app/lib/calendar";
import type { Resource } from "../app/lib/workspace";
const t = (s: string) => s;
const base = { t, language: "en", timeZone: "UTC" };
const item: AgendaItem = {
  id: "1:date",
  title: "Medicine",
  child: "Baby",
  at: "2026-11-29T12:00:00Z",
  detail: "1 ml",
  href: "#/calendar?date=2026-11-29",
  treatment_id: 1,
  signature: "v1",
  can_confirm: true,
};
const child = {
  id: 1,
  name: "Baby",
  birth_date: "2026-11-01",
  picture: "/photo.png",
  slug: "baby",
};
const resources: Resource[] = ["events", "treatments", "medication"].map(
  (kind) => ({
    kind,
    label: kind,
    group: kind === "events" ? "calendar" : "medication",
    can_add: true,
    can_change: true,
    can_view: true,
    can_delete: true,
  }),
);
const wrappers: ReturnType<typeof mount>[] = [];
function render(component: any, props: any) {
  const w = mount(component, { props });
  wrappers.push(w);
  return w;
}
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
  vi.restoreAllMocks();
});
it("formats calendar months and weekday headers in the active language", () => {
  expect(initialCalendarDay(undefined, "2026-11-29")).toBe("2026-11-29");
  expect(initialCalendarDay("bad", "2026-11-29")).toBe("2026-11-29");
  expect(initialCalendarDay("2026-13-01", "2026-11-29")).toBe("2026-11-29");
  expect(initialCalendarDay("2026-02-31", "2026-11-29")).toBe("2026-11-29");
  expect(initialCalendarDay("2026-12-01", "2026-11-29")).toBe("2026-12-01");
  expect(shiftMonth("2026-12", 1)).toBe("2027-01");
  expect(shiftMonth("2026-01", -1)).toBe("2025-12");
  expect(monthLabel("2026-11", "pt-BR")).toContain("novembro");
  expect(weekdayLabels("en")).toEqual([
    "Mon",
    "Tue",
    "Wed",
    "Thu",
    "Fri",
    "Sat",
    "Sun",
  ]);
});
it("shows identity in selector choices and supports selecting, escape and outside clicks", async () => {
  const w = render(ChildSelector, {
    ...base,
    children: [child, { ...child, id: 2, name: "Other", picture: null }],
    modelValue: "1",
  });
  expect(w.get("summary").text()).toContain("Born on");
  expect(w.get("a").attributes("href")).toBe("#/entries/children/1");
  await w.get("a").trigger("click");
  expect(w.get("img").attributes("src")).toBe("/photo.png");
  await w.get("summary").trigger("click");
  await w.findAll("button")[1]!.trigger("click");
  expect(w.emitted("update:modelValue")?.at(-1)).toEqual(["2"]);
  await w.setProps({ modelValue: "2" });
  expect(w.get("summary").text()).toContain("Other");
  await w.get("summary").trigger("click");
  await w.get("details").trigger("keydown", { key: "Escape" });
  expect((w.get("details").element as HTMLDetailsElement).open).toBe(false);
  await w.findAll("button")[0]!.trigger("click");
  expect(w.emitted("update:modelValue")?.at(-1)).toEqual(["1"]);
  await w.setProps({ modelValue: "" });
  expect(w.get("summary").text()).toContain("No children yet");
  expect(w.text()).not.toContain("All children");
  await w.get("summary").trigger("click");
  document.dispatchEvent(new Event("pointerdown"));
  expect((w.get("details").element as HTMLDetailsElement).open).toBe(false);
  const identity = render(ChildIdentity, { ...base });
  expect(identity.find("small").exists()).toBe(false);
});
it("confirms now and explicit times, retaining the retry key and showing recorded status", async () => {
  const request = vi
    .fn()
    .mockRejectedValueOnce(new Error("network"))
    .mockResolvedValue({});
  const w = render(DoseConfirmation, { ...base, item, request });
  await w.findAll("button")[0]!.trigger("click");
  expect(w.text()).toContain("server clock");
  await w.get("form").trigger("submit");
  await flushPromises();
  expect(w.find('[role="alert"]').exists()).toBe(true);
  const key = request.mock.calls[0]![1].request_key;
  await w.get("form").trigger("submit");
  await flushPromises();
  expect(request.mock.calls[1]![1].request_key).toBe(key);
  expect(request.mock.calls[1]![1].taken_at).toBeNull();
  expect(w.emitted("changed")).toHaveLength(1);
  await w.findAll("button")[1]!.trigger("click");
  await w.get('input[type="datetime-local"]').setValue("2026-11-29T11:00:00");
  await w.get("form").trigger("submit");
  await flushPromises();
  expect(request.mock.calls[2]![1].time_mode).toBe("explicit");
  expect(request.mock.calls[2]![1].taken_at).toContain("11:00");
  await w.setProps({ item: { ...item, is_future: true } });
  await w.findAll("button")[0]!.trigger("click");
  expect(w.text()).toContain("This dose is scheduled for a future time.");
  await w.get("form").trigger("submit");
  await flushPromises();
  expect(request.mock.calls[3]![1].confirm_early).toBe(true);
  await w.findAll("button")[0]!.trigger("click");
  await w.get('button[type="button"]').trigger("click");
  expect(w.find("form").exists()).toBe(false);
  await w.setProps({ item: { ...item, taken_at: item.at, medication_id: 5 } });
  expect(w.text()).toContain("Taken");
  expect(w.get("a").attributes("href")).toBe("#/entries/medication/5");
  await w.setProps({ item: { ...item, can_confirm: false } });
  expect(w.text()).toContain("Scheduled dose");
  await w.setProps({
    item: { ...item, status: "skipped", can_confirm: false },
  });
  expect(w.text()).toContain("Not given");
  expect(w.text()).not.toContain("Scheduled dose");
  expect(w.find("button").exists()).toBe(false);
});
it("renders event ranges and medication actions in reusable agenda entries", async () => {
  const request = vi.fn().mockResolvedValue({});
  const w = render(AgendaEntry, {
    ...base,
    item: { ...item, end: "2026-11-30T12:00:00Z" },
    kind: "events",
    request,
  });
  expect(w.text()).toContain("Nov 30");
  expect(w.findComponent(DoseConfirmation).exists()).toBe(false);
  await w.setProps({ kind: "doses", item: { ...item, detail: "" } });
  w.getComponent(DoseConfirmation).vm.$emit("editing", true);
  w.getComponent(DoseConfirmation).vm.$emit("changed");
  expect(w.emitted("editing")).toEqual([[true]]);
  expect(w.emitted("changed")).toHaveLength(1);
});
it("navigates calendar months, selects days, refreshes and handles empty/error states", async () => {
  const days = [
    {
      date: "2026-11-29",
      in_month: true,
      events: [{ ...item, id: "event", end: "2026-11-30T12:00:00Z" }],
      doses: [item],
    },
    { date: "2026-11-30", in_month: true, events: [], doses: [] },
    { date: "2026-12-01", in_month: false, events: [], doses: [] },
  ];
  const request = vi.fn().mockResolvedValue({ server_now: item.at, days });
  const w = render(CalendarWorkspace, {
    ...base,
    request,
    childId: "1",
    serverNow: item.at,
    resources,
    refreshKey: 0,
  });
  await flushPromises();
  expect(request).toHaveBeenCalledWith(
    "calendar?year=2026&month=11&child_id=1",
  );
  expect(w.get('a[href="#/entries/events/new?child_id=1"]').exists()).toBe(
    true,
  );
  expect(w.findAll(".calendar-day")).toHaveLength(3);
  expect(w.findAllComponents(AgendaEntry)).toHaveLength(2);
  w.findAllComponents(AgendaEntry)[1]!.vm.$emit("editing", true);
  w.findAllComponents(AgendaEntry)[1]!.vm.$emit("changed");
  await flushPromises();
  await w.findAll(".calendar-day")[1]!.trigger("click");
  expect(w.text()).toContain("Nothing scheduled for this day.");
  await w.get('button[aria-label="Next month"]').trigger("click");
  await flushPromises();
  expect(request.mock.calls.at(-1)![0]).toContain("month=12");
  await w.get('button[aria-label="Previous month"]').trigger("click");
  await flushPromises();
  await w
    .findAll("button")
    .find((b: any) => b.text() === "Today")!
    .trigger("click");
  await flushPromises();
  expect(w.findAllComponents(AgendaEntry)).toHaveLength(2);
  await w
    .findAll("button")
    .find((b: any) => b.text() === "Refresh")!
    .trigger("click");
  await flushPromises();
  await w.setProps({ childId: "", resources: [], refreshKey: 1 });
  await flushPromises();
  expect(request.mock.calls.at(-1)![0]).not.toContain("child_id");
  expect(w.find('a[href*="/new"]').exists()).toBe(false);
  request.mockRejectedValue(new Error("offline"));
  await w.setProps({ refreshKey: 2 });
  await flushPromises();
  expect(w.find('[role="alert"]').exists()).toBe(true);
  request.mockResolvedValue({ server_now: item.at, days: [] });
  await w
    .findAll("button")
    .find((b: any) => b.text() === "Retry")!
    .trigger("click");
  await flushPromises();
  expect(w.text()).toContain("Nothing scheduled");
  const dated = render(CalendarWorkspace, {
    ...base,
    request,
    childId: "",
    serverNow: item.at,
    initialDay: "2027-01-05",
    resources: [],
    refreshKey: 0,
  });
  await flushPromises();
  expect(dated.text()).toContain("January 2027");
});
it("shows new medication workspace and preserves history without the old add action", async () => {
  const request = vi
    .fn()
    .mockImplementation(async (path: string) =>
      path.startsWith("upcoming")
        ? { events: [], doses: [item] }
        : { count: 0, page_size: 25, rows: [] },
    );
  const w = render(MedicationWorkspace, {
    ...base,
    request,
    childId: "1",
    resources,
    refreshKey: "1",
  });
  await flushPromises();
  expect(request.mock.calls[0]![0]).toBe("upcoming?child_id=1&dose_days=3");
  expect(w.find('a[href*="entries/medication/new"]').exists()).toBe(false);
  const upcoming = w.getComponent(UpcomingCare);
  upcoming.getComponent(AgendaEntry).vm.$emit("editing", true);
  upcoming.getComponent(AgendaEntry).vm.$emit("changed");
  await flushPromises();
  await w.get(".workspace-tabs").findAll("button")[1]!.trigger("click");
  await flushPromises();
  expect(w.getComponent(RecordList).props("resource").can_add).toBe(false);
  await w.setProps({ resources: [], childId: "" });
  expect(w.text()).toContain("Permission denied.");
  await w.get(".workspace-tabs").findAll("button")[0]!.trigger("click");
  await flushPromises();
  expect(request.mock.calls.at(-1)![0]).toBe("upcoming?dose_days=3");
});
