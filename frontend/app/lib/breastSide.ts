import { feedingMethodField } from "./feedingUnits";
import type { FormField, Values } from "./workspace";

export function breastFields(fields: FormField[], values: Values): FormField[] {
  return fields
    .filter((field) => {
      if (
        ["amount", "amount_unit"].includes(field.name) &&
        (values.type === "breast milk" ||
          (values.type === "solid food" && "food_entries" in values))
      )
        return false;
      if (field.name === "food_entries") return values.type === "solid food";
      if (
        (field.name === "amount" ||
          field.name === "amount_kind" ||
          field.name === "amount_unit") &&
        !values.amount_mode &&
        ["left breast", "right breast", "both breasts"].includes(
          String(values.method),
        )
      )
        return false;
      if (field.name === "last_breast") return values.method === "both breasts";
      if (field.name === "left_amount" || field.name === "right_amount")
        return values.amount_mode === "sides";
      return true;
    })
    .map((field) => {
      if (field.name === "amount" && values.amount_mode === "sides")
        return {
          ...field,
          disabled: true,
          value: breastValues(values).amount ?? "",
        } as FormField;
      return feedingMethodField(field, values);
    });
}

export function breastValues(values: Values): Values {
  const result = { ...values };
  if (
    !result.amount_mode &&
    ["left breast", "right breast", "both breasts"].includes(
      String(result.method),
    )
  ) {
    if ("amount" in result) result.amount = "";
    if ("amount_kind" in result) result.amount_kind = "";
    if ("amount_unit" in result) result.amount_unit = "";
  }
  if ("last_breast" in result && result.method !== "both breasts")
    result.last_breast = "";
  if (result.amount_mode === "total") {
    result.left_amount = result.right_amount = "";
  } else if (result.amount_mode === "sides") {
    const left = String(result.left_amount ?? "").trim();
    const right = String(result.right_amount ?? "").trim();
    const sum = Number(left) + Number(right);
    result.amount = left && right && Number.isFinite(sum) ? String(sum) : "";
  }
  return result;
}
