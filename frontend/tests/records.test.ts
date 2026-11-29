import { describe, expect, it, vi } from "vitest";
import {
  ageInDays,
  classicUrl,
  dayKey,
  filterRecords,
  weekSummary,
} from "../app/lib/records";
import { cn } from "../app/lib/utils";
import type { CareRecord } from "../app/lib/types";

const record: CareRecord = {
  id: "feedings:1",
  child_id: 1,
  kind: "feedings",
  label: "Feeding",
  at: "2026-11-29T01:00:00Z",
  duration_seconds: 0,
  notes: "Rested",
  tags: ["Bottle"],
  details: [{ label: "Amount", value: "40" }],
  edit_path: "/feedings/1/",
};

describe("record projections", () => {
  it("uses the supplied timezone and preserves day boundaries", () => {
    expect(dayKey(record.at, "America/Sao_Paulo")).toBe("2026-11-28");
    expect(dayKey(record.at, "UTC")).toBe("2026-11-29");
    expect(ageInDays("2026-11-01", "2026-11-29")).toBe(28);
    expect(ageInDays("2026-12-01", "2026-11-29")).toBe(0);
  });
  it("filters by child, type, text, notes, tags and values", () => {
    const records = [
      record,
      { ...record, id: "sleep:1", kind: "sleep", child_id: 2 },
    ];
    expect(filterRecords(records, "", "", "")).toHaveLength(2);
    expect(filterRecords(records, "1", "feedings", " bottle ")).toEqual([
      record,
    ]);
    expect(filterRecords(records, "2", "feedings", "")).toEqual([]);
    expect(filterRecords(records, "", "", "40")).toHaveLength(2);
    expect(filterRecords(records, "", "", "Rested")).toHaveLength(2);
    expect(filterRecords(records, "", "", "missing")).toEqual([]);
  });
  it("builds seven complete days including zero counts", () => {
    const records = [
      record,
      { ...record, kind: "sleep" },
      { ...record, kind: "changes" },
    ];
    const days = weekSummary(records, "2026-11-29", "America/Sao_Paulo");
    expect(days).toHaveLength(7);
    expect(days[0]!.day).toBe("2026-11-23");
    expect(days[5]).toEqual({
      day: "2026-11-28",
      count: 3,
      feedings: 1,
      sleep: 1,
      changes: 1,
    });
    expect(days[6]!.count).toBe(0);
  });
  it("keeps classic links local and merges component classes", () => {
    expect(classicUrl("/feedings/1/")).toBe(
      "http://127.0.0.1:8001/feedings/1/",
    );
    for (const path of [
      "https://evil.test",
      "//evil.test",
      "/\\evil.test",
      "/foo\nbar",
    ])
      expect(classicUrl(path)).toBe("http://127.0.0.1:8001/");
    expect(cn("p-2", false, "p-4")).toBe("p-4");
  });
  it("pins proxy targets to local Django in the Nuxt configuration", async () => {
    vi.stubGlobal("defineNuxtConfig", (config: object) => config);
    const config = (await import("../nuxt.config")).default;
    expect(config.routeRules["/api/**"].proxy).toBe(
      "http://127.0.0.1:8001/api/**",
    );
    expect(config.ssr).toBe(false);
    expect(config.telemetry).toBe(false);
    vi.unstubAllGlobals();
  });
});
