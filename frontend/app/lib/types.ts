export interface Session {
  android_version?: string | null;
  languages?: { code: string; label: string }[];
  username: string | null;
  csrf_token: string;
  language: string;
  time_zone: string;
  sandbox: boolean;
  messages: Record<string, string>;
}
export interface Child {
  diaper_daily_target?: number | null;
  feeding_interval_minutes?: number | null;
  diaper_interval_minutes?: number | null;
  breastfeeding?: {
    feeding_id: number | null;
    end: string | null;
    side: "left" | "right" | null;
  } | null;
  id: number;
  name: string;
  birth_date: string;
  picture: string | null;
  slug: string;
}
export interface CareRecord {
  id: string;
  child_id: number;
  kind: string;
  label: string;
  at: string;
  duration_seconds: number;
  notes: string;
  tags: string[];
  details: { label: string; value: string }[];
  edit_path: string | null;
}
export interface Dashboard {
  latest_activities?: { child_id: number; kind: string; at: string }[];
  children: Child[];
  records: CareRecord[];
  categories: {
    kind: string;
    label: string;
    can_add: boolean;
    add_path: string;
  }[];
  total: number;
  truncated: boolean;
  server_now: string;
}
