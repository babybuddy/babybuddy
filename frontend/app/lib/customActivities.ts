import type { Values } from "./workspace";
export interface ActivityField {
  id: string;
  label: string;
  kind: "text" | "multiline" | "number" | "boolean" | "choice" | "task";
  required: boolean;
  options: { id: string; label: string }[];
}
export interface Classification {
  id: number;
  name: string;
  description: string;
  icon: string;
  archived: boolean;
  version: number;
}
export interface Guidance {
  description: string;
  materials: string;
  instructions: string;
  precautions: string;
  minimum_age: number | null;
  maximum_age: number | null;
  suggested_minutes: number | null;
}
export interface Definition {
  id: number;
  version: number;
  revision_id: number;
  name: string;
  category_id: number;
  category_name: string;
  category_archived: boolean;
  archived: boolean;
  areas: { id: number; name: string }[];
  guidance: Guidance;
  fields: ActivityField[];
}
export interface Realization {
  child_name: string;
  id: number;
  definition_id: number;
  revision_id: number;
  child_id: number;
  name: string;
  category_id: number;
  category_name: string;
  started_at: string;
  ended_at: string | null;
  duration_seconds: number | null;
  version: number;
  notes: string;
  answers: Values;
  fields: ActivityField[];
  areas: { id: number; name: string }[];
}
export interface Permission {
  view: boolean;
  add: boolean;
  change: boolean;
  delete: boolean;
}
export interface Catalog {
  categories: Classification[];
  areas: Classification[];
  definitions: Definition[];
  permissions: Record<
    "categories" | "areas" | "definitions" | "entries",
    Permission
  >;
}
export interface Realizations {
  items: Realization[];
  total: number;
  page: number;
  page_size: number;
  server_now: string;
}
export const iconOptions = [
  "custom-activities",
  "movement",
  "sensory",
  "music",
  "stories",
  "building",
  "imagination",
  "nature",
  "connection",
  "development-areas",
];
export const iconLabels = [
  "Custom activities",
  "Movement and exploration",
  "Sensory discovery",
  "Music and rhythm",
  "Stories and conversations",
  "Building and creating",
  "Imagination and pretend play",
  "Outings and nature",
  "Connection and calm",
  "Development areas",
];
export function emptyGuidance(): Guidance {
  return {
    description: "",
    materials: "",
    instructions: "",
    precautions: "",
    minimum_age: null,
    maximum_age: null,
    suggested_minutes: null,
  };
}
export function definitionInput(row?: Definition) {
  return {
    name: row?.name ?? "",
    category_id: row?.category_id ?? 0,
    area_ids: row?.areas.map((a) => a.id) ?? [],
    guidance: JSON.parse(
      JSON.stringify(row?.guidance ?? emptyGuidance()),
    ) as Guidance,
    fields: JSON.parse(JSON.stringify(row?.fields ?? [])) as ActivityField[],
    archived: row?.archived ?? false,
    version: row?.version ?? 1,
  };
}
export function filterDefinitions(
  rows: Definition[],
  search: string,
  category: string,
  area: string,
  archived: boolean,
) {
  const query = search.trim().toLocaleLowerCase();
  return rows.filter(
    (row) =>
      (archived || (!row.archived && !row.category_archived)) &&
      (!category || String(row.category_id) === category) &&
      (!area || row.areas.some((a) => String(a.id) === area)) &&
      row.name.toLocaleLowerCase().includes(query),
  );
}
export function pendingPayload<T>(
  storage: Storage,
  key: string,
  create: () => T,
): T {
  const saved = storage.getItem(key);
  if (saved) return JSON.parse(saved) as T;
  const value = create();
  storage.setItem(key, JSON.stringify(value));
  return value;
}
export function elapsedSeconds(row: Realization, now: number) {
  return Math.max(
    0,
    Math.floor(
      ((row.ended_at ? Date.parse(row.ended_at) : now) -
        Date.parse(row.started_at)) /
        1000,
    ),
  );
}
