import { describe, it, expect } from "vitest";
import {
  feedingUnitField,
  reconcileFeedingUnit,
  feedingMethodField,
  reconcileFeedingMethod,
} from "../app/lib/feedingUnits";
import type { FormField } from "../app/lib/workspace";
const field = {
  options: ["ml", "l", "g", "kg", "fl_oz", "oz"].map((value) => ({
    value,
    label: value,
  })),
} as FormField;
describe("feeding volume choices", () => {
  it("filters methods and clears incompatible selections on type changes", () => {
    const field = {
      name: "method",
      options: [
        "bottle",
        "left breast",
        "right breast",
        "both breasts",
        "parent fed",
        "self fed",
      ].map((value) => ({ value, label: value })),
    } as FormField;
    expect(
      feedingMethodField(field, { type: "solid food" }).options.map(
        (option) => option.value,
      ),
    ).toEqual(["parent fed", "self fed"]);
    expect(
      feedingMethodField(field, { type: "formula" }).options.map(
        (option) => option.value,
      ),
    ).toEqual(["bottle"]);
    expect(
      feedingMethodField(field, { type: "breast milk" }).options,
    ).toHaveLength(3);
    expect(feedingMethodField(field, {})).toBe(field);
    const values = {
      type: "solid food",
      method: "left breast",
      last_breast: "left",
      amount: "5",
      amount_kind: "weight",
    };
    reconcileFeedingMethod(values);
    expect(values.method).toBe("");
    expect(values.last_breast).toBe("");
    values.type = "formula";
    reconcileFeedingMethod(values);
    expect(values.method).toBe("bottle");
    reconcileFeedingMethod(values);
    expect(values.method).toBe("bottle");
    values.type = "breast milk";
    reconcileFeedingMethod(values);
    expect(values.amount).toBe("");
    expect(values.amount_kind).toBe("");
    reconcileFeedingMethod({ type: "unknown" });
    reconcileFeedingMethod({ type: "breast milk" });
  });
  it("limits formula and fortified milk to volume without changing other food", () => {
    for (const type of ["formula", "fortified breast milk"]) {
      expect(
        feedingUnitField(field, { type })!.options.map(
          (option) => option.value,
        ),
      ).toEqual(["ml", "l", "fl_oz"]);
      const values = { type, amount: "120", amount_unit: "kg" };
      reconcileFeedingUnit(values, field);
      expect(values).toMatchObject({ amount: "", amount_unit: "ml" });
      values.amount = "120";
      reconcileFeedingUnit(values, field);
      expect(values.amount).toBe("120");
    }
    expect(feedingUnitField(field, { type: "solid food" })).toBe(field);
    const values = { type: "solid food", amount: "80", amount_unit: "g" };
    reconcileFeedingUnit(values, field);
    expect(values.amount_unit).toBe("g");
    expect(feedingUnitField(undefined, {})).toBeUndefined();
    reconcileFeedingUnit(values, undefined);
    const empty = { type: "formula", amount: "80", amount_unit: "g" };
    reconcileFeedingUnit(empty, { ...field, options: [] });
    expect(empty.amount_unit).toBe("");
  });
});
