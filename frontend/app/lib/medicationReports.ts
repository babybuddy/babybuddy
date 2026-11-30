import type { MedicationGroup } from "./reports";

export function medicationWindow(
  groups: MedicationGroup[],
  days: number | null,
) {
  const dates = groups
    .flatMap((group) => group.records.map((record) => record.at.slice(0, 10)))
    .sort();
  if (!dates.length) return [];
  const last = Date.parse(dates.at(-1)! + "T00:00:00Z");
  const begin = days === null ? -Infinity : last - (days - 1) * 86400000;
  return groups
    .map((group) => ({
      ...group,
      records: group.records.filter(
        (record) => Date.parse(record.at.slice(0, 10) + "T00:00:00Z") >= begin,
      ),
    }))
    .filter((group) => group.records.length);
}

export function dailyAdministrations(group: MedicationGroup) {
  const counts = new Map<string, number>();
  for (const record of group.records) {
    const day = record.at.slice(0, 10);
    counts.set(day, (counts.get(day) ?? 0) + 1);
  }
  return [...counts]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([day, count]) => ({ day, count }));
}
