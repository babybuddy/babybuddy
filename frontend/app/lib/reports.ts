import type { Translate } from "./workspace";
export interface ReportDefinition {
  id: string;
  label: string;
}
export interface MedicationRecord {
  id: number;
  at: string;
  dosage: string;
  unit: string;
  scheduled_at: string | null;
  interval_seconds: number | null;
  previous_at: string | null;
}
export interface MedicationGroup {
  id: string;
  name: string;
  treatment_id: number | null;
  records: MedicationRecord[];
}
export interface PatternBlock {
  label?: string;
  href?: string;
  id: number;
  day: string;
  start: string;
  end: string;
  start_minute: number;
  end_minute: number;
  duration_seconds: number;
}
export interface MilestoneAchievement {
  code: string;
  text: string;
  source: string;
  day: string;
  expected_on: string;
  detail: string;
}
export interface ReportFigure {
  insights?: { kind: string; title: string; paragraphs: string[] }[];
  milestones?: MilestoneAchievement[];
  blocks?: PatternBlock[];
  medications?: MedicationGroup[];
  treatment_access?: boolean;
  data: Record<string, any>[];
  layout: Record<string, any>;
  reference_sex?: string;
  reference_missing?: boolean;
  corrected_age?: boolean;
  unconverted?: { date: string; value: number; unit: string }[];
}
export interface ReportColors {
  foreground: string;
  background: string;
  muted: string;
  border: string;
  primary: string;
  series: string[];
}
export const reportGroups = [
  {
    id: "milestones",
    label: "Developmental milestones",
    icon: "milestones",
    prefixes: ["milestones-"],
  },
  {
    id: "incidents",
    label: "Incidents",
    icon: "incidents",
    prefixes: ["incidents-"],
  },
  {
    id: "custom-activities",
    label: "Custom activities",
    icon: "custom-activities",
    prefixes: ["custom-activities-"],
  },
  { id: "feeding", label: "Feeding", icon: "feedings", prefixes: ["feeding"] },
  { id: "sleep", label: "Sleep", icon: "sleep", prefixes: ["sleep"] },
  {
    id: "diaper",
    label: "Diaper changes",
    icon: "changes",
    prefixes: ["diaper"],
  },
  {
    id: "growth",
    label: "Growth",
    icon: "height",
    prefixes: ["weight", "height", "head", "bmi"],
  },
  {
    id: "care",
    label: "Other care",
    icon: "medication",
    prefixes: ["medication", "pumping", "temperature", "tummy"],
  },
];
export function reportGroup(id: string) {
  return reportGroups.find((group) =>
    group.prefixes.some((prefix) => id.startsWith(prefix)),
  )!;
}
export function plainLabel(value: unknown): string {
  return String(value ?? "")
    .replace(/<[^>]*>/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}
export function reportRows(figure: ReportFigure) {
  return figure.data.flatMap((trace) => {
    if (!Array.isArray(trace.y)) return [];
    const positions = Array.isArray(trace.x) ? trace.x : trace.y.map(() => "");
    return positions.map((x: unknown, index: number) => ({
      series: plainLabel(trace.name),
      x,
      y: trace.y[index],
      detail: plainLabel(
        Array.isArray(trace.hovertext)
          ? trace.hovertext[index]
          : Array.isArray(trace.text)
            ? trace.text[index]
            : "",
      ),
    }));
  });
}
export function formatReportValue(value: unknown, language: string) {
  if (typeof value === "number")
    return new Intl.NumberFormat(language, { maximumFractionDigits: 2 }).format(
      value,
    );
  if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}/.test(value)) {
    // Plotly dates from the backend are already in the active session time zone.
    const date = new Date(
      value.slice(0, 19).replace(" ", "T") +
        (value.length === 10 ? "T00:00:00Z" : "Z"),
    );
    if (!Number.isNaN(date.valueOf()))
      return new Intl.DateTimeFormat(language, {
        dateStyle: "medium",
        ...(value.length > 10 ? { timeStyle: "short" as const } : {}),
        timeZone: "UTC",
      }).format(date);
  }
  return plainLabel(value);
}
export function reportLayout(
  figure: ReportFigure,
  colors: ReportColors,
  narrow: boolean,
  days: number | null,
) {
  const layout = JSON.parse(JSON.stringify(figure.layout));
  delete layout.title;
  delete layout.width;
  delete layout.height;
  layout.autosize = true;
  layout.paper_bgcolor = colors.background;
  layout.plot_bgcolor = colors.background;
  layout.font = {
    family: "Inter, Segoe UI, sans-serif",
    color: colors.foreground,
    size: 12,
  };
  layout.margin = {
    l: narrow ? 48 : 64,
    r: layout.yaxis2 ? 62 : 24,
    t: 20,
    b: 70,
  };
  layout.legend = {
    orientation: "h",
    x: 0,
    y: -0.25,
    font: { color: colors.foreground },
    bgcolor: colors.background,
  };
  layout.hoverlabel = {
    bgcolor: colors.background,
    bordercolor: colors.border,
    font: { color: colors.foreground },
  };
  layout.bargap = layout.bargap === 0 ? 0.1 : 0.25;
  layout.colorway = [colors.primary, ...colors.series];
  for (const [key, axis] of Object.entries(layout)) {
    if (!/^[xy]axis\d*$/.test(key) || !axis) continue;
    const a = axis as Record<string, any>;
    a.gridcolor = colors.border;
    a.zerolinecolor = colors.border;
    a.tickfont = { color: colors.muted };
    a.automargin = true;
    if (key === "yaxis2") {
      a.tickformat = ",.0f";
      a.dtick = 1;
      a.rangemode = "tozero";
    }
    if (a.tickangle) a.tickangle = -30;
    if (a.tickvals?.length > 24) {
      a.ticktext = a.ticktext.filter(
        (_: unknown, index: number) => index % 4 === 0,
      );
      a.tickvals = a.tickvals.filter(
        (_: unknown, index: number) => index % 4 === 0,
      );
    }
    a.title = {
      ...(typeof a.title === "string" ? { text: a.title } : a.title),
      font: { color: colors.muted, size: 12 },
    };
    delete a.rangeselector;
  }
  if (
    figure.data.some(
      (trace) =>
        Array.isArray(trace.x) &&
        trace.x.some(
          (value: unknown) =>
            typeof value === "string" && /^\d{4}-\d{2}-\d{2}/.test(value),
        ),
    )
  ) {
    layout.xaxis = {
      ...layout.xaxis,
      tickformat: "%x",
      nticks: narrow ? 4 : 7,
    };
  }
  if (days && layout.xaxis?.type !== "linear") {
    const dates = figure.data
      .flatMap((trace) => (Array.isArray(trace.x) ? trace.x : []))
      .filter(
        (value) =>
          typeof value === "string" && /^\d{4}-\d{2}-\d{2}/.test(value),
      )
      .map((value) => Date.parse(value));
    if (dates.length) {
      const end = dates.reduce(
        (latest, value) => Math.max(latest, value),
        -Infinity,
      );
      layout.xaxis = {
        ...layout.xaxis,
        autorange: false,
        range: [
          new Date(
            Math.max(
              dates.reduce(
                (earliest, value) => Math.min(earliest, value),
                Infinity,
              ) - 43200000,
              end - (days - 1) * 86400000,
            ),
          ).toISOString(),
          new Date(end + 86400000).toISOString(),
        ],
      };
    }
  }
  return layout;
}
export function periodOptions(t: Translate) {
  return [
    { days: 7, label: t("7 days") },
    { days: 30, label: t("30 days") },
    { days: 90, label: t("90 days") },
    { days: null, label: t("All records") },
  ];
}

