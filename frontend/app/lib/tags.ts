/** Read the canonical quoted representation emitted by Django taggit. */
export function tagNames(value: string) {
  return [
    ...new Set(
      (value.match(/"[^"]*"|[^,\s][^,]*/g) ?? [])
        .map((name) => name.trim().replace(/^"|"$/g, ""))
        .filter(Boolean),
    ),
  ];
}
export function tagValue(names: string[]) {
  return names
    .map((name) => (/[ ,]/.test(name) ? `"${name}"` : name))
    .join(", ");
}
