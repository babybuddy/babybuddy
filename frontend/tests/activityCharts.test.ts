import { describe, expect, it } from "vitest";
import {
  arcPath,
  assignLanes,
  dailyRows,
  dayStart,
  distribution,
  formatDuration,
  formatInstant,
  polar,
  projectDay,
  shiftDay,
  weekStart,
  type ChartActivity,
  type ChartCategory,
} from "../app/lib/activityCharts";
import { activity, categories, rows } from "./chartFixtures";

describe("activity time processing", () => {
  it("finds local midnight and actual day length across offsets and daylight changes", () => {
    expect(
      new Date(dayStart("2026-11-29", "America/Sao_Paulo")).toISOString(),
    ).toBe("2026-11-29T03:00:00.000Z");
    expect(projectDay([], "2026-03-08", "America/New_York", 0).duration).toBe(
      23 * 3600000,
    );
    expect(projectDay([], "2026-11-01", "America/New_York", 0).duration).toBe(
      25 * 3600000,
    );
    expect(weekStart("2026-11-29")).toBe("2026-11-23");
    expect(weekStart("2026-11-30")).toBe("2026-11-30");
    expect(shiftDay("2026-12-31", 1)).toBe("2027-01-01");
  });
  it("clips at midnight, keeps points, separates date-only records and rejects invalid intervals", () => {
    const values = [
      ...rows,
      activity("old", "2026-11-27T00:00:00Z", "2026-11-28T00:00:00Z"),
      activity("next", "2026-11-30T00:00:00Z", "2026-11-30T01:00:00Z"),
      activity("bad", "invalid", null),
      activity("reverse", "2026-11-29T03:00:00Z", "2026-11-29T02:00:00Z"),
      { ...rows[0]!, id: "date", date: "2026-11-29", start_at: null },
      { ...rows[0]!, id: "date-other", date: "2026-11-28" },
    ];
    const day = projectDay(
      values,
      "2026-11-29",
      "UTC",
      Date.parse("2026-11-29T04:00:00Z"),
    );
    expect(day.segments).toHaveLength(3);
    expect(day.segments[0]!.duration).toBe(3 * 3600000);
    expect(day.segments[0]!.totalDuration).toBe(4 * 3600000);
    expect(day.undated).toHaveLength(1);
    expect(day.invalid).toBe(2);
    expect(day.ticks[8]!.label).toBe("24:00");
    expect(dailyRows(day, categories)).toHaveLength(3);
    const missing = activity("missing", "", null);
    missing.start_at = null;
    expect(projectDay([missing], day.day, "UTC", 0).invalid).toBe(1);
  });
  it("uses the supplied current instant for ongoing activities and does not invent point duration", () => {
    const live = activity("live", "2026-11-29T01:00:00Z", null);
    const day = projectDay(
      [live, activity("point", "2026-11-28T23:00:00Z", null, "changes", true)],
      "2026-11-29",
      "UTC",
      Date.parse("2026-11-29T02:30:00Z"),
    );
    expect(day.segments[0]!.duration).toBe(90 * 60000);
    expect(day.segments[0]!.activity.ongoing).toBe(true);
    expect(
      projectDay([live], day.day, "UTC", Date.parse("2026-11-30T02:00:00Z"))
        .segments[0]!.duration,
    ).toBe(23 * 3600000);
  });
  it("assigns separate lanes to simultaneous and coincident point events", () => {
    const day = projectDay(rows, "2026-11-29", "UTC", 0);
    expect(new Set(day.segments.map((segment) => segment.lane)).size).toBe(3);
    const segment = day.segments[0]!;
    const lanes = assignLanes([
      { ...segment, from: 0.5, to: 0.6 },
      { ...segment, from: 0.1, to: 0.2 },
    ]);
    expect(lanes.map((row) => row.lane)).toEqual([0, 0]);
    expect(
      assignLanes([
        {
          ...segment,
          from: 0.1,
          to: 0.2,
          activity: { ...segment.activity, id: "z" },
        },
        { ...segment, from: 0.1, to: 0.2 },
      ])[0]!.activity.id,
    ).toBe(segment.activity.id);
  });
  it("partitions all 24 hours without double counting overlaps, including the same kind", () => {
    const day = projectDay(rows, "2026-11-29", "UTC", 0);
    const slices = distribution(day, categories);
    expect(slices.find((row) => row.kind === "sleep")!.duration).toBe(
      2 * 3600000,
    );
    expect(slices.find((row) => row.kind === "feedings")!.duration).toBe(
      3600000,
    );
    expect(slices.find((row) => row.kind === "__overlap__")!.duration).toBe(
      3600000,
    );
    expect(slices.find((row) => row.kind === "__unrecorded__")!.duration).toBe(
      20 * 3600000,
    );
    expect(slices.reduce((sum, row) => sum + row.duration, 0)).toBe(86400000);
    expect(slices.reduce((sum, row) => sum + row.percent, 0)).toBeCloseTo(100);
    const same = projectDay(
      [rows[0]!, { ...rows[0]!, id: "duplicate" }],
      day.day,
      "UTC",
      0,
    );
    expect(
      distribution(same, categories).find((row) => row.kind === "__overlap__")!
        .duration,
    ).toBe(3 * 3600000);
    expect(
      distribution(projectDay([], day.day, "UTC", 0), categories)[0]!.percent,
    ).toBe(100);
  });
  it("formats durations and draws clockwise arcs including a complete circle", () => {
    expect(formatDuration(90 * 60000)).toBe("1h 30m");
    expect(formatDuration(-1)).toBe("0h 00m");
    expect(formatInstant("2026-11-29T12:00:00Z", "en-GB", "UTC")).toContain(
      "12:00",
    );
    expect(polar(100, 0).y).toBe(80);
    expect(polar(100, 0.25).x).toBe(280);
    expect(arcPath(100, 0, 1).match(/ A /g)).toHaveLength(2);
    expect(arcPath(100, 0, 0.75)).toContain("0 1 1");
    expect(arcPath(100, 0, 0.25)).toContain("0 0 1");
  });
});
