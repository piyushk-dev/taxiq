// Number formats for what people type and for chart axes. The engine formats its own answers.

const grouped = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });

/** "1,20,000" from 120000; empty for null. */
export function group(n: number | null | undefined): string {
  return n == null || Number.isNaN(n) ? "" : grouped.format(n);
}

/** Parse "₹1,20,000", "12.5%" or "1.2" into a number; null if empty, NaN if not a number. */
export function parse(text: string | number | null | undefined): number | null {
  if (text == null || text === "") return null;
  if (typeof text === "number") return text;
  const cleaned = text.replace(/[,₹%\s]/g, "");
  if (cleaned === "") return null;
  const n = Number(cleaned);
  return Number.isFinite(n) ? n : NaN;
}

/** ₹1,20,000 exact. Debts use a true minus sign. */
export function rupees(n: number): string {
  return (n < 0 ? "−" : "") + "₹" + grouped.format(Math.round(Math.abs(n)));
}

/** ₹12.4 lakh, ₹1.2 crore or ₹45,000: for chart axes and short totals. */
export function short(n: number): string {
  const a = Math.abs(n);
  const sign = n < 0 ? "−" : "";
  const trim = (v: number) => v.toFixed(a >= 1e7 ? 2 : 1).replace(/\.0+$|(\.\d*?)0+$/, "$1");
  if (a >= 1e7) return `${sign}₹${trim(a / 1e7)} crore`;
  if (a >= 1e5) return `${sign}₹${trim(a / 1e5)} lakh`;
  return `${sign}₹${grouped.format(Math.round(a))}`;
}

/** 5 Dec 2026 from 2026-12-05. */
export function day(iso: string): string {
  return new Date(iso + "T00:00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}

export function daysFromToday(iso: string): number {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  return Math.round((new Date(iso + "T00:00:00").getTime() - today.getTime()) / 864e5);
}
