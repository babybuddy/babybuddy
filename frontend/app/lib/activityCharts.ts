export interface ChartCategory {
  kind: string;
  label: string;
  color: string;
}
export interface ChartActivity {
  id: string;
  kind: string;
  label: string;
  start_at: string | null;
  end_at: string | null;
  date: string | null;
  ongoing: boolean;
  point: boolean;
  notes: string;
}
export interface ChartResponse {
  activities: ChartActivity[];
  categories: ChartCategory[];
  time_zone: string;
  server_now: string;
}
export interface Segment {
  activity: ChartActivity;
  start: number;
  end: number;
  from: number;
  to: number;
  duration: number;
  totalDuration: number;
  lane: number;
}
export interface DayModel {
  day: string;
  start: number;
  end: number;
  duration: number;
  segments: Segment[];
  undated: ChartActivity[];
  invalid: number;
  ticks: { at: number; label: string }[];
}
export interface TimelineRow {
  key: string;
  label: string;
  segments: Segment[];
  lanes: number;
  ticks?: DayModel["ticks"];
}
export interface Distribution extends ChartCategory {
  duration: number;
  percent: number;
  from: number;
  to: number;
}

export function shiftDay(day: string, amount: number) {
  const value = new Date(`${day}T12:00:00Z`);
  value.setUTCDate(value.getUTCDate() + amount);
  return value.toISOString().slice(0, 10);
}
export function weekStart(day: string) {
  return shiftDay(day, -((new Date(`${day}T12:00:00Z`).getUTCDay() + 6) % 7));
}

export function dayStart(day: string, timeZone: string) {
  // Find the first real instant of the local date, including midnight offset changes.
  const formatter = new Intl.DateTimeFormat("en-CA", {
    timeZone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });
  let low = Date.parse(`${day}T00:00:00Z`) - 36 * 3600000;
  let high = low + 72 * 3600000;
  while (low < high) {
    const mid = Math.floor((low + high) / 2);
    if (formatter.format(mid) < day) low = mid + 1;
    else high = mid;
  }
  return low;
}

export function assignLanes(segments: Segment[]): Segment[] {
  const ends: number[] = [];
  return [...segments]
    .sort(
      (a, b) =>
        a.from - b.from ||
        a.to - b.to ||
        a.activity.id.localeCompare(b.activity.id),
    )
    .map((segment) => {
      // Reserve marker width as well as interval width, so point events stay individually reachable.
      let lane = ends.findIndex((end) => end <= segment.from);
      if (lane < 0) lane = ends.length;
      ends[lane] = Math.max(segment.to, segment.from + 0.009);
      return { ...segment, lane };
    });
}

export function projectDay(
  activities: ChartActivity[],
  day: string,
  timeZone: string,
  now: number,
  language = navigator.language,
): DayModel {
  const start = dayStart(day, timeZone);
  const end = dayStart(shiftDay(day, 1), timeZone);
  const duration = end - start;
  const segments: Segment[] = [];
  const undated: ChartActivity[] = [];
  let invalid = 0;
  for (const activity of activities) {
    if (activity.date) {
      if (activity.date === day) undated.push(activity);
      continue;
    }
    const originalStart = Date.parse(activity.start_at ?? "");
    const originalEnd = activity.ongoing
      ? now
      : activity.point
        ? originalStart
        : Date.parse(activity.end_at ?? "");
    if (
      !Number.isFinite(originalStart) ||
      !Number.isFinite(originalEnd) ||
      originalEnd < originalStart
    ) {
      invalid++;
      continue;
    }
    if (
      originalStart >= end ||
      (activity.point ? originalStart < start : originalEnd <= start)
    )
      continue;
    const clippedStart = Math.max(start, originalStart);
    const clippedEnd = Math.min(end, originalEnd);
    segments.push({
      activity,
      start: clippedStart,
      end: clippedEnd,
      from: (clippedStart - start) / duration,
      to: (clippedEnd - start) / duration,
      duration: clippedEnd - clippedStart,
      totalDuration: originalEnd - originalStart,
      lane: 0,
    });
  }
  const formatter = new Intl.DateTimeFormat(language, {
    timeZone,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  });
  const ticks = Array.from({ length: 9 }, (_, index) => ({
    at: index / 8,
    label:
      index === 8
        ? `${new Intl.NumberFormat(language).format(24)}:${new Intl.NumberFormat(language, { minimumIntegerDigits: 2 }).format(0)}`
        : formatter.format(start + (duration * index) / 8),
  }));
  return {
    day,
    start,
    end,
    duration,
    segments: assignLanes(segments),
    undated,
    invalid,
    ticks,
  };
}

