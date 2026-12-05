import { afterEach, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import MilestoneSummary from "../app/components/workspace/MilestoneSummary.vue";
import { reportGroup } from "../app/lib/reports";
import { reportCsv } from "../app/lib/reportExport";
const wrappers: any[] = [];
afterEach(() => wrappers.splice(0).forEach((w) => w.unmount()));
const props = {
  childId: "7",
  day: "2026-11-30",
  refreshKey: "one",
  language: "en",
  timeZone: "UTC",
  t: (key: string) => key,
};
it("shows pending and overdue, hides achievements and follows context", async () => {
  const request = vi.fn().mockResolvedValue({
    items: [
      {
        code: "one",
        text: "Lift head",
        source: "Brazil",
        expected_on: "2026-11-29",
        status: "overdue",
      },
      {
        code: "two",
        text: "Roll over",
        source: "WHO",
        expected_on: "2026-12-30",
        status: "expected",
      },
      { code: "three", text: "Already seen", status: "achieved" },
    ],
  });
  const w = mount(MilestoneSummary, { props: { ...props, request } });
  wrappers.push(w);
  await flushPromises();
  expect(w.findAll("li")).toHaveLength(2);
  expect(w.get("li.overdue").text()).toContain("Lift head");
  expect(w.text()).not.toContain("Already seen");
  expect(w.get('a[href="#/reports/milestones-achieved"]').exists()).toBe(true);
  await w.get("button").trigger("click");
  expect(w.get("button").attributes("aria-expanded")).toBe("false");
  request.mockResolvedValue({ items: [] });
  await w.setProps({ childId: "8", day: "2026-12-01" });
  await flushPromises();
  expect(request).toHaveBeenLastCalledWith(
    "milestones?child_id=8&day=2026-12-01",
  );
  expect(w.text()).toContain("No pending milestones");
  await w.setProps({ childId: "" });
  await flushPromises();
  expect(w.text()).toContain("Select a child");
  request.mockRejectedValue(new Error("offline"));
  await w.setProps({ childId: "8" });
  await flushPromises();
  expect(w.find('[role="alert"]').exists()).toBe(true);
  request.mockResolvedValue({ items: [] });
  await w.findAll("button").at(-1)!.trigger("click");
  await flushPromises();
  expect(w.find('[role="alert"]').exists()).toBe(false);
});
it("groups milestone reports and preserves date/source in exports", () => {
  expect(reportGroup("milestones-achieved").id).toBe("milestones");
  const csv = reportCsv(
    {
      data: [
        {
          name: "Achieved milestones",
          x: ["2026-11-30"],
          y: [1],
          text: ["Lift head. Source: Brazil."],
        },
      ],
      layout: {},
    },
    "en",
    props.t,
  );
  expect(csv).toContain("Brazil");
  expect(csv).toContain("2026");
});
import MilestoneReport from "../app/components/charts/MilestoneReport.vue";
it("renders achievement history with inclusive date filters and no synthetic statistics", async () => {
  const base = {
    text: "Lift head",
    source: "Brazil",
    expected_on: "2026-02-01",
    detail: "Brazil",
  };
  const w = mount(MilestoneReport, {
    props: {
      records: [
        { ...base, code: "old", day: "2026-01-01" },
        { ...base, code: "edge", day: "2026-11-24" },
        { ...base, code: "now", day: "2026-11-30" },
      ],
      days: 7,
      language: "en",
      t: props.t,
    },
  });
  wrappers.push(w);
  expect(w.findAll("li")).toHaveLength(2);
  expect(w.text()).toContain("Brazil");
  expect(w.text()).not.toContain("Median");
  await w.setProps({ days: null });
  expect(w.findAll("li")).toHaveLength(3);
  await w.setProps({ records: [] });
  expect(w.text()).toContain("No achieved milestones in this period.");
});
import ReportsWorkspace from "../app/components/workspace/ReportsWorkspace.vue";
it("routes the report to the dedicated achievement presentation", async () => {
  const request = vi.fn(async (path: string) =>
    path === "reports"
      ? [{ id: "milestones-achieved", label: "Achieved milestones" }]
      : { data: [], layout: {}, milestones: [] },
  );
  const w = mount(ReportsWorkspace, {
    props: {
      request,
      t: props.t,
      childId: "7",
      reportId: "milestones-achieved",
      language: "en",
      refreshKey: 1,
    },
    global: { stubs: { PdfReports: true } },
  });
  wrappers.push(w);
  await flushPromises();
  expect(w.findComponent(MilestoneReport).exists()).toBe(true);
  expect(w.text()).toContain("No achieved milestones in this period.");
});
