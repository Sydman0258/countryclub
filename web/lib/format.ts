const CURRENCY = process.env.NEXT_PUBLIC_CURRENCY || "USD";

export const money = (n: number | null | undefined) =>
  n == null
    ? ""
    : new Intl.NumberFormat("en-US", {
        style: "currency",
        currency: CURRENCY,
        maximumFractionDigits: 0,
      }).format(n);

/** ISO yyyy-mm-dd in the visitor's local calendar (never via UTC, which shifts the day). */
export const iso = (d: Date) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

export const parseISO = (s: string) => {
  const [y, m, d] = s.split("-").map(Number);
  return new Date(y, (m || 1) - 1, d || 1);
};

export const addDays = (s: string, n: number) => {
  const d = parseISO(s);
  d.setDate(d.getDate() + n);
  return iso(d);
};

export const nightsBetween = (a: string, b: string) =>
  Math.round((parseISO(b).getTime() - parseISO(a).getTime()) / 86_400_000);

export const prettyDate = (s: string, opts?: Intl.DateTimeFormatOptions) =>
  parseISO(s).toLocaleDateString("en-US", opts ?? { month: "short", day: "numeric", year: "numeric" });

/** The next Friday that is at least a week away, as a sensible default (Tesler's Law). */
export const defaultStay = () => {
  const d = new Date();
  d.setDate(d.getDate() + 7);
  while (d.getDay() !== 5) d.setDate(d.getDate() + 1);
  const checkIn = iso(d);
  return { checkIn, checkOut: addDays(checkIn, 2) };
};

export const today = () => iso(new Date());
