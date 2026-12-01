import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { reactive } from "vue";
import {
  reportGroup,
  reportRows,
  plainLabel,
  formatReportValue,
  reportLayout,
  periodOptions,
  reportTraces,
} from "../app/lib/reports";
import DataSeriesReport from "../app/components/charts/DataSeriesReport.vue";
import ReportsWorkspace from "../app/components/workspace/ReportsWorkspace.vue";
import ReportChart from "../app/components/charts/ReportChart.vue";
const plotly = vi.hoisted(() => ({
  react: vi.fn(),
  newPlot: vi.fn(),
  register: vi.fn(),
  purge: vi.fn(),
  relayout: vi.fn(),
  downloadImage: vi.fn(),
  Plots: { resize: vi.fn() },
}));
vi.mock("plotly.js-locales", () => ({
  default: { "pt-br": { name: "pt-BR" } },
}));
vi.mock("plotly.js-cartesian-dist-min", () => ({ default: plotly }));
const t = (key: string) => key;
const figure = {
  data: [
    {
      type: "scatter",
      name: "Weight",
      x: ["2026-01-01", "2026-01-05"],
      y: [3, 4],
    },
  ],
  layout: {
    title: { text: "<b>Growth</b>" },
    xaxis: { title: "Date", rangeselector: {} },
    yaxis: { title: { text: "Weight", font: { color: "white" } } },
  },
};
const colors = {
  foreground: "black",
  background: "white",
  muted: "gray",
  border: "silver",
  primary: "green",
  series: ["blue"],
};
beforeEach(() => {
  vi.clearAllMocks();
  plotly.react.mockResolvedValue(undefined);
  plotly.downloadImage.mockResolvedValue(undefined);
});

describe("report presentation", () => {
  it("groups reports and formats values with the selected locale", () => {
    expect(reportGroup("weight-girl").id).toBe("growth");
    expect(plainLabel("<b>Growth</b>  chart")).toBe("Growth chart");
    expect(plainLabel(null)).toBe("");
    expect(formatReportValue(12.5, "pt-BR")).toBe("12,5");
    expect(formatReportValue("2026-01-01", "en")).toContain("2026");
    expect(formatReportValue("2026-01-01T12:30:00", "pt-BR")).toContain(
      "12:30",
    );
    expect(formatReportValue("2026-99-99", "en")).toBe("2026-99-99");
    expect(formatReportValue("hello", "en")).toBe("hello");
    expect(periodOptions(t).map((p) => p.days)).toEqual([7, 30, 90, null]);
    expect(reportLayout(figure, colors, true, null).xaxis.tickformat).toBe(
      "%x",
    );
    expect(reportLayout(figure, colors, false, null).xaxis.nticks).toBe(7);
  });
  it("modernizes traces without changing observations or transparency", () => {
    const data = reportTraces(
      {
        data: [
          { type: "scatter", y: [1, 2], line: { color: "red" } },
          {
            type: "bar",
            marker: { color: ["red", "blue", "rgba(255, 255, 255, 0)"] },
          },
        ],
        layout: {},
      },
      colors,
      [0],
    );
    expect(data[0].y).toEqual([1, 2]);
    expect(data[0].line).toMatchObject({
      shape: "linear",
      width: 2.5,
      color: "green",
    });
    expect(data[0].visible).toBe("legendonly");
    expect(data[1].marker.color).toEqual([
      "green",
      "blue",
      "rgba(255, 255, 255, 0)",
    ]);
  });
  it("provides data rows for lines, box distributions and hidden pattern series", () => {
    expect(reportRows(figure)).toHaveLength(2);
    const rows = reportRows({
      data: [
        { y: [3], text: ["<b>3 hours</b>"] },
        { x: ["x"], y: [2], hovertext: ["details"], showlegend: false },
        {},
      ],
      layout: {},
    });
    expect(rows[0]).toMatchObject({ x: "", y: 3, detail: "3 hours" });
    expect(rows[1]?.detail).toBe("details");
  });
  it("adapts themes, multiple axes, periods and mobile without mutating source data", () => {
    const source = reactive(figure);
    const result = reportLayout(source, colors, false, 7);
    expect(result.paper_bgcolor).toBe("white");
    expect(result.xaxis.rangeselector).toBeUndefined();
    expect(result.xaxis.range).toEqual([
      "2025-12-31T12:00:00.000Z",
      "2026-01-06T00:00:00.000Z",
    ]);
    expect(source.layout.xaxis.rangeselector).toEqual({});
    expect(result.title).toBeUndefined();
    const pattern = reportLayout(
      {
        data: [],
        layout: {
          bargap: 0,
          xaxis: { type: "linear", tickangle: -65 },
          yaxis2: {
            tickvals: Array.from({ length: 48 }, (_, i) => i),
            ticktext: Array(48).fill("time"),
          },
        },
      },
      colors,
      true,
      7,
    );
    expect(pattern.margin).toMatchObject({ l: 48, r: 62 });
    expect(pattern.yaxis2.tickvals).toHaveLength(12);
    expect(pattern.xaxis.tickangle).toBe(-30);
    expect(
      reportLayout({ data: [], layout: { xaxis: {} } }, colors, false, 7).xaxis
        .range,
    ).toBeUndefined();
    expect(
      reportLayout(figure, colors, false, null).xaxis.range,
    ).toBeUndefined();
  });
});

