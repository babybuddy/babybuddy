import type { ChartActivity, ChartCategory } from "../app/lib/activityCharts";
export const categories: ChartCategory[] = [
  { kind: "sleep", label: "Sleep", color: "#123456" },
  { kind: "feedings", label: "Feedings", color: "#abcdef" },
  { kind: "changes", label: "Changes", color: "#ff6600" },
  { kind: "__overlap__", label: "Simultaneous", color: "#a78bfa" },
  { kind: "__unrecorded__", label: "Unrecorded", color: "#94a3b8" },
];
export const activity = (
  id: string,
  start: string,
  end: string | null,
  kind = "sleep",
  point = false,
): ChartActivity => ({
  id,
  kind,
  label: kind,
  start_at: start,
  end_at: end,
  date: null,
  ongoing: !end && !point,
  point,
  notes: "A note",
});
export const rows = [
  activity("a", "2026-11-28T23:00:00Z", "2026-11-29T03:00:00Z"),
  activity("b", "2026-11-29T02:00:00Z", "2026-11-29T04:00:00Z", "feedings"),
  activity(
    "c",
    "2026-11-29T02:00:00Z",
    "2026-11-29T02:00:00Z",
    "changes",
    true,
  ),
];
