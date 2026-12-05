import { describe, it, expect, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { breastFields, breastValues } from "../app/lib/breastSide";
import RecordEditor from "../app/components/workspace/RecordEditor.vue";
import { ApiError } from "../app/lib/workspace";
import DataForm from "../app/components/workspace/DataForm.vue";
import BreastfeedingSummary from "../app/components/workspace/BreastfeedingSummary.vue";
import type { FormField } from "../app/lib/workspace";
const field = (name: string, value = "", options: any[] = []): FormField => ({
  name,
  value,
  options,
  label: name,
  type: options.length ? "radio" : "number",
  required: false,
  disabled: false,
  help: "",
  file_url: null,
  max_length: null,
  step: "any",
});
const t = (text: string) => text;

describe("breast-side recording", () => {
  it("hides and clears quantity and unit only for direct breastfeeding", () => {
    const fields = [
      field("amount"),
      field("amount_kind"),
      field("amount_unit"),
      field("notes"),
    ];
    for (const method of ["left breast", "right breast", "both breasts"]) {
      const values = {
        method,
        amount: "120",
        amount_kind: "volume",
        amount_unit: "ml",
      };
      expect(breastFields(fields, values).map((item) => item.name)).toEqual([
        "notes",
      ]);
      expect(breastValues(values)).toMatchObject({
        amount: "",
        amount_kind: "",
        amount_unit: "",
      });
    }
    const bottle = {
      method: "bottle",
      amount: "120",
      amount_kind: "volume",
      amount_unit: "ml",
    };
    expect(breastFields(fields, bottle)).toEqual(fields);
    expect(breastValues(bottle)).toEqual(bottle);
  });
  it("combines amount and unit while keeping each value and validation accessible", async () => {
    const wrapper = mount(DataForm, {
      props: {
        busy: false,
        t,
        fields: [
          field("amount", "120"),
          {
            ...field("amount_unit", "ml", [
              { value: "ml", label: "mL" },
              { value: "l", label: "L" },
              { value: "g", label: "g" },
              { value: "kg", label: "kg" },
            ]),
            type: "select",
          },
        ],
        errors: { amount_unit: ["Choose a measurement unit."] },
      },
    });
    expect(wrapper.findAll(".combined")).toHaveLength(1);
    expect(wrapper.findAll("select")).toHaveLength(1);
    expect(wrapper.get("select").attributes("aria-label")).toBe("amount_unit");
    expect(wrapper.get("select").attributes("aria-invalid")).toBe("true");
    await wrapper.get("select").setValue("kg");
    await wrapper.get('input[type="number"]').setValue("0.2");
    await wrapper.get("form").trigger("submit");
    expect(wrapper.emitted("submit")![0]![0]).toMatchObject({
      amount: "0.2",
      amount_unit: "kg",
    });
    await wrapper.setProps({ busy: true });
    expect(wrapper.get("fieldset").attributes("disabled")).toBeDefined();
    wrapper.unmount();
  });
  it("keeps unknown values distinct from zero and normalizes totals", () => {
    expect(breastValues({ notes: "note" })).toEqual({ notes: "note" });
    expect(
      breastValues({ method: "left breast", last_breast: "right" }).last_breast,
    ).toBe("");
    expect(
      breastValues({ method: "both breasts", last_breast: "right" })
        .last_breast,
    ).toBe("right");
    expect(
      breastValues({
        amount_mode: "total",
        amount: "8",
        left_amount: "2",
        right_amount: "3",
      }),
    ).toEqual({
      amount_mode: "total",
      amount: "8",
      left_amount: "",
      right_amount: "",
    });
    for (const [left, right, total] of [
      ["40", "60", "100"],
      ["0", "2", "2"],
      ["", "2", ""],
      ["x", "2", ""],
      ["1", "Infinity", ""],
    ])
      expect(
        breastValues({
          amount_mode: "sides",
          left_amount: left!,
          right_amount: right!,
        }).amount,
      ).toBe(total);
    expect(breastValues({ amount_mode: "sides" }).amount).toBe("");
  });
  it("shows only applicable fields and a derived total", () => {
    const fields = [
      field("last_breast"),
      field("amount"),
      field("left_amount"),
      field("right_amount"),
      field("notes"),
    ];
    expect(
      breastFields(fields, { method: "bottle", amount_mode: "total" }).map(
        (x) => x.name,
      ),
    ).toEqual(["amount", "notes"]);
    const detailed = breastFields(fields, {
      method: "both breasts",
      amount_mode: "sides",
      left_amount: "40",
      right_amount: "60",
    });
    expect(detailed).toHaveLength(5);
    expect(detailed[1]).toMatchObject({ disabled: true, value: "100" });
  });
  it("uses the shared form for one-tap mode changes and submission", async () => {
    const wrapper = mount(DataForm, {
      props: {
        busy: false,
        t,
        fields: [
          field("amount_mode", "total", [
            { value: "total", label: "Total only" },
            { value: "sides", label: "By breast" },
          ]),
          field("amount", "100"),
          field("left_amount"),
          field("right_amount"),
        ],
      },
    });
    expect(wrapper.find('input[name="left_amount"]').exists()).toBe(false);
    await wrapper.find('input[value="sides"]').setValue(true);
    const inputs = wrapper.findAll('input[type="number"]');
    expect(inputs).toHaveLength(3);
    await inputs[1]!.setValue("40");
    await inputs[2]!.setValue("60");
    expect((inputs[0]!.element as HTMLInputElement).value).toBe("100");
    expect(inputs[0]!.attributes("disabled")).toBeDefined();
    await wrapper.find("form").trigger("submit");
    expect(wrapper.emitted("submit")![0]![0]).toMatchObject({
      amount: "100",
      left_amount: "40",
      right_amount: "60",
    });
    await wrapper.find('input[value="total"]').setValue(true);
    await wrapper.find("form").trigger("submit");
    expect(wrapper.emitted("submit")![1]![0]).toMatchObject({
      left_amount: "",
      right_amount: "",
    });
    wrapper.unmount();
  });
  it("shows a per-child summary with unknown, empty and permission states", async () => {
    const base = {
      name: "Example",
      birth_date: "2026-01-01",
      picture: null,
      slug: "example",
    };
    const wrapper = mount(BreastfeedingSummary, {
      props: {
        t,
        childId: "",
        language: "en",
        timeZone: "UTC",
        children: [
          {
            ...base,
            id: 1,
            breastfeeding: {
              feeding_id: 1,
              end: "2026-11-30T10:00:00Z",
              side: "left",
            },
          },
          {
            ...base,
            id: 2,
            breastfeeding: {
              feeding_id: 2,
              end: "2026-11-30T11:00:00Z",
              side: "right",
            },
          },
          {
            ...base,
            id: 3,
            breastfeeding: {
              feeding_id: 3,
              end: "2026-11-30T12:00:00Z",
              side: null,
            },
          },
          {
            ...base,
            id: 4,
            breastfeeding: { feeding_id: null, end: null, side: null },
          },
          { ...base, id: 5, breastfeeding: null },
        ],
      },
    });
    expect(wrapper.findAll("section")).toHaveLength(4);
    for (const text of [
      "Left breast",
      "Right breast",
      "Unknown",
      "No breastfeeding recorded",
    ])
      expect(wrapper.text()).toContain(text);
    await wrapper.setProps({ childId: "3" });
    expect(wrapper.findAll("section")).toHaveLength(1);
    expect(wrapper.text()).toContain("Unknown");
    wrapper.unmount();
  });
});

it("retains entered amounts after server validation errors", async () => {
  const request = vi.fn().mockImplementation(async (_path, body) => {
    if (body) throw new ApiError(422, { left_amount: ["Invalid amount"] });
    return {
      id: 1,
      kind: "pumping",
      label: "Pumping",
      can_change: true,
      can_delete: true,
      fields: [
        field("amount_mode", "sides", [
          { value: "total", label: "Total only" },
          { value: "sides", label: "By breast" },
        ]),
        field("amount", "100"),
        field("left_amount", "40"),
        field("right_amount", "60"),
      ],
    };
  });
  const wrapper = mount(RecordEditor, {
    props: {
      kind: "pumping",
      id: "1",
      query: new URLSearchParams("edit=true"),
      request,
      resources: [],
      language: "en",
      t,
    },
  });
  await flushPromises();
  expect(wrapper.get("form").attributes("lang")).toBe("en");
  await wrapper.get("#field-left_amount").setValue("-1");
  await wrapper.get("form").trigger("submit");
  await flushPromises();
  expect(
    (wrapper.get("#field-left_amount").element as HTMLInputElement).value,
  ).toBe("-1");
  expect(wrapper.text()).toContain("Invalid amount");
  wrapper.unmount();
});
