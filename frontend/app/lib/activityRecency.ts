/** Visual progress against the interval configured on a child's profile. */
export function intervalState(elapsed: number | null, minutes?: number | null) {
  if (
    elapsed === null ||
    !Number.isFinite(elapsed) ||
    !minutes ||
    !Number.isFinite(minutes) ||
    minutes <= 0
  )
    return "normal";
  const limit = minutes * 60000;
  if (elapsed > limit) return "overdue";
  return elapsed * 100 >= limit * 80 ? "warning" : "normal";
}

import type { Child } from "./types";
import type { FormField, Values } from "./workspace";

export function childInterval(
  child: Child | undefined,
  kind: string,
): number | null {
  if (!child) return null;
  if (kind === "feedings") return child.feeding_interval_minutes ?? null;
  if (kind !== "changes") return null;
  return child.diaper_daily_target && child.diaper_daily_target > 0
    ? 1440 / child.diaper_daily_target
    : (child.diaper_interval_minutes ?? null);
}

export function intervalFields(fields: FormField[], values: Values) {
  if (!("diaper_interval_mode" in values)) return fields;
  return fields.filter((field) =>
    field.name === "diaper_interval_minutes"
      ? values.diaper_interval_mode === "interval"
      : field.name === "diaper_daily_target"
        ? values.diaper_interval_mode === "target"
        : true,
  );
}

export function intervalValues(values: Values): Values {
  if (!("diaper_interval_mode" in values)) return values;
  return {
    ...values,
    diaper_interval_minutes:
      values.diaper_interval_mode === "interval"
        ? values.diaper_interval_minutes!
        : "",
    diaper_daily_target:
      values.diaper_interval_mode === "target"
        ? values.diaper_daily_target!
        : "",
  };
}
