import { describe, it, expect } from "vitest";
import { mount } from "@vue/test-utils";
import {
  reportData,
  summarizeReadings,
  durationScale,
  growthGeometry,
} from "../app/lib/reportData";
import DataSeriesReport from "../app/components/charts/DataSeriesReport.vue";
import PatternReport from "../app/components/charts/PatternReport.vue";
const t = (key: string) => key;
const figure = {
  data: [
    {
      name: "Weight",
      x: ["2026-01-01", "2026-01-15"],
      y: [3, 4],
      text: ["First", "Latest"],
    },
    { name: "P50", x: ["2026-01-01", "2026-01-15"], y: [3.5, 4.5] },
  ],
  layout: { yaxis: { title: { text: "Weight (kg)" } } },
};
describe("new report data visualizations", () => {
  it("filters readings, sanitizes labels, preserves zero and computes summaries", () => {
    expect(reportData(figure, 7)[0]!.readings.map((row) => row.value)).toEqual([
      4,
    ]);
    expect(
      reportData(
        {
          data: [
            {
              y: [null, NaN, 0, Infinity],
              hovertext: [null, null, "<b>Zero</b>"],
            },
            {},
          ],
          layout: {},
        },
        null,
      )[0]!.readings[0],
    ).toMatchObject({ value: 0, at: "", detail: "Zero" });
    expect(
      reportData(
        {
          data: [{ y: [2], yaxis: "y2" }],
          layout: { yaxis2: { title: "Count" } },
        },
        null,
      )[0]!.unit,
    ).toBe("Count");
    expect(summarizeReadings(reportData(figure, null)[0]!.readings)).toEqual({
      count: 2,
      min: 3,
      max: 4,
      median: 3.5,
    });
    expect(summarizeReadings(reportData(figure, 7)[0]!.readings).median).toBe(
      4,
    );
    expect(summarizeReadings([]).count).toBe(0);
    expect(durationScale("weight")).toBe(0);
    expect(durationScale("feeding-duration")).toBe(60000);
    expect(durationScale("sleep-totals")).toBe(3600000);
    expect(durationScale("diaper-lifetimes")).toBe(3600000);
    expect(durationScale("feeding-intervals")).toBe(3600000);
    expect(durationScale("feeding-duration", true)).toBe(0);
  });
  it("positions actual growth dates and handles single points and invalid dates", () => {
    const geometry = growthGeometry(reportData(figure, null))!;
    expect(geometry.lines[0]!.points[0]!.x).toBe(72);
    expect(geometry.lines[0]!.points[1]!.x).toBe(556);
    expect(geometry.lines[0]!.points[0]!.y).toBeGreaterThan(
      geometry.lines[0]!.points[1]!.y,
    );
    expect(
      growthGeometry(
        reportData(
          { data: [{ x: ["2026-01-01T12:00:00"], y: [0] }], layout: {} },
          null,
        ),
      )!.lines[0]!.points[0]!.x,
    ).toBe(320);
    expect(
      growthGeometry(
        reportData({ data: [{ x: ["bad"], y: [1] }], layout: {} }, null),
      ),
    ).toBeNull();
  });
  it("renders selectable growth points, references, summaries and switches series", async () => {
    const wrapper = mount(DataSeriesReport, {
      props: { figure, reportId: "weight", days: null, language: "pt-BR", t },
    });
    expect(wrapper.findAll("circle")).toHaveLength(2);
    await wrapper.find("circle").trigger("click");
    expect(wrapper.find('[role="status"]').text()).toContain("3");
    await wrapper.find("circle").trigger("focus");
    await wrapper.find("circle").trigger("keydown", { key: "Enter" });
    await wrapper.find("circle").trigger("keydown", { key: " " });
    expect(wrapper.text()).toContain("WHO reference percentiles");
    await wrapper.setProps({
      figure: {
        ...figure,
        data: [...figure.data, { name: "Manual", x: ["2026-01-01"], y: [5] }],
      },
    });
    await wrapper.findAll(".data-tabs button")[1]!.trigger("click");
    expect(wrapper.findAll("circle")).toHaveLength(1);
    await wrapper.setProps({ figure: { data: [], layout: {} } });
    expect(wrapper.text()).toContain("not enough data");
  });
  it("shows duration bars with exact values, expansion, selection and count axes", async () => {
    const bars = {
      data: [
        {
          name: "Interval",
          x: Array.from(
            { length: 8 },
            (_, i) => `2026-01-${String(i + 1).padStart(2, "0")}`,
          ),
          y: Array(8).fill(2),
          text: Array(8).fill("08:00 → 10:00"),
        },
        { name: "Count", y: [1], yaxis: "y2" },
      ],
      layout: { yaxis: { title: "Hours" }, yaxis2: { title: "Count" } },
    };
    const wrapper = mount(DataSeriesReport, {
      props: {
        figure: bars,
        reportId: "feeding-intervals",
        days: null,
        language: "pt-BR",
        t,
      },
    });
    expect(wrapper.findAll(".value-row")).toHaveLength(7);
    await wrapper.find(".data-expand").trigger("click");
    expect(wrapper.findAll(".value-row")).toHaveLength(8);
    await wrapper.find(".value-row").trigger("click");
    expect(wrapper.find('[role="status"]').text()).toContain("08:00 → 10:00");
    await wrapper.find(".data-expand").trigger("click");
    expect(wrapper.findAll(".value-row")).toHaveLength(7);
    await wrapper.findAll(".data-tabs button")[1]!.trigger("click");
    expect(wrapper.text()).toContain("Recorded observation");
    await wrapper.setProps({ reportId: "feeding-amounts" });
    expect(wrapper.text()).toContain("Compare the recorded values");
  });
  it("renders actual time blocks per day, filters periods and supports focus or click", async () => {
    const block = {
      id: 1,
      label: "Bottle",
      href: "#/entries/feedings/1",
      day: "2026-01-01",
      start: "2026-01-01T08:00:00-03:00",
      end: "2026-01-01T09:00:00-03:00",
      start_minute: 480,
      end_minute: 540,
      duration_seconds: 3600,
    };
    const wrapper = mount(PatternReport, {
      props: {
        blocks: [block, { ...block, id: 2, day: "2026-01-15" }],
        days: null,
        language: "pt-BR",
        t,
      },
    });
    expect(wrapper.findAll(".pattern-row")).toHaveLength(2);
    await wrapper.find(".pattern-track button").trigger("focus");
    expect(wrapper.find('[role="status"]').exists()).toBe(true);
    await wrapper.find(".pattern-track button").trigger("click");
    await wrapper.find(".pattern-day").trigger("click");
    await wrapper.find(".day-details button").trigger("click");
    expect(wrapper.find(".pattern-detail a").attributes("href")).toBe(
      "#/entries/feedings/1",
    );
    await wrapper.find(".pattern-day").trigger("click");
    await wrapper.setProps({ days: 7 });
    expect(wrapper.findAll(".pattern-row")).toHaveLength(1);
    await wrapper.setProps({ blocks: [] });
    expect(wrapper.text()).toContain("not enough data");
  });
});

