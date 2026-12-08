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

// getRandomValues is available on LAN HTTP origins as well as HTTPS.
export function countdownRequestId(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6]! & 0x0f) | 0x40;
  bytes[8] = (bytes[8]! & 0x3f) | 0x80;
  const hex = Array.from(bytes, (byte) =>
    byte.toString(16).padStart(2, "0"),
  ).join("");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}
