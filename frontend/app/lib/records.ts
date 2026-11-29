import type { CareRecord } from "./types";

export function dayKey(instant: string, timeZone: string): string {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date(instant));
}

export function filterRecords(
  records: CareRecord[],
  child: string,
  kind: string,
  query: string,
) {
  const search = query.trim().toLocaleLowerCase();
  return records.filter(
    (record) =>
      (!child || record.child_id === Number(child)) &&
      (!kind || record.kind === kind) &&
      [
        record.label,
        record.notes,
        ...record.tags,
        ...record.details.map((item) => item.value),
      ]
        .join(" ")
        .toLocaleLowerCase()
        .includes(search),
  );
}

export function weekSummary(
  records: CareRecord[],
  endDay: string,
  timeZone: string,
) {
  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(`${endDay}T12:00:00Z`);
    date.setUTCDate(date.getUTCDate() - 6 + index);
    const day = date.toISOString().slice(0, 10);
    const matching = records.filter((row) => dayKey(row.at, timeZone) === day);
    return {
      day,
      count: matching.length,
      feedings: matching.filter((row) => row.kind === "feedings").length,
      sleep: matching.filter((row) => row.kind === "sleep").length,
      changes: matching.filter((row) => row.kind === "changes").length,
    };
  });
}

export function ageInDays(birthDate: string, today: string) {
  return Math.max(
    0,
    Math.floor(
      (Date.parse(`${today}T12:00:00Z`) -
        Date.parse(`${birthDate}T12:00:00Z`)) /
        86400000,
    ),
  );
}

export function classicUrl(path: string) {
  if (!path.startsWith("/") || path.startsWith("//") || /[\\\r\n]/.test(path))
    return "http://127.0.0.1:8001/";
  return `http://127.0.0.1:8001${path}`;
}