describe("growth reference presentation", () => {
  it("distinguishes measured growth from percentile reference curves", () => {
    const palette = { ...colors, series: ["orange", "purple", "blue", "pink"] };
    const traces = reportTraces(
      {
        data: ["Weight", "P3", "P15", "P50", "P85", "P97"].map((name) => ({
          name,
          type: "scatter",
          x: ["2026-01-01"],
          y: [3],
        })),
        layout: {},
      },
      palette,
      [],
    );
    expect(traces[0].line.width).toBe(2.5);
    expect(traces[1].line).toMatchObject({
      width: 1.5,
      dash: "dot",
      color: "pink",
    });
    expect(traces[2].line.color).toBe("orange");
    expect(traces[3].line.color).toBe("purple");
  });
});

describe("reports workspace", () => {
  const catalog = [
    { id: "weight", label: "Weight" },
    { id: "sleep-totals", label: "Sleep totals" },
  ];
  function render(
    extra = {},
    request = vi.fn(async (path: string) =>
      path === "reports" ? catalog : figure,
    ),
  ) {
    return mount(ReportsWorkspace, {
      props: {
        request: request as any,
        t,
        childId: "1",
        language: "en",
        refreshKey: 0,
        ...extra,
      },
      global: { stubs: { DataSeriesReport: true, PdfReports: true } },
    });
  }
  it("switches WHO references, occurrence grouping and explains incomplete measurements", async () => {
    const definitions = [
      ...catalog,
      { id: "feeding-amounts", label: "Feeding" },
      { id: "bmi", label: "BMI" },
    ];
    const request = vi.fn(async (path: string) =>
      path === "reports"
        ? definitions
        : {
            ...figure,
            unconverted: [{ date: "2026-01-01", value: 3500, unit: "Unknown" }],
          },
    );
    const wrapper = render({ reportId: "weight" }, request);
    await flushPromises();
    const button = (label: string) =>
      wrapper.findAll("button").find((b) => b.text() === label)!;
    for (const [label, value] of [
      ["Off", "off"],
      ["Use child profile", "auto"],
      ["Off", "off"],
    ]) {
      await button(label!).trigger("click");
      await flushPromises();
      expect(button(label!).attributes("aria-pressed")).toBe("true");
      expect(request).toHaveBeenLastCalledWith(
        `reports/weight?child_id=1&reference=${value}&grouping=type`,
      );
    }
    expect(wrapper.text()).toContain("These measurements need a known unit");
    expect(wrapper.text()).toContain("Unknown");
    await wrapper.setProps({ reportId: "feeding-amounts" });
    await flushPromises();
    await button("By occurrence").trigger("click");
    await flushPromises();
    expect(request).toHaveBeenLastCalledWith(
      "reports/feeding-amounts?child_id=1&reference=off&grouping=occurrence",
    );
    await button("By type").trigger("click");
    await flushPromises();
    expect(request).toHaveBeenLastCalledWith(
      "reports/feeding-amounts?child_id=1&reference=off&grouping=type",
    );
    await wrapper.setProps({ reportId: "bmi" });
    await flushPromises();
    expect(wrapper.text()).toContain(
      "Calculated from weight and height measured up to five days apart",
    );
    expect(wrapper.text()).toContain("WHO reference curves");
    await button("Use child profile").trigger("click");
    await flushPromises();
    expect(request).toHaveBeenLastCalledWith(
      "reports/bmi?child_id=1&reference=auto&grouping=type",
    );
    wrapper.unmount();
  });
  it("uses the child profile and explains missing references", async () => {
    for (const sex of ["girl", "boy", ""]) {
      const request = vi.fn(async (path: string) =>
        path === "reports"
          ? catalog
          : { ...figure, reference_sex: sex, reference_missing: !sex },
      );
      const wrapper = render({ reportId: "weight" }, request);
      await flushPromises();
      expect(request).toHaveBeenLastCalledWith(
        "reports/weight?child_id=1&reference=auto&grouping=type",
      );
      if (sex)
        expect(wrapper.text()).toContain(
          sex === "girl" ? "WHO reference: girls" : "WHO reference: boys",
        );
      else {
        expect(wrapper.text()).toContain(
          "Choose boy or girl in the child profile",
        );
        expect(
          wrapper
            .findAll("a")
            .find((a) => a.text() === "Edit child profile")!
            .attributes("href"),
        ).toBe("#/entries/children/1?edit=true");
      }
      wrapper.unmount();
    }
  });
  it("navigates topics and reports, renders table and changes period", async () => {
    const wrapper = render({ reportId: "weight" });
    await flushPromises();
    expect(wrapper.text()).toContain("Growth");
    expect(wrapper.findComponent(DataSeriesReport).props("days")).toBe(30);
    const button = (text: string) =>
      wrapper.findAll("button").find((b) => b.text() === text)!;
    await button("7 days").trigger("click");
    expect(wrapper.findComponent(DataSeriesReport).props("days")).toBe(7);
    await button("View data table").trigger("click");
    expect(wrapper.findAll("tbody tr")).toHaveLength(2);
    await button("Hide data table").trigger("click");
    expect(wrapper.find("table").exists()).toBe(false);
    await button("Sleep").trigger("click");
    expect(wrapper.find('a[href="#/reports/sleep-totals"]').exists()).toBe(
      true,
    );
    await button("All reports").trigger("click");
    expect(wrapper.findAll(".report-picker a")).toHaveLength(2);
    await wrapper.setProps({ childId: "" });
    await flushPromises();
    expect(wrapper.text()).toContain("Select a child");
    wrapper.unmount();
  });
  it("handles absent selection, empty catalog and no observations", async () => {
    const wrapper = render();
    await flushPromises();
    expect(wrapper.text()).toContain("Choose a report");
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "All reports")!
      .trigger("click");
    wrapper.unmount();
    const empty = render({}, vi.fn(async () => []) as any);
    await flushPromises();
    expect(empty.text()).toContain("No reports");
    empty.unmount();
    const noData = render(
      { reportId: "weight" },
      vi.fn(async (path) =>
        path === "reports" ? catalog : { data: [], layout: {} },
      ) as any,
    );
    await flushPromises();
    expect(noData.text()).toContain("not enough data");
    noData.unmount();
  });
  it("retries catalog and chart failures and reloads when language or child changes", async () => {
    const request = vi
      .fn()
      .mockRejectedValueOnce(new Error())
      .mockResolvedValueOnce(catalog)
      .mockRejectedValueOnce(new Error())
      .mockResolvedValue(figure);
    const wrapper = render({ reportId: "weight" }, request);
    await flushPromises();
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Retry")!
      .trigger("click");
    await flushPromises();
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Retry")!
      .trigger("click");
    await flushPromises();
    expect(wrapper.findComponent(DataSeriesReport).exists()).toBe(true);
    await wrapper.setProps({ childId: "2" });
    await flushPromises();
    expect(request).toHaveBeenLastCalledWith(
      "reports/weight?child_id=2&reference=auto&grouping=type",
    );
    wrapper.unmount();
  });
});

