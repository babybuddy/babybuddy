export interface Session {
  username: string | null;
  csrf_token: string;
  language: string;
  time_zone: string;
  sandbox: boolean;
  messages: Record<string, string>;
}
export interface Child {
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
