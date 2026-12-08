import type { FormField, Values } from "./workspace";

export function treatmentFields(fields: FormField[], values: Values) {
  if (!values.schedule_mode) return fields;
  const hidden =
    values.schedule_mode === "manual"
      ? [
          "start",
          "interval_minutes",
          "interval_value",
          "interval_unit",
          "daily_times",
          "time_zone",
        ]
      : values.schedule_mode === "when_needed"
        ? ["daily_times"]
        : [];
  return fields.filter((field) => !hidden.includes(field.name));
}

export function treatmentValues(values: Values): Values {
  if (values.schedule_mode === "manual") {
    return {
      ...values,
      interval_minutes: null,
      interval_value: "",
      daily_times: "",
    };
  }
  return values.schedule_mode === "when_needed"
    ? { ...values, daily_times: "" }
    : values;
}
