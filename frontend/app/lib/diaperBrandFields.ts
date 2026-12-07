export function isDiaperBrandField(name: string): boolean {
  return (
    name === "diaper_limit_mode" ||
    name === "diaper_brand" ||
    /^diaper_size_0[1-7]_(min|max)_kg$/.test(name)
  );
}
