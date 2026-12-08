import { describe, it, expect, vi } from "vitest";
import { reportCsv, downloadReport } from "../app/lib/reportExport";
const t = (key: string) => key;
describe("report export", () => {
  it("exports measurements, actual and scheduled doses and blocks with safe spreadsheet cells", () => {
    const figure = {
      data: [
        { name: "=formula", x: ["2026-01-01"], y: [2], text: ['"quoted"'] },
      ],
      layout: {},
      medications: [
        {
          id: "a",
          name: "A",
          treatment_id: null,
          records: [
            {
              id: 1,
              at: "2026-01-01",
              dosage: "2",
              unit: "mg",
              scheduled_at: null,
              interval_seconds: null,
              previous_at: null,
            },
            {
              id: 2,
              at: "2026-01-02",
              dosage: "3",
              unit: "mg",
              scheduled_at: "2026-01-02",
              interval_seconds: 86400,
              previous_at: "2026-01-01",
            },
          ],
        },
      ],
      blocks: [
        {
          id: 1,
          day: "2026-01-01",
          start: "2026-01-01",
          end: "2026-01-02",
          start_minute: 0,
          end_minute: 1440,
          duration_seconds: 86400,
        },
      ],
    };
    const csv = reportCsv(figure, "pt-BR", t);
    expect(csv).toContain("'=formula");
    expect(csv).toContain('""quoted""');
    expect(csv).toContain("2 mg");
    expect(csv).toContain("Scheduled");
    expect(csv).toContain("No linked treatment");
    expect(reportCsv({ data: [], layout: {} }, "en", t)).toContain("Series");
    const create = vi.fn(() => "blob:test"),
      revoke = vi.fn();
    vi.stubGlobal(
      "URL",
      Object.assign(URL, { createObjectURL: create, revokeObjectURL: revoke }),
    );
    const click = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => {});
    downloadReport(figure, "en", t);
    expect(click).toHaveBeenCalled();
    expect(revoke).toHaveBeenCalledWith("blob:test");
    click.mockRestore();
    vi.unstubAllGlobals();
  });
});
