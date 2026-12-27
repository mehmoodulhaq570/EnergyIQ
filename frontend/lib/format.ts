const grouping = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });

/** Rs. 1,23,456 (Pakistani lakh grouping). */
export function pkr(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return "—";
  return `Rs. ${grouping.format(Math.round(value))}`;
}

/** Rs. 9.2 lakh / Rs. 1.3 crore for large amounts. */
export function pkrShort(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return "—";
  const abs = Math.abs(value);
  const sign = value < 0 ? "-" : "";
  if (abs >= 1e7) return `${sign}Rs. ${trim(abs / 1e7)} crore`;
  if (abs >= 1e5) return `${sign}Rs. ${trim(abs / 1e5)} lakh`;
  return pkr(value);
}

function trim(n: number): string {
  return n >= 100 ? n.toFixed(0) : n.toFixed(n >= 10 ? 1 : 2).replace(/\.?0+$/, "");
}

export function num(value: number | null | undefined, digits = 0): string {
  if (value == null || Number.isNaN(value)) return "—";
  return new Intl.NumberFormat("en-IN", { maximumFractionDigits: digits, minimumFractionDigits: 0 }).format(value);
}

export function percent(fraction: number | null | undefined, digits = 0): string {
  if (fraction == null) return "—";
  return `${(fraction * 100).toFixed(digits)}%`;
}

export function years(value: number | null | undefined): string {
  return value == null ? "—" : `${value.toFixed(1)}`;
}

export function formatDate(iso: string, locale = "en-PK"): string {
  return new Date(iso).toLocaleDateString(locale, { day: "numeric", month: "short", year: "numeric" });
}
