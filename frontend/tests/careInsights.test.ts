import { expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import CareInsights from "../app/components/workspace/CareInsights.vue";
import CareInsightSections from "../app/components/workspace/CareInsightSections.vue";
const sections = [
  {
    kind: "weight",
    title: "Weight",
    paragraphs: ["Increase: 1 kg", "<script>test</script>"],
  },
];
const props = {
  childId: "1",
  day: "2026-12-04",
  language: "en",
  refreshKey: "now",
  t: (s: string) => s,
};
it("renders server text safely and supports empty sections", () => {
  const w = mount(CareInsightSections, { props: { sections } });
  expect(w.text()).toContain("Increase: 1 kg");
  expect(w.find("script").exists()).toBe(false);
  expect(w.html()).toContain("&lt;script&gt;");
  w.unmount();
  const empty = mount(CareInsightSections, { props: { sections: [] } });
  expect(empty.find("section").exists()).toBe(false);
  empty.unmount();
});
it("loads the selected child/date, refreshes and retries errors", async () => {
  const request = vi.fn().mockResolvedValue({ sections });
  const w = mount(CareInsights, { props: { ...props, request } });
  expect(w.text()).toContain("Loading");
  await flushPromises();
  expect(request).toHaveBeenCalledWith(
    "care-insights?child_id=1&end_date=2026-12-04",
  );
  expect(w.text()).toContain("Increase");
  request.mockRejectedValueOnce(new Error("offline"));
  await w.setProps({
    childId: "2",
    day: "2026-12-03",
    language: "pt-br",
    refreshKey: "next",
  });
  await flushPromises();
  expect(w.find('[role="alert"]').exists()).toBe(true);
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("Increase");
  await w.setProps({ childId: "" });
  await flushPromises();
  expect(w.find("section").exists()).toBe(false);
  w.unmount();
});

it("shows the shared analysis in growth reports even without chart points", async () => {
  const { default: ReportsWorkspace } =
    await import("../app/components/workspace/ReportsWorkspace.vue");
  const request = vi.fn(async (path: string) =>
    path === "reports"
      ? [{ id: "weight", label: "Weight" }]
      : path.startsWith("pdf-reports")
        ? { enabled: false, reports: [], languages: [], today: "2026-12-04" }
        : { data: [], layout: {}, insights: sections },
  );
  const w = mount(ReportsWorkspace, {
    props: {
      request: request as any,
      childId: "1",
      reportId: "weight",
      language: "en",
      refreshKey: 1,
      t: props.t,
    },
  });
  await flushPromises();
  expect(w.text()).toContain("Increase: 1 kg");
  await w.setProps({ childId: "" });
  await flushPromises();
  expect(w.text()).not.toContain("Increase: 1 kg");
  w.unmount();
});

it("renders infographic metrics, WHO band and personal history accessibly", () => {
  const comparison = {
    title: "WHO · P3–P97",
    status: "within",
    label: "Within reference",
    lower: "P3 · 3 kg",
    upper: "P97 · 7 kg",
    position: 50,
    description: "Descriptive, not a diagnosis",
    source_label: "WHO",
    source_url: "https://www.who.int/tools/child-growth-standards",
  };
  const enhanced = {
    ...sections[0],
    metrics: [
      { label: "Latest measurement", value: "5 kg", detail: "04/12/2026" },
      { label: "Increase", value: "1 kg", detail: "30 days" },
    ],
    comparison,
    details_label: "Details",
  };
  const w = mount(CareInsightSections, {
    props: {
      sections: [
        enhanced,
        {
          ...enhanced,
          kind: "feeding",
          comparison: { ...comparison, status: "history", source_url: "" },
        },
        {
          ...enhanced,
          kind: "height",
          metrics: [],
          comparison: { ...comparison, status: "unavailable", position: null },
        },
      ],
    },
  });
  expect(w.findAll("dl")).toHaveLength(2);
  expect(w.get("dd").text()).toBe("5 kg");
  expect(w.findAll(".insight-gauge")).toHaveLength(2);
  expect(w.get(".insight-gauge").attributes("aria-hidden")).toBe("true");
  expect(w.get(".insight-marker").attributes("style")).toContain("left: 50%");
  expect(w.findAll("details")).toHaveLength(2);
  expect(w.get("summary").text()).toBe("Details");
  expect(w.get("a").attributes("rel")).toContain("noopener");
  expect(w.text()).toContain("P97 · 7 kg");
  expect(w.text()).toContain("Descriptive, not a diagnosis");
  w.unmount();
});

it("renders a weekly filtered duration band without interpreting it as WHO", () => {
  const w = mount(CareInsightSections, {
    props: {
      sections: [
        {
          kind: "feeding",
          title: "Breastfeeding",
          paragraphs: ["Duration percentile: 41.7"],
          metrics: [
            {
              label: "Median · previous 7 days",
              value: "10.5 min",
              detail: "Latest excluded",
            },
            {
              label: "Central 50%",
              value: "9.2–11.8 min",
              detail: "6 previous sessions",
            },
          ],
          comparison: {
            title: "Previous 7 days · personal history",
            status: "history-band",
            label: "Within the central range",
            lower: "Q1 · 9.2 min",
            upper: "Q3 · 11.8 min",
            position: 35,
            description: "6 sessions used; 2 outlier durations excluded",
            source_label: "NIST",
            source_url:
              "https://www.itl.nist.gov/div898/handbook/eda/section3/boxplot.htm",
          },
          details_label: "Details",
        },
      ],
    },
  });
  expect(w.get('[data-status="history-band"]').text()).toContain(
    "2 outlier durations excluded",
  );
  expect(w.text()).toContain("10.5 min");
  expect(w.get(".insight-marker").attributes("style")).toContain("left: 35%");
  expect(w.get("a").attributes("href")).toContain("nist.gov");
  w.unmount();
});

it("renders BMI with both source measurements alongside the other care cards", () => {
  const bmi = {
    kind: "bmi",
    title: "Estimated BMI",
    paragraphs: ["BMI = kg / m²", "Pairing is not a WHO recommendation"],
    metrics: [
      { label: "Estimated BMI", value: "16.00 kg/m²", detail: "25/11/2026" },
      { label: "Weight used", value: "4 kg", detail: "20/11/2026" },
      { label: "Length/height used", value: "50 cm", detail: "25/11/2026" },
    ],
    details_label: "How to read these numbers",
  };
  const w = mount(CareInsightSections, {
    props: {
      sections: [
        ...sections,
        { ...sections[0], kind: "height" },
        { ...sections[0], kind: "feeding" },
        bmi,
      ],
    },
  });
  expect(w.findAll("section")).toHaveLength(4);
  expect(w.text()).toContain("16.00 kg/m²");
  expect(w.text()).toContain("Weight used");
  expect(w.text()).toContain("25/11/2026");
  expect(w.findAll("details")).toHaveLength(1);
  w.unmount();
});
