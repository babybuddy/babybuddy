export type Translate = (key: string) => string;
export type Values = Record<string, string | boolean | number | null>;
export interface FormField {
  quick_options?: string[];
  unit?: string | null;
  name: string;
  label: string;
  type: string;
  required: boolean;
  disabled: boolean;
  help: string;
  value: string | boolean;
  options: { value: string; label: string; image?: string | null }[];
  advanced?: boolean;
  group?: string | null;
  min?: string | null;
  max?: string | null;
  suggestions?: {
    name: string;
    color: string;
    category?: string;
    category_id?: number | null;
  }[];
  file_url: string | null;
  max_length: number | null;
  step: string;
}
export interface NoteAttachment {
  id: number;
  name: string;
  size: number;
  is_image: boolean;
  url: string;
}
export interface Entry {
  attachments?: NoteAttachment[];
  uploads_enabled?: boolean;
  id: number | null;
  kind: string;
  label: string;
  fields: FormField[];
  can_change: boolean;
  can_delete: boolean;
  can_convert: boolean;
  active: boolean;
  start_at: string | null;
}
export interface Resource {
  kind: string;
  label: string;
  group: string;
  can_view: boolean;
  can_add: boolean;
  can_change: boolean;
  can_delete: boolean;
}
export interface Workspace {
  can_milestones?: boolean;
  can_create_milestones?: boolean;
  can_custom_activities?: boolean;
  resources: Resource[];
  groups: { id: string; label: string }[];
  can_administer: boolean;
  can_countdowns?: boolean;
  preferences?: {
    refresh_seconds: number;
    hide_empty: boolean;
    hide_age_seconds: number | null;
  };
}
export interface ResourceRow {
  details?: { label: string; value: string }[];
  duration_seconds?: number;
  tags?: string[];
  notes?: string;
  owner?: string;
  id: number;
  kind: string;
  label: string;
  name: string;
  child: string;
  at: string;
  summary: string;
  can_change: boolean;
  can_delete: boolean;
  active: boolean;
}
export type Request = <T>(
  path: string,
  payload?: object | FormData,
) => Promise<T>;
export class ApiError extends Error {
  constructor(
    public status: number,
    public fields: Record<string, string[]> = {},
  ) {
    super(String(status));
  }
}
export function entryPath(
  kind: string,
  id: string | number = "new",
  query = "",
) {
  return `#/entries/${encodeURIComponent(kind)}/${id}${query ? "?" + query : ""}`;
}
export function fieldDisplay(
  field: FormField,
  value: string | boolean | number | null,
  t: Translate,
  language = navigator.language,
) {
  if (field.type === "foods") {
    try {
      const rows = JSON.parse(String(value || "[]"));
      if (!Array.isArray(rows)) return "";
      return rows
        .map((row) => {
          const unit =
            field.options.find((option) => option.value === row.unit)?.label ??
            row.unit;
          const amount =
            row.amount === "" || row.amount == null
              ? row.name
              : `${row.name}: ${new Intl.NumberFormat(language, { maximumFractionDigits: 6 }).format(Number(row.amount))} ${unit}`;
          return (
            amount +
            (row.rating
              ? ` · ${t("Rating: %(rating)s/5").replace("%(rating)s", String(row.rating))}`
              : "")
          );
        })
        .join("; ");
    } catch {
      return "";
    }
  }
  if (field.type === "checkbox") return t(value ? "Yes" : "No");
  if (value && ["date", "datetime-local", "time"].includes(field.type)) {
    const text = String(value);
    const instant =
      field.type === "time"
        ? `2000-01-01T${text}Z`
        : field.type === "date"
          ? `${text}T12:00:00Z`
          : `${text}Z`;
    return new Intl.DateTimeFormat(language, {
      timeZone: "UTC",
      ...(field.type !== "time" ? { dateStyle: "medium" as const } : {}),
      ...(field.type !== "date" ? { timeStyle: "short" as const } : {}),
    }).format(new Date(instant));
  }
  if (value !== "" && value !== null && field.type === "number")
    return new Intl.NumberFormat(language, {
      maximumFractionDigits: 10,
    }).format(Number(value));
  return (
    field.options.find((option) => option.value === String(value))?.label ??
    String(value ?? "")
  );
}
export function localDate(value: string, language: string, timeZone: string) {
  if (!value) return "";
  const dateOnly = value.length === 10;
  return new Intl.DateTimeFormat(language, {
    timeZone: dateOnly ? "UTC" : timeZone,
    dateStyle: "medium",
    ...(dateOnly ? {} : { timeStyle: "short" as const }),
  }).format(new Date(dateOnly ? `${value}T12:00:00Z` : value));
}
export function interpolate(
  text: string,
  values: Record<string, string | number>,
) {
  return text.replace(/\{(\w+)\}/g, (match, key) =>
    String(values[key] ?? match),
  );
}