describe("chart lifecycle", () => {
  function render(language = "en") {
    return mount(ReportChart, { props: { figure, language, days: 30, t } });
  }
  it("renders, responds to theme and period, downloads, resets and cleans up", async () => {
    const wrapper = render();
    await flushPromises();
    expect(plotly.react).toHaveBeenCalled();
    await wrapper.setProps({ days: 7 });
    await flushPromises();
    document.documentElement.dataset.theme = "dark";
    await new Promise((resolve) => setTimeout(resolve, 0));
    await flushPromises();
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Reset zoom")!
      .trigger("click");
    expect(plotly.react).toHaveBeenCalled();
    const series = wrapper
      .findAll("button")
      .find((b) => b.text() === "Weight")!;
    await series.trigger("click");
    await flushPromises();
    expect(series.attributes("aria-pressed")).toBe("false");
    await series.trigger("click");
    await flushPromises();
    expect(series.attributes("aria-pressed")).toBe("true");
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Download chart")!
      .trigger("click");
    await flushPromises();
    expect(plotly.downloadImage).toHaveBeenCalled();
    expect(plotly.newPlot.mock.calls[0]![2]).toMatchObject({
      showlegend: true,
      title: figure.layout.title,
    });
    wrapper.unmount();
    expect(plotly.purge).toHaveBeenCalled();
  });
  it("registers the selected locale and reports render and download errors", async () => {
    const wrapper = render("pt-BR");
    await flushPromises();
    await flushPromises();
    expect(plotly.register).toHaveBeenCalled();
    plotly.downloadImage.mockRejectedValueOnce(new Error());
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Download chart")!
      .trigger("click");
    await flushPromises();
    expect(wrapper.find('[role="alert"]').exists()).toBe(true);
    plotly.react.mockRejectedValueOnce(new Error());
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Retry")!
      .trigger("click");
    await flushPromises();
    expect(wrapper.find('[role="alert"]').exists()).toBe(true);
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Retry")!
      .trigger("click");
    await flushPromises();
    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
    wrapper.unmount();
  });
  it("ignores async work after disposal", async () => {
    const wrapper = render();
    wrapper.unmount();
    await flushPromises();
    expect(plotly.react).not.toHaveBeenCalled();
  });
});

