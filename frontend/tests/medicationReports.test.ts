import { describe, it, expect } from "vitest";
import { mount } from "@vue/test-utils";
import MedicationReport from "../app/components/charts/MedicationReport.vue";
import ValueBars from "../app/components/charts/ValueBars.vue";
import {
  medicationWindow,
  dailyAdministrations,
} from "../app/lib/medicationReports";
import type { MedicationGroup } from "../app/lib/reports";
const t = (key: string) => key;
const groups: MedicationGroup[] = [
  {
    id: "treatment:1",
    name: "A",
    treatment_id: 1,
    records: [
      {
        id: 1,
        at: "2026-01-01T08:00:00-03:00",
        dosage: "2.5",
        unit: "mg",
        scheduled_at: "2026-01-01T07:00:00-03:00",
        interval_seconds: null,
        previous_at: null,
      },
      {
        id: 2,
        at: "2026-01-01T12:00:00-03:00",
        dosage: "2.5",
        unit: "mg",
        scheduled_at: "2026-01-01T11:00:00-03:00",
        interval_seconds: 14400,
        previous_at: "2026-01-01T08:00:00-03:00",
      },
      {
        id: 3,
        at: "2026-01-15T08:00:00-03:00",
        dosage: "2.5",
        unit: "mg",
        scheduled_at: null,
        interval_seconds: 1180800,
        previous_at: "2026-01-01T12:00:00-03:00",
      },
    ],
  },
  {
    id: "standalone:B",
    name: "B",
    treatment_id: null,
    records: [
      {
        id: 4,
        at: "2026-01-15T09:00:00-03:00",
        dosage: "1",
        unit: "ml",
        scheduled_at: null,
        interval_seconds: null,
        previous_at: null,
      },
    ],
  },
];
describe("medication reports", () => {
  it("filters local dates and counts real administrations without combining medications", () => {
    expect(medicationWindow([], 7)).toEqual([]);
    expect(medicationWindow(groups, 7)[0]!.records.map((r) => r.id)).toEqual([
      3,
    ]);
    expect(medicationWindow(groups, null)[0]!.records).toHaveLength(3);
    expect(
      medicationWindow(
        [
          { ...groups[0]!, records: groups[0]!.records.slice(0, 2) },
          groups[1]!,
        ],
        7,
      ),
    ).toHaveLength(1);
    expect(dailyAdministrations(groups[0]!)).toEqual([
      { day: "2026-01-01", count: 2 },
      { day: "2026-01-15", count: 1 },
    ]);
  });
  it("shows daily bars, linked doses, interval details, selection and empty states", async () => {
    const wrapper = mount(MedicationReport, {
      props: {
        groups,
        intervals: false,
        days: null,
        language: "pt-BR",
        t,
        treatmentAccess: true,
      },
    });
    expect(wrapper.text()).toContain("2,5 mg");
    expect(wrapper.find('a[href="#/entries/treatments/1"]').exists()).toBe(
      true,
    );
    expect(wrapper.findAll(".dose-record")).toHaveLength(3);
    await wrapper.findAll(".value-row")[0]!.trigger("click");
    expect(wrapper.findAll(".dose-record")).toHaveLength(2);
    await wrapper.findAll(".value-row")[0]!.trigger("click");
    expect(wrapper.findAll(".dose-record")).toHaveLength(3);
    await wrapper.setProps({ intervals: true });
    expect(wrapper.text().replace(/\s/g, "")).toContain("4h");
    await wrapper.findAll(".value-row")[0]!.trigger("click");
    expect(wrapper.findAll(".dose-record")).toHaveLength(1);
    expect(wrapper.text()).toContain("Scheduled");
    await wrapper.findAll(".medication-tabs button")[1]!.trigger("click");
    expect(wrapper.text()).toContain("At least two administrations");
    expect(wrapper.text()).toContain("No linked treatment");
    await wrapper.setProps({ treatmentAccess: false });
    expect(wrapper.text()).toContain("not available with your permissions");
    await wrapper.setProps({ groups: [] });
    expect(wrapper.text()).toContain("No administrations recorded");
    wrapper.unmount();
  });
  it("keeps zero bars empty and supports selection", async () => {
    const wrapper = mount(ValueBars, {
      props: {
        rows: [
          { id: "a", label: "A", value: 0, display: "0" },
          { id: "b", label: "B", detail: "Details", value: 4, display: "4" },
        ],
        label: "Test",
        selected: "b",
      },
    });
    expect(
      wrapper.findAll(".value-track > span")[0]!.attributes("style"),
    ).toContain("width: 0%");
    expect(wrapper.findAll("button")[1]!.attributes("aria-pressed")).toBe(
      "true",
    );
    await wrapper.findAll("button")[0]!.trigger("click");
    expect(wrapper.emitted("select")).toEqual([["a"]]);
    await wrapper.setProps({ maximum: 10 });
    expect(
      wrapper.findAll(".value-track > span")[1]!.attributes("style"),
    ).toContain("width: 40%");
  });
});
