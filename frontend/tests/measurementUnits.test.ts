import { describe, it, expect } from "vitest";
import { mount } from "@vue/test-utils";
import { changeMeasurementUnit } from "../app/lib/measurementUnits";
import DataForm from "../app/components/workspace/DataForm.vue";

describe("measurement display units", () => {
  it("converts values without changing their physical quantity", () => {
    for (const [field, value, source, target, expected] of [
      ["weight", "4", "kg", "g", "4000"],
      ["weight", "1", "lb", "kg", "0.45359237"],
      ["height", "25.4", "cm", "in", "10"],
      ["head_circumference", "10", "in", "cm", "25.4"],
      ["temperature", "37", "C", "F", "98.6"],
      ["temperature", "98.6", "F", "K", "310.15"],
      ["temperature", "310.15", "K", "C", "37"],
    ]) {
      const values = { [field!]: value!, unit: source! };
      changeMeasurementUnit(values, target!);
      expect(values[field!]).toBe(expected);
      expect(values.unit).toBe(target);
    }
  });
  it("keeps blank, invalid and unsupported fields unchanged", () => {
    for (const values of [
      { weight: "" },
      { weight: "invalid" },
      { weight: "4", unit: "unknown" },
      { weight: "4", unit: "kg" },
    ]) {
      const original = values.weight;
      changeMeasurementUnit(values, "in");
      expect(values.weight).toBe(original);
    }
    const invalid = { weight: "invalid", unit: "kg" };
    changeMeasurementUnit(invalid, "g");
    expect(invalid.weight).toBe("invalid");
  });
  it("updates the shared form when the user changes the input unit", async () => {
    const wrapper = mount(DataForm, {
      props: {
        fields: [
          {
            name: "temperature",
            label: "Temperature",
            type: "number",
            value: "37",
            required: true,
          },
          {
            name: "unit",
            label: "Unit",
            type: "select",
            value: "C",
            required: true,
            options: [
              { value: "C", label: "°C" },
              { value: "F", label: "°F" },
              { value: "K", label: "K" },
            ],
          },
        ] as any,
        t: (key: string) => key,
        busy: false,
      },
    });
    await wrapper.find("select").setValue("F");
    expect(
      (wrapper.find('input[type="number"]').element as HTMLInputElement).value,
    ).toBe("98.6");
    await wrapper.find('input[type="number"]').setValue("100.4");
    await wrapper.find("form").trigger("submit");
    expect(wrapper.emitted("submit")?.[0]?.[0]).toMatchObject({
      temperature: "100.4",
      unit: "F",
    });
    wrapper.unmount();
  });
});

import { vi } from "vitest";
import { flushPromises } from "@vue/test-utils";
import RecordEditor from "../app/components/workspace/RecordEditor.vue";
it("keeps transport unit metadata out of the record detail", async () => {
  const wrapper = mount(RecordEditor, {
    props: {
      kind: "temperature",
      id: "1",
      query: new URLSearchParams(),
      request: vi.fn(async () => ({
        id: 1,
        kind: "temperature",
        label: "Temperature",
        can_change: true,
        can_delete: true,
        fields: [
          {
            name: "temperature",
            label: "Temperature",
            type: "number",
            value: "98.6",
            unit: "°F",
          },
          {
            name: "unit",
            label: "Stored metadata",
            type: "hidden",
            value: "F",
          },
        ],
      })) as any,
      t: (key: string) => key,
      resources: [],
      language: "en",
    },
  });
  await flushPromises();
  expect(wrapper.text()).toContain("98.6");
  expect(wrapper.text()).toContain("°F");
  expect(wrapper.text()).not.toContain("Stored metadata");
  wrapper.unmount();
});
