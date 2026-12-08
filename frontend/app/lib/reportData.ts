import { plainLabel, type ReportFigure } from "./reports";
export interface Reading {
  id: string;
  at: string;
  value: number;
  detail: string;
}
export interface ReadingSeries {
  id: string;
  name: string;
  unit: string;
  reference: boolean;
  readings: Reading[];
}
export const growthReports = [
  "weight",
  "height",
  "head-circumference",
  "bmi",
  "temperature",
];
export function reportData(
  figure: ReportFigure,
  days: number | null,
): ReadingSeries[] {
  const title = (axis: any) => plainLabel(axis?.title?.text ?? axis?.title);
  const series: ReadingSeries[] = figure.data.map((trace, index) => ({
    id: String(index),
    name: plainLabel(trace.name) || title(figure.layout.yaxis),
    unit: title(figure.layout[trace.yaxis === "y2" ? "yaxis2" : "yaxis"]),
    reference: /^P(3|15|50|85|97)$/.test(trace.name),
    readings: (Array.isArray(trace.y) ? trace.y : []).flatMap(
      (value: unknown, i: number) =>
        typeof value !== "number" || !Number.isFinite(value)
          ? []
          : [
              {
                id: `${index}:${i}`,
                at: String(trace.x?.[i] ?? ""),
                value,
                detail: plainLabel(trace.hovertext?.[i] ?? trace.text?.[i]),
              },
            ],
    ),
  }));
  const grouped = new Map<string, ReadingSeries>();
  for (const item of series) {
    const key = item.name + "|" + item.unit;
    const existing = grouped.get(key);
    if (!existing) grouped.set(key, item);
    else {
      for (const row of item.readings) {
        const same =
          row.at && existing.readings.find((value) => value.at === row.at);
        if (same) {
          same.value += row.value;
          same.detail = [same.detail, row.detail].filter(Boolean).join(" · ");
        } else existing.readings.push(row);
      }
    }
  }
  const merged = [...grouped.values()];
  for (const item of merged)
    item.readings.sort((a, b) =>
      /^\d{4}-/.test(a.at) && /^\d{4}-/.test(b.at)
        ? a.at.localeCompare(b.at)
        : 0,
    );
  const dates = merged
    .filter((item) => !item.reference)
    .flatMap((item) => item.readings.map((row) => row.at.slice(0, 10)))
    .filter((value) => /^\d{4}-\d{2}-\d{2}$/.test(value))
    .sort();
  const from =
    days && dates.length
      ? Date.parse(dates.at(-1)! + "T00:00:00Z") - (days - 1) * 86400000
      : -Infinity;
  return merged
    .map((item) => ({
      ...item,
      readings: item.readings.filter(
        (row) =>
          !/^\d{4}-/.test(row.at) ||
          Date.parse(row.at.slice(0, 10) + "T00:00:00Z") >= from,
      ),
    }))
    .filter((item) => item.readings.length);
}
export function summarizeReadings(readings: Reading[]) {
  const values = readings.map((row) => row.value).sort((a, b) => a - b);
  if (!values.length) return { count: 0, min: 0, max: 0, median: 0 };
  const middle = Math.floor(values.length / 2);
  return {
    count: values.length,
    min: values[0]!,
    max: values.at(-1)!,
    median:
      values.length % 2
        ? values[middle]!
        : (values[middle - 1]! + values[middle]!) / 2,
  };
}
export function durationScale(id: string, secondary = false) {
  if (secondary) return 0;
  if (
    id.includes("interval") ||
    id === "diaper-lifetimes" ||
    id === "sleep-totals"
  )
    return 3600000;
  if (
    [
      "feeding-duration",
      "tummy-time",
      "pumping-duration",
      "custom-activities-duration",
    ].includes(id)
  )
    return 60000;
  return 0;
}
export function growthGeometry(series: ReadingSeries[]) {
  const stamp = (at: string) =>
    Date.parse(
      at.slice(0, 19).replace(" ", "T") +
        (at.length === 10 ? "T00:00:00Z" : "Z"),
    );
  const rows = series
    .flatMap((item) => item.readings)
    .filter((row) => Number.isFinite(stamp(row.at)));
  if (!rows.length) return null;
  const dates = rows.map((row) => stamp(row.at)),
    values = rows.map((row) => row.value);
  const first = Math.min(...dates),
    last = Math.max(...dates);
  const minimum = Math.min(...values),
    maximum = Math.max(...values);
  const padding =
    (maximum - minimum || Math.max(1, Math.abs(maximum) * 0.05)) * 0.15;
  const low = minimum - padding,
    high = maximum + padding;
  const x = (at: string) =>
    first === last ? 320 : 72 + ((stamp(at) - first) / (last - first)) * 484;
  const y = (value: number) => 260 - ((value - low) / (high - low)) * 224;
  return {
    first,
    last,
    low,
    high,
    x,
    y,
    lines: series.map((item) => ({
      ...item,
      points: item.readings
        .filter((row) => Number.isFinite(stamp(row.at)))
        .map((row) => ({ ...row, x: x(row.at), y: y(row.value) })),
    })),
    ticks: Array.from({ length: 5 }, (_, i) => ({
      value: low + ((high - low) * i) / 4,
      y: 260 - i * 56,
    })),
  };
}
