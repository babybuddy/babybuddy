import type { Translate } from "./workspace";

export interface AuditChange {
  field: string;
  label: string;
  type: string;
  before: unknown;
  after: unknown;
  before_label?: string;
  after_label?: string;
}
export interface AuditEvent {
  id: number;
  occurred_at: string;
  actor_name: string;
  source: string;
  app_name: string;
  action_label: string;
  resource_label: string;
  object_id: string;
  child_id: string;
  changes: AuditChange[];
}
export interface AuditPage {
  count: number;
  page: number;
  pages: number;
  events: AuditEvent[];
  actions: { value: string; label: string }[];
  resources: { value: string; label: string }[];
}
export function auditValue(
  value: unknown,
  type: string,
  language: string,
  timeZone: string,
  t: Translate,
): string {
  if (value === null || value === undefined || value === "")
    return t("Not recorded");
  if (typeof value === "boolean") return t(value ? "Yes" : "No");
  if (type === "DateTimeField")
    return new Intl.DateTimeFormat(language, {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone,
    }).format(new Date(String(value)));
  if (type === "DateField")
    return new Intl.DateTimeFormat(language, {
      dateStyle: "medium",
      timeZone: "UTC",
    }).format(new Date(String(value) + "T12:00:00Z"));
  if (type === "TimeField")
    return new Intl.DateTimeFormat(language, {
      hour: "numeric",
      minute: "2-digit",
      second: "2-digit",
      timeZone: "UTC",
    }).format(new Date("2000-01-01T" + value + "Z"));
  if (type === "DurationField")
    return new Intl.NumberFormat(language, {
      style: "unit",
      unit: "second",
      unitDisplay: "long",
      maximumFractionDigits: 2,
    }).format(Number(value));
  if (typeof value === "number" || type === "DecimalField")
    return new Intl.NumberFormat(language, { maximumFractionDigits: 8 }).format(
      Number(value),
    );
  if (typeof value === "object") return JSON.stringify(value, null, 2);
  return String(value);
}

export function auditSource(source: string, t: Translate) {
  return t(
    (
      {
        system: "System",
        web: "Web interface",
        api: "API",
        connected_app: "Connected app",
      } as Record<string, string>
    )[source] ?? "System",
  );
}
