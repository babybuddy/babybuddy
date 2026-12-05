import type { Values } from "./workspace";
const factors: Record<string, Record<string, [number, number]>> = {
  weight: { kg: [1, 0], g: [0.001, 0], lb: [0.45359237, 0] },
  height: { cm: [1, 0], in: [2.54, 0] },
  head_circumference: { cm: [1, 0], in: [2.54, 0] },
  temperature: { C: [1, 273.15], F: [5 / 9, 255.3722222222222], K: [1, 0] },
};
export function changeMeasurementUnit(values: Values, target: string) {
  const source = String(values.unit ?? "");
  for (const [field, units] of Object.entries(factors)) {
    const value = values[field];
    const from = units[source],
      to = units[target];
    if (value === undefined || value === "" || !from || !to) continue;
    const number = Number(value);
    if (!Number.isFinite(number)) continue;
    values[field] = String(
      Number(((number * from[0] + from[1] - to[1]) / to[0]).toFixed(8)),
    );
  }
  values.unit = target;
}