export function dailyRows(
  day: DayModel,
  categories: ChartCategory[],
): TimelineRow[] {
  return categories
    .filter((category) => !category.kind.startsWith("__"))
    .map((category) => {
      const segments = assignLanes(
        day.segments.filter(
          (segment) => segment.activity.kind === category.kind,
        ),
      );
      return {
        key: category.kind,
        label: category.label,
        segments,
        lanes: Math.max(1, ...segments.map((segment) => segment.lane + 1)),
      };
    });
}

export function distribution(
  day: DayModel,
  categories: ChartCategory[],
): Distribution[] {
  const events: { at: number; id: string; kind: string; enter: boolean }[] = [];
  for (const segment of day.segments) {
    if (segment.activity.point || segment.end <= segment.start) continue;
    events.push(
      {
        at: segment.start,
        id: segment.activity.id,
        kind: segment.activity.kind,
        enter: true,
      },
      {
        at: segment.end,
        id: segment.activity.id,
        kind: segment.activity.kind,
        enter: false,
      },
    );
  }
  events.sort((a, b) => a.at - b.at);
  const active = new Map<string, string>();
  const totals = new Map<string, number>();
  let previous = day.start;
  const accumulate = (until: number) => {
    const kind =
      active.size > 1
        ? "__overlap__"
        : active.size === 1
          ? active.values().next().value!
          : "__unrecorded__";
    totals.set(kind, (totals.get(kind) ?? 0) + until - previous);
    previous = until;
  };
  for (const event of events) {
    accumulate(event.at);
    if (event.enter) active.set(event.id, event.kind);
    else active.delete(event.id);
  }
  accumulate(day.end);
  let from = 0;
  return categories
    .filter((category) => (totals.get(category.kind) ?? 0) > 0)
    .map((category) => {
      const duration = totals.get(category.kind)!;
      const to = from + duration / day.duration;
      const result = {
        ...category,
        duration,
        percent: (duration / day.duration) * 100,
        from,
        to,
      };
      from = to;
      return result;
    });
}

export function formatDuration(
  milliseconds: number,
  language = navigator.language,
) {
  const minutes = Math.floor(Math.max(0, milliseconds) / 60000);
  const hours = new Intl.NumberFormat(language, {
    style: "unit",
    unit: "hour",
    unitDisplay: "narrow",
  }).format(Math.floor(minutes / 60));
  const remainder = new Intl.NumberFormat(language, {
    style: "unit",
    unit: "minute",
    unitDisplay: "narrow",
    minimumIntegerDigits: 2,
  }).format(minutes % 60);
  return `${hours} ${remainder}`;
}
export function formatInstant(
  value: string,
  language: string,
  timeZone: string,
) {
  return new Intl.DateTimeFormat(language, {
    timeZone,
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}
export function polar(radius: number, fraction: number, center = 180) {
  const angle = fraction * Math.PI * 2 - Math.PI / 2;
  return {
    x: center + radius * Math.cos(angle),
    y: center + radius * Math.sin(angle),
  };
}
export function arcPath(
  radius: number,
  from: number,
  to: number,
  center = 180,
): string {
  const a = polar(radius, from, center),
    b = polar(radius, to, center);
  if (to - from >= 0.999999) {
    const mid = polar(radius, from + 0.5, center);
    return `M ${a.x} ${a.y} A ${radius} ${radius} 0 1 1 ${mid.x} ${mid.y} A ${radius} ${radius} 0 1 1 ${a.x} ${a.y}`;
  }
  return `M ${a.x} ${a.y} A ${radius} ${radius} 0 ${to - from > 0.5 ? 1 : 0} 1 ${b.x} ${b.y}`;
}
