import { afterEach, describe, expect, it, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { defineComponent, ref } from "vue";
import { useActivityCharts } from "../app/composables/useActivityCharts";
import { distribution, projectDay, shiftDay } from "../app/lib/activityCharts";
import DailyTimeline from "../app/components/charts/DailyTimeline.vue";
import WeeklyTimeline from "../app/components/charts/WeeklyTimeline.vue";
import RadialTimeline from "../app/components/charts/RadialTimeline.vue";
import TimeDistribution from "../app/components/charts/TimeDistribution.vue";
import ActivityCharts from "../app/components/charts/ActivityCharts.vue";
import ThemeToggle from "../app/components/ThemeToggle.vue";
import ActivityIcon from "../app/components/ActivityIcon.vue";
import { activity, categories, rows } from "./chartFixtures";

const t = (key: string) => key;
const day = projectDay(
  rows,
  "2026-11-29",
  "UTC",
  Date.parse("2026-11-29T12:00:00Z"),
);
const props = {
  day,
  categories: categories.slice(0, 3),
  language: "en-GB",
  timeZone: "UTC",
  t,
};
const payload = {
  activities: rows,
  categories,
  time_zone: "UTC",
  server_now: "2026-11-29T12:00:00Z",
};
const success = (data = payload) => ({ ok: true, json: async () => data });
afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  vi.useRealTimers();
  document.documentElement.removeAttribute("data-theme");
  localStorage.clear();
});

async function exerciseMark(wrapper: any) {
  const mark = wrapper.get('[role="button"]');
  for (const event of ["mouseenter", "focus", "click"]) {
    await mark.trigger(event);
    expect(wrapper.find('[role="tooltip"]').exists()).toBe(true);
  }
  await mark.trigger("keydown", { key: "Enter" });
  await mark.trigger("keydown", { key: " " });
  await mark.trigger("blur");
  expect(wrapper.find('[role="tooltip"]').exists()).toBe(false);
  await mark.trigger("click");
  await wrapper.get("section").trigger("keydown", { key: "Escape" });
  expect(wrapper.find('[role="tooltip"]').exists()).toBe(false);
  await mark.trigger("click");
  await wrapper.get("section").trigger("mouseleave");
}

describe("independent chart components", () => {
  it("renders intervals and point markers with keyboard, hover and touch details", async () => {
    const wrapper = mount(DailyTimeline, { props });
    expect(wrapper.findAll("[data-activity]")).toHaveLength(3);
    expect(wrapper.text()).toContain("24:00");
    await exerciseMark(wrapper);
    await wrapper.get('[data-activity="a"]').trigger("focus");
    expect(wrapper.get('[role="tooltip"]').text()).toContain("In this day");
    expect(wrapper.get('[role="tooltip"]').text()).toContain("4h 00m");
    wrapper.unmount();
  });
  it("renders seven rows without hiding simultaneous events and navigates weeks", async () => {
    const days = Array.from({ length: 7 }, (_, index) =>
      projectDay(rows, shiftDay("2026-11-23", index), "UTC", 0),
    );
    const wrapper = mount(WeeklyTimeline, {
      props: { ...props, days, selectedDay: day.day },
    });
    expect(wrapper.findAll(".chart-row-label")).toHaveLength(7);
    await wrapper.get('[aria-label="Previous week"]').trigger("click");
    await wrapper.get('[aria-label="Next week"]').trigger("click");
    expect(wrapper.emitted("change")).toEqual([["2026-11-22"], ["2026-12-06"]]);
    await exerciseMark(wrapper);
    const dstDays = Array.from({ length: 7 }, (_, index) =>
      projectDay([], shiftDay("2026-03-02", index), "America/New_York", 0),
    );
    await wrapper.setProps({ days: dstDays });
    expect(wrapper.findAll(".row-clock-tick")).toHaveLength(9);
    expect(wrapper.findAll(".row-clock-tick")[1]!.text()).toBe("03:52");
    await wrapper.setProps({ days: [] });
    expect(wrapper.find("svg.timeline-plot").exists()).toBe(false);
    wrapper.unmount();
  });
  it("renders radial rings, ongoing arcs, point markers and details", async () => {
    const running = projectDay(
      [...rows, activity("live", "2026-11-29T05:00:00Z", null)],
      day.day,
      "UTC",
      Date.parse("2026-11-29T06:00:00Z"),
    );
    const wrapper = mount(RadialTimeline, {
      props: { ...props, day: running },
    });
    expect(wrapper.find(".ongoing-mark").exists()).toBe(true);
    expect(wrapper.findAll(".radial-track")).toHaveLength(3);
    await exerciseMark(wrapper);
    const marks = wrapper.findAll('[role="button"]');
    await marks[1]!.trigger("click");
    expect(wrapper.text()).toContain("In progress");
    wrapper.unmount();
  });
  it("renders the donut with time, percentages, neutral gaps and full empty days", async () => {
    const wrapper = mount(TimeDistribution, {
      props: {
        ...props,
        items: distribution(day, categories),
        total: day.duration,
      },
    });
    expect(wrapper.text()).toContain("24h 00m");
    expect(wrapper.text()).toContain("Simultaneous");
    expect(wrapper.text()).toContain("83.3%");
    await exerciseMark(wrapper);
    await wrapper.setProps({
      items: distribution(projectDay([], day.day, "UTC", 0), categories),
    });
    expect(wrapper.findAll("path.chart-mark")).toHaveLength(1);
    expect(wrapper.text()).toContain("100.0%");
    wrapper.unmount();
  });
  it("renders a reusable diaper icon and generic fallbacks", () => {
    const diaper = mount(ActivityIcon, { props: { kind: "changes" } });
    expect(diaper.get('[data-icon="diaper"]').attributes("viewBox")).toBe(
      "0 0 24 24",
    );
    for (const kind of [
      "feedings",
      "sleep",
      "medication",
      "timers",
      "unknown",
    ]) {
      const icon = mount(ActivityIcon, { props: { kind, size: 22 } });
      expect(icon.find("svg").exists()).toBe(true);
      icon.unmount();
    }
    diaper.unmount();
  });
});

