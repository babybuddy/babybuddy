import { afterEach, expect, it, vi } from "vitest";
import { mount, shallowMount, flushPromises } from "@vue/test-utils";
import FeedingSummary from "../app/components/workspace/FeedingSummary.vue";
import CareOverview from "../app/components/workspace/CareOverview.vue";
import ReportsWorkspace from "../app/components/workspace/ReportsWorkspace.vue";
const wrappers: any[] = [];
afterEach(() => wrappers.splice(0).forEach((w) => w.unmount()));
const t = (s: string) => s;
const foods = [
  {
    name: "Apple",
    uses: 3,
    days_used: 2,
    last_day: "2026-11-30",
    rating: 4.5,
    rating_count: 2,
    volume: null,
    weight: { value: 200, unit: "g" },
  },
  {
    name: "Yogurt",
    uses: 1,
    days_used: 1,
    last_day: "2026-11-30",
    rating: null,
    rating_count: 0,
    volume: { value: 120, unit: "mL" },
    weight: null,
  },
  {
    name: "Pear",
    uses: 1,
    days_used: 1,
    last_day: "2026-11-30",
    rating: null,
    rating_count: 0,
    volume: null,
    weight: null,
  },
];
const summary = {
  insights: [
    {
      kind: "feeding",
      title: "Breastfeeding",
      paragraphs: ["Duration percentile: 50"],
    },
  ],
  start: "2026-11-01",
  end: "2026-11-30",
  count: 5,
  active_days: 2,
  breast_count: 1,
  breast_seconds: 600,
  volume: { value: 120, unit: "mL" },
  weight: { value: 200, unit: "g" },
  unspecified_count: 1,
  food_count: 3,
  foods,
  leaders: {
    uses: ["Apple"],
    rating: ["Apple"],
    volume: ["Yogurt"],
    weight: ["Apple"],
  },
};
const props = { childId: "1", refreshKey: "now", language: "en", t };
it("shows separate quantities, rating samples, period filters, and empty/error states", async () => {
  const request = vi.fn().mockResolvedValue(summary);
  const w = mount(FeedingSummary, { props: { ...props, request } });
  wrappers.push(w);
  await flushPromises();
  expect(request).toHaveBeenCalledWith("feeding-summary?child_id=1&days=30");
  expect(w.text()).toContain("Duration percentile: 50");
  expect(w.text()).toContain("200 g");
  expect(w.text()).toContain("120 mL");
  expect(w.text()).toContain("4.5/5");
  expect(w.text()).toContain("Ratings: 2");
  expect(w.text()).toContain("Not rated");
  expect(w.text()).toContain("unknown units");
  await w.get('button[aria-pressed="false"]').trigger("click");
  await flushPromises();
  expect(request).toHaveBeenLastCalledWith("feeding-summary?child_id=1&days=7");
  await w.get("input[type=date]").setValue("2026-11-29");
  await flushPromises();
  expect(request).toHaveBeenLastCalledWith(
    "feeding-summary?child_id=1&days=7&end_date=2026-11-29",
  );
  request.mockResolvedValue({
    ...summary,
    count: 0,
    breast_seconds: 0,
    volume: null,
    weight: null,
    foods: [],
  });
  await w.setProps({ childId: "2" });
  await flushPromises();
  expect(w.text()).toContain("No feedings recorded");
  request.mockRejectedValue(new Error("offline"));
  await w.setProps({ refreshKey: "error" });
  await flushPromises();
  expect(w.find("[role=alert]").exists()).toBe(true);
  request.mockResolvedValue({
    ...summary,
    volume: null,
    weight: null,
    foods: [],
    unspecified_count: 0,
  });
  await w.get("[role=alert] button").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("Not recorded");
  await w.setProps({ childId: "" });
  await flushPromises();
  expect(w.find("table").exists()).toBe(false);
});
it("uses the selected day, follows locale changes, and limits compact food rows", async () => {
  const request = vi.fn().mockResolvedValue({
    ...summary,
    foods: Array.from({ length: 7 }, (_, i) => ({
      ...foods[0],
      name: "Food " + i,
    })),
    leaders: { uses: [], rating: [], volume: [], weight: [] },
  });
  const w = mount(FeedingSummary, {
    props: { ...props, request, compact: true, day: "2026-11-30" },
  });
  wrappers.push(w);
  await flushPromises();
  expect(request).toHaveBeenCalledWith(
    "feeding-summary?child_id=1&days=1&end_date=2026-11-30",
  );
  expect(w.findAll("tbody tr")).toHaveLength(5);
  expect(w.find("input[type=date]").exists()).toBe(false);
  expect(w.text()).not.toContain("Last recorded");
  expect(w.get("a").attributes("href")).toBe("#/reports/feeding-foods");
  await w.setProps({ language: "pt-BR", day: "2026-11-29" });
  await flushPromises();
  expect(w.text()).toContain("4,5/5");
  expect(request).toHaveBeenLastCalledWith(
    "feeding-summary?child_id=1&days=1&end_date=2026-11-29",
  );
  const tied = Array.from({ length: 5 }, (_, i) => ({
    ...foods[0],
    name: "Tie " + i,
  }));
  request.mockResolvedValue({
    ...summary,
    foods: tied,
    leaders: {
      uses: tied.map((f) => f.name),
      rating: [],
      volume: [],
      weight: [],
    },
  });
  await w.setProps({ refreshKey: "ties" });
  await flushPromises();
  expect(w.text()).toContain("Tied results");
  expect(w.text()).toContain("Other tied foods: 2");
  expect(w.findAll(".feeding-leaders li")).toHaveLength(3);
});
it("places daily numbers first and gates feeding data by permission", async () => {
  const data = {
    children: [],
    records: [],
    categories: [],
    server_now: "2026-11-30T12:00:00Z",
    total: 0,
    truncated: false,
  };
  const w = shallowMount(CareOverview, {
    props: {
      data,
      childId: "1",
      language: "en",
      timeZone: "UTC",
      t,
      request: vi.fn(),
      resources: [{ kind: "feedings", can_view: true }] as any,
      canCountdowns: true,
    },
  });
  wrappers.push(w);
  expect(w.findComponent(FeedingSummary).exists()).toBe(true);
  expect(w.html().indexOf("stat-grid")).toBeLessThan(
    w.html().indexOf("countdown-workspace-stub"),
  );
  await w.setProps({
    resources: [{ kind: "feedings", can_view: false }] as any,
  });
  expect(w.findComponent(FeedingSummary).exists()).toBe(false);
});
it("groups report links by topic while preserving direct report navigation", async () => {
  const request = vi.fn().mockResolvedValue([
    { id: "feeding-amounts", label: "Feeding quantities" },
    { id: "feeding-foods", label: "Foods and preferences" },
    { id: "weight", label: "Weight" },
  ]);
  const w = mount(ReportsWorkspace, {
    props: { ...props, refreshKey: 0, request },
    global: {
      stubs: { FeedingSummary: true, PdfReports: true, DataSeriesReport: true },
    },
  });
  wrappers.push(w);
  await flushPromises();
  expect(w.findAll(".report-topic")).toHaveLength(2);
  await w.setProps({ reportId: "feeding-foods" });
  await flushPromises();
  expect(w.findComponent(FeedingSummary).exists()).toBe(true);
  expect(w.find(".report-panel").exists()).toBe(false);
  await w.setProps({ reportId: undefined });
  await flushPromises();
  expect(w.get('a[href="#/reports/feeding-amounts"]').text()).toContain(
    "Feeding quantities",
  );
  await w
    .findAll(".report-categories button")
    .find((b) => b.text() === "Feeding")!
    .trigger("click");
  expect(w.find(".report-topic-grid").exists()).toBe(false);
  expect(w.find('a[href="#/reports/weight"]').exists()).toBe(false);
});