describe("repeated daily series", () => {
  it("combines daily totals with the same unit and keeps undated observations distinct", () => {
    const result = reportData(
      {
        data: [
          { name: "Amount", x: ["2026-01-01"], y: [10], text: ["First"] },
          {
            name: "Amount",
            x: ["2026-01-01", "2026-01-02"],
            y: [20, 5],
            text: ["Second", "Third"],
          },
          { name: "Amount", y: [2] },
        ],
        layout: {},
      },
      null,
    );
    expect(result).toHaveLength(1);
    expect(result[0]!.readings.map((row) => row.value)).toEqual([30, 5, 2]);
    expect(result[0]!.readings[0]!.detail).toBe("First · Second");
  });
});

it("formats custom activity durations as time rather than counts", () => {
  expect(durationScale("custom-activities-duration")).toBe(60000);
  expect(durationScale("custom-activities-count")).toBe(0);
});

it("identifies a single activity series and renders its duration", () => {
  const wrapper = mount(DataSeriesReport, {
    props: {
      figure: {
        data: [{ name: "Ball · Movement", x: ["2026-11-30"], y: [2] }],
        layout: { yaxis: { title: { text: "Minutes" } } },
      },
      reportId: "custom-activities-duration",
      days: null,
      language: "en",
      t,
    },
  });
  expect(wrapper.get("h3").text()).toBe("Ball · Movement");
  expect(wrapper.text()).toContain("2m");
  wrapper.unmount();
});
