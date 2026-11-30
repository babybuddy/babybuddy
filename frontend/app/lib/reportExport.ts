import { reportRows, formatReportValue, type ReportFigure } from "./reports";
import { formatDuration } from "./activityCharts";
import type { Translate } from "./workspace";

export function reportCsv(
  figure: ReportFigure,
  language: string,
  t: Translate,
) {
  const rows = reportRows(figure).map((row) => [
    row.series,
    formatReportValue(row.x, language),
    formatReportValue(row.y, language),
    row.detail,
  ]);
  for (const group of figure.medications ?? [])
    for (const record of group.records)
      rows.push([
        group.name,
        formatReportValue(record.at, language),
        `${formatReportValue(Number(record.dosage), language)} ${record.unit}`,
        record.scheduled_at
          ? `${t("Scheduled")}: ${formatReportValue(record.scheduled_at, language)}`
          : t("No linked treatment"),
      ]);
  for (const block of figure.blocks ?? [])
    rows.push([
      block.label ?? block.day,
      formatReportValue(block.start, language),
      formatDuration(block.duration_seconds * 1000, language),
      formatReportValue(block.end, language),
    ]);
  const escape = (value: string) =>
    '"' +
    (/^[=+\-@\t\r]/.test(value) ? "'" + value : value).replaceAll('"', '""') +
    '"';
  return (
    "\uFEFF" +
    [[t("Series"), t("Date"), t("Value"), t("Details")], ...rows]
      .map((row) => row.map(escape).join(","))
      .join("\r\n")
  );
}

export function downloadReport(
  figure: ReportFigure,
  language: string,
  t: Translate,
) {
  const url = URL.createObjectURL(
    new Blob([reportCsv(figure, language, t)], {
      type: "text/csv;charset=utf-8",
    }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = "babybuddy-report.csv";
  try {
    link.click();
  } finally {
    URL.revokeObjectURL(url);
  }
}
