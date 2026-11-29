export interface CountdownPreset {
  id: number;
  reason: string;
  minutes: number;
  active: boolean;
  version: number;
}
export interface CountdownActivity {
  id: number;
  preset_id: number;
  child_id: number;
  child: string;
  reason: string;
  duration_seconds: number;
  started_at: string;
  due_at: string;
  ended_at: string | null;
  status: "running" | "completed" | "cancelled";
  notes: string;
  version: number;
  owner: string;
  elapsed_seconds: number;
}
export interface CountdownData {
  server_now: string;
  items: CountdownActivity[];
  total: number;
  presets: CountdownPreset[];
  can_start: boolean;
  can_change: boolean;
  can_create_preset: boolean;
  can_edit_preset: boolean;
}
export function remaining(due: string, now: number) {
  return Math.max(0, Math.ceil((Date.parse(due) - now) / 1000));
}
export function progress(seconds: number, total: number) {
  return Math.min(100, Math.max(0, ((total - seconds) / total) * 100));
}
export function clockLabel(seconds: number, language: string) {
  const number = new Intl.NumberFormat(language, { minimumIntegerDigits: 2 });
  return [
    Math.floor(seconds / 3600),
    Math.floor(seconds / 60) % 60,
    seconds % 60,
  ]
    .map((n) => number.format(n))
    .join(":");
}
