export interface AgendaItem {
  id: string;
  title: string;
  child: string;
  at: string;
  end?: string | null;
  detail: string;
  href: string;
  treatment_id?: number | null;
  signature?: string;
  taken_at?: string | null;
  status?: "pending" | "given" | "skipped";
  medication_id?: number | null;
  can_confirm?: boolean;
  is_future?: boolean;
  as_needed?: boolean;
  unscheduled?: boolean;
}
export interface CalendarDay {
  date: string;
  in_month: boolean;
  events: AgendaItem[];
  doses: AgendaItem[];
}
export interface CalendarData {
  server_now: string;
  days: CalendarDay[];
}
export function shiftMonth(month: string, offset: number): string {
  const date = new Date(month + "-15T12:00:00Z");
  date.setUTCMonth(date.getUTCMonth() + offset);
  return date.toISOString().slice(0, 7);
}
export function monthLabel(month: string, language: string): string {
  return new Intl.DateTimeFormat(language, {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(month + "-15T12:00:00Z"));
}
export function weekdayLabels(language: string): string[] {
  return Array.from({ length: 7 }, (_, index) =>
    new Intl.DateTimeFormat(language, {
      weekday: "short",
      timeZone: "UTC",
    }).format(new Date(Date.UTC(2026, 0, 5 + index))),
  );
}

export function initialCalendarDay(
  candidate: string | undefined,
  fallback: string,
): string {
  if (!candidate || !/^\d{4}-\d{2}-\d{2}$/.test(candidate)) return fallback;
  const date = new Date(candidate + "T12:00:00Z");
  return Number.isFinite(date.getTime()) &&
    date.toISOString().slice(0, 10) === candidate
    ? candidate
    : fallback;
}