describe("chart requests and composition", () => {
  it("loads a complete week, updates selection and refreshes active data", async () => {
    vi.useFakeTimers();
    const fetcher = vi.fn().mockResolvedValue(success());
    vi.stubGlobal("fetch", fetcher);
    const wrapper = mount(ActivityCharts, {
      props: { childId: "1", day: day.day, language: "en-GB", t },
    });
    expect(wrapper.text()).toContain("Loading");
    await flushPromises();
    expect(wrapper.findAll("section.routine-chart")).toHaveLength(4);
    expect(fetcher.mock.calls[0]![0]).toContain(
      "start_date=2026-11-23&end_date=2026-11-29",
    );
    await wrapper.get('[aria-label="Next week"]').trigger("click");
    expect(wrapper.emitted("change")![0]).toEqual(["2026-12-06"]);
    await vi.advanceTimersByTimeAsync(60000);
    expect(fetcher).toHaveBeenCalledTimes(2);
    await wrapper.setProps({ childId: "" });
    expect(wrapper.text()).toContain("Select a child");
    wrapper.unmount();
    expect(vi.getTimerCount()).toBe(0);
  });
  it("handles empty days, date-only measurements, invalid times, DST and retry", async () => {
    const data = {
      ...payload,
      activities: [
        { ...rows[0]!, date: day.day, start_at: null },
        activity("bad", "invalid", null),
      ],
    };
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce({ ok: false, status: 500 })
      .mockResolvedValue(success(data));
    vi.stubGlobal("fetch", fetcher);
    const wrapper = mount(ActivityCharts, {
      props: { childId: "1", day: day.day, language: "en-GB", t },
    });
    await flushPromises();
    expect(wrapper.get('[role="alert"]').text()).toContain("Unable");
    await wrapper.get("button").trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("No timed activities");
    expect(wrapper.text()).toContain("Records without a time");
    expect(wrapper.text()).toContain("Records with invalid times");
    fetcher.mockResolvedValue(
      success({ ...payload, activities: [], time_zone: "America/New_York" }),
    );
    await wrapper.setProps({ day: "2026-03-08" });
    await flushPromises();
    expect(wrapper.text()).toContain("clock change");
    expect(wrapper.text()).toContain("23h 00m");
    wrapper.unmount();
  });
  it("discards stale successes and failures, and ignores responses after unmount", async () => {
    const child = ref("1"),
      selected = ref(day.day);
    let firstResolve: (value: any) => void = () => {},
      secondReject: (error: Error) => void = () => {};
    const fetcher = vi
      .fn()
      .mockImplementationOnce(
        () =>
          new Promise((resolve) => {
            firstResolve = resolve;
          }),
      )
      .mockImplementationOnce(
        () =>
          new Promise((_, reject) => {
            secondReject = reject;
          }),
      )
      .mockResolvedValue(success());
    let state: ReturnType<typeof useActivityCharts>;
    const Host = defineComponent({
      setup() {
        state = useActivityCharts(
          () => child.value,
          () => selected.value,
          fetcher,
        );
        return () => null;
      },
    });
    const wrapper = mount(Host);
    child.value = "2";
    await flushPromises();
    firstResolve(success());
    await flushPromises();
    expect(state!.data.value).toBeNull();
    child.value = "3";
    await flushPromises();
    secondReject(new Error("stale"));
    await flushPromises();
    expect(state!.error.value).toBe(false);
    expect(state!.data.value).toEqual(payload);
    selected.value = "";
    await flushPromises();
    expect(state!.data.value).toBeNull();
    fetcher.mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          firstResolve = resolve;
        }),
    );
    selected.value = day.day;
    await flushPromises();
    wrapper.unmount();
    firstResolve(success());
    await flushPromises();
    expect(state!.data.value).toBeNull();
  });
});

describe("theme preferences", () => {
  it("follows system changes and lets the user choose persistent light or dark themes", async () => {
    const media = {
      matches: true,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    };
    vi.stubGlobal(
      "matchMedia",
      vi.fn(() => media),
    );
    const wrapper = mount(ThemeToggle, { props: { t } });
    expect(document.documentElement.dataset.theme).toBe("dark");
    media.matches = false;
    media.addEventListener.mock.calls[0]![1]();
    expect(document.documentElement.dataset.theme).toBe("light");
    await wrapper.get("select").setValue("dark");
    expect(localStorage.getItem("babybuddy-theme")).toBe("dark");
    expect(document.documentElement.dataset.theme).toBe("dark");
    wrapper.unmount();
    expect(media.removeEventListener).toHaveBeenCalled();
    const next = mount(ThemeToggle, { props: { t } });
    await flushPromises();
    expect((next.get("select").element as HTMLSelectElement).value).toBe(
      "dark",
    );
    next.unmount();
  });
  it("survives unavailable browser storage and media preferences", async () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    vi.stubGlobal("matchMedia", undefined);
    const wrapper = mount(ThemeToggle, { props: { t } });
    expect(document.documentElement.dataset.theme).toBe("light");
    await wrapper.get("select").setValue("light");
    expect(document.documentElement.dataset.theme).toBe("light");
    wrapper.unmount();
  });
});
