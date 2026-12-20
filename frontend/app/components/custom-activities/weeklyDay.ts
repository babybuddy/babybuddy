export function weekday(language: string, index: number) {
  return new Intl.DateTimeFormat(language, {
    weekday: "short",
    timeZone: "UTC",
  }).format(Date.UTC(2024, 0, 1 + index));
}
