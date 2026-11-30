import type { FormField, Values } from "./workspace";
const volumeTypes = new Set(["formula", "fortified breast milk"]);
const volumeUnits = new Set(["ml", "l", "fl_oz"]);
export function feedingUnitField(
  field: FormField | undefined,
  values: Values,
): FormField | undefined {
  if (!field || !volumeTypes.has(String(values.type))) return field;
  return {
    ...field,
    options: field.options.filter(
      (option) => volumeUnits.has(option.value) || option.value === "",
    ),
  };
}
export function reconcileFeedingUnit(
  values: Values,
  field: FormField | undefined,
) {
  const filtered = feedingUnitField(field, values);
  if (!filtered || !volumeTypes.has(String(values.type))) return;
  if (filtered.options.some((option) => option.value === values.amount_unit))
    return;
  values.amount = "";
  values.amount_unit = filtered.options[0]?.value ?? "";
}

const methods: Record<string, string[]> = {
  "solid food": ["parent fed", "self fed"],
  formula: ["bottle"],
  "fortified breast milk": ["bottle"],
  "breast milk": ["left breast", "right breast", "both breasts"],
};
export function feedingMethodField(
  field: FormField,
  values: Values,
): FormField {
  const allowed = methods[String(values.type)];
  return field.name === "method" && allowed
    ? {
        ...field,
        options: field.options.filter((option) =>
          allowed.includes(option.value),
        ),
      }
    : field;
}
export function reconcileFeedingMethod(values: Values) {
  const allowed = methods[String(values.type)];
  if (!allowed || allowed.includes(String(values.method))) return;
  values.method = allowed.length === 1 ? allowed[0]! : "";
  if ("last_breast" in values) values.last_breast = "";
  if (values.type === "breast milk") {
    if ("amount" in values) values.amount = "";
    if ("amount_kind" in values) values.amount_kind = "";
  }
}