import WorkspaceSidebar from "../app/components/workspace/WorkspaceSidebar.vue";
import WorkspaceShell from "../app/components/workspace/WorkspaceShell.vue";
describe("report navigation integration", () => {
  const workspace = {
    groups: [{ id: "reports", label: "Reports" }],
    resources: [{ kind: "children", group: "children", can_view: true }],
    can_administer: false,
  };
  it("shows the sidebar entry only when children can be viewed", async () => {
    const wrapper = mount(WorkspaceSidebar, {
      props: {
        workspace: workspace as any,
        active: "reports",
        username: "test",
        sandbox: true,
        open: false,
        busy: false,
        t,
      },
    });
    expect(
      wrapper.find('[data-nav="reports"]').attributes("aria-current"),
    ).toBe("page");
    await wrapper.setProps({
      workspace: { ...workspace, resources: [] } as any,
    });
    expect(wrapper.find('[data-nav="reports"]').exists()).toBe(false);
    wrapper.unmount();
  });
  it("opens the selected report within the workspace shell", async () => {
    const wrapper = mount(WorkspaceShell, {
      props: {
        session: {
          username: "test",
          language: "en",
          time_zone: "UTC",
          messages: {},
          csrf_token: "",
          sandbox: true,
        },
        data: { children: [{ id: 1, name: "Baby" }] } as any,
        request: vi.fn(async () => workspace) as any,
        t,
        busy: false,
        route: { parts: ["reports", "weight"], query: new URLSearchParams() },
      },
      global: { stubs: { ReportsWorkspace: true, ChildSelector: true } },
    });
    await flushPromises();
    expect(wrapper.findComponent(ReportsWorkspace).props("reportId")).toBe(
      "weight",
    );
    expect(wrapper.findComponent(ReportsWorkspace).props("childId")).toBe("1");
    wrapper.unmount();
  });
});

describe("preview backend configuration", () => {
  it("uses the explicitly configured development API origin", async () => {
    vi.resetModules();
    vi.stubGlobal("defineNuxtConfig", (value: unknown) => value);
    vi.stubEnv("BABYBUDDY_API_ORIGIN", "http://127.0.0.1:8002");
    try {
      const config = (await import("../nuxt.config")).default;
      expect(config.routeRules["/api/**"].proxy).toBe(
        "http://127.0.0.1:8002/api/**",
      );
      expect(config.routeRules["/media/**"].proxy).toBe(
        "http://127.0.0.1:8002/media/**",
      );
    } finally {
      vi.unstubAllEnvs();
      vi.unstubAllGlobals();
    }
  });
});

it("groups incident and custom activity reports with their own icons", () => {
  expect(reportGroup("incidents-daily").icon).toBe("incidents");
  expect(reportGroup("custom-activities-count").icon).toBe("custom-activities");
  expect(reportGroup("custom-activities-duration").id).toBe(
    "custom-activities",
  );
});