export function reportTraces(
  figure: ReportFigure,
  colors: ReportColors,
  hidden: number[],
) {
  const palette = [colors.primary, ...colors.series];
  const assigned = new Map<string, string>();
  const recolor = (value: string): string => {
    if (value.includes(", 0)")) return value;
    if (!assigned.has(value))
      assigned.set(value, palette[assigned.size % palette.length]!);
    return assigned.get(value)!;
  };
  return JSON.parse(JSON.stringify(figure.data)).map(
    (trace: Record<string, any>, index: number) => {
      if (hidden.includes(index)) trace.visible = "legendonly";
      if (trace.type === "scatter") {
        trace.mode ??= "lines+markers";
        trace.fill = "none";
        trace.line = { ...trace.line, width: 2.5, shape: "linear" };
        trace.marker = { ...trace.marker, size: 6 };
      }
      for (const key of ["marker", "line"]) {
        const color = trace[key]?.color;
        if (typeof color === "string") trace[key].color = recolor(color);
        if (Array.isArray(color)) trace[key].color = color.map(recolor);
      }
      if (/^P(3|15|50|85|97)$/.test(trace.name)) {
        trace.mode = "lines";
        trace.line = {
          ...trace.line,
          width: 1.5,
          dash: "dot",
          color:
            trace.name === "P50"
              ? colors.series[1]
              : ["P3", "P97"].includes(trace.name)
                ? colors.series[3]
                : colors.series[0],
        };
      }
      return trace;
    },
  );
}
