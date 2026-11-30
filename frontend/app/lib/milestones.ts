export interface MilestoneRow {
  code: string;
  text: string;
  description?: string;
  source: string;
  source_url: string;
  reference_type: string;
  starts_on: string | null;
  expected_on: string;
  achieved_on: string | null;
  status: "expected" | "overdue" | "achieved";
}
export interface MilestonePage {
  items: MilestoneRow[];
  window_start: string;
  window_end: string;
  birth_date: string;
  selected_day: string;
  can_mark: boolean;
  can_clear: boolean;
}
