// Slider ranges for number boxes, by field name. A name means the same thing in every
// situation, so one table covers all of them. Wide money ranges use a log scale, so a
// slider can reach both ₹5,000 and ₹50 lakh.

export interface Range {
  min: number;
  max: number;
  step: number;
  log?: boolean;
}

const L = 1e5;
const CR = 1e7;
const money = (min: number, max: number, step = 500): Range => ({ min, max, step, log: true });

const BY_NAME: Record<string, Range> = {
  sum_insured: money(L, CR, 50000),
  room_cap_per_day: { min: 0, max: 30000, step: 500 },
  room_rent_per_day: money(500, L, 500),
  days: { min: 1, max: 60, step: 1 },
  bill_total: money(10000, 50 * L, 1000),
  insurer_paid: money(0, 50 * L, 1000),
  copay_pct: { min: 0, max: 50, step: 5 },
  not_covered: money(0, L, 500),
  doctor_fees: money(0, 20 * L, 1000),
  surgery: money(0, 20 * L, 1000),
  nursing: money(0, 10 * L, 500),
  icu: money(0, 20 * L, 1000),
  medicines: money(0, 10 * L, 500),
  implants: money(0, 20 * L, 1000),
  tests: money(0, 5 * L, 500),
  deductible: money(0, 5 * L, 5000),
  promised_return_pct: { min: 0, max: 100, step: 1 },
  monthly_budget: money(1000, 5 * L, 500),
  outstanding: money(1000, 5 * CR, 1000),
  monthly_rate_pct: { min: 1, max: 4.5, step: 0.05 },
  fixed_payment: money(0, 2 * L, 500),
  new_rate: { min: 6, max: 30, step: 0.1 },
  new_years: { min: 1, max: 7, step: 1 },
  fee_pct: { min: 0, max: 5, step: 0.1 },
  old_rate: { min: 5, max: 16, step: 0.05 },
  emi_now: money(1000, 5 * L, 500),
  rate_pct: { min: 5, max: 16, step: 0.05 },
  amount: money(10000, CR, 5000),
  savings_after: money(0, CR, 5000),
  monthly_essentials: money(5000, 5 * L, 1000),
  essentials: money(5000, 5 * L, 1000),
  yearly_premium: money(5000, 10 * L, 1000),
  pay_years: { min: 1, max: 30, step: 1 },
  fd_rate: { min: 3, max: 9, step: 0.05 },
  years_paid: { min: 0, max: 30, step: 1 },
  surrender_value: money(0, CR, 1000),
  cash_price: money(1000, 5 * L, 500),
  months: { min: 3, max: 36, step: 1 },
  monthly_payment: money(500, L, 50),
  upfront_fee: { min: 0, max: 5000, step: 50 },
  monthly_extra: { min: 0, max: 2000, step: 10 },
  take_home: money(10000, 20 * L, 1000),
  wants: money(0, 2 * L, 500),
  savings: money(0, 10 * CR, 5000),
  card_debt: money(0, 10 * L, 1000),
  loan_outstanding: money(0, 5 * CR, 10000),
  loan_rate: { min: 6, max: 20, step: 0.05 },
  loan_emi: money(0, 5 * L, 500),
  years: { min: 1, max: 40, step: 1 },
  goal_today: money(10000, 5 * CR, 10000),
  have_now: money(0, CR, 5000),
  inflation_pct: { min: 0, max: 12, step: 0.5 },
  age: { min: 18, max: 70, step: 1 },
  retire_at: { min: 35, max: 75, step: 1 },
  monthly_need_today: money(10000, 5 * L, 1000),
  saved_now: money(0, 10 * CR, 10000),
  live_to: { min: 70, max: 100, step: 1 },
  monthly_amount: money(500, 5 * L, 500),
  step_up_pct: { min: 0, max: 25, step: 1 },
  months_invested: { min: 1, max: 360, step: 1 },
  value_now: money(1000, 5 * CR, 1000),
  lump_sum: money(0, CR, 5000),
  days_ahead: { min: 7, max: 90, step: 1 },
  price: money(10 * L, 10 * CR, 50000),
  savings_for_house: money(L, 5 * CR, 10000),
  other_emis: money(0, 2 * L, 500),
  rate: { min: 6, max: 14, step: 0.05 },
  stamp_and_registration_pct: { min: 3, max: 12, step: 0.5 },
  rent_now: money(0, 2 * L, 500),
  yearly_family_expenses: money(L, CR, 10000),
  years_needed: { min: 1, max: 40, step: 1 },
  loans: money(0, 5 * CR, 10000),
  goals: money(0, 5 * CR, 10000),
  existing_cover: money(0, 10 * CR, 50000),
  corpus: money(L, 10 * CR, 10000),
  monthly_need: money(5000, 5 * L, 1000),
  monthly_pension: money(0, 2 * L, 500),
  younger_parent_age: { min: 45, max: 90, step: 1 },
  return_pct: { min: 3, max: 12, step: 0.1 },
  plan_to_age: { min: 75, max: 100, step: 1 },
};

export function rangeFor(name: string): Range | undefined {
  return BY_NAME[name];
}

const STEPS = 1000;

/** Bottom of the log scale when the range starts at 0. */
const floor = (r: Range) => (r.min > 0 ? r.min : Math.max(r.step, r.max / 5000));

/** Slider position (0 to 1000) for a value. */
export function toPos(r: Range, v: number): number {
  if (!r.log) return v;
  if (v <= 0 || v <= r.min) return 0;
  const lo = floor(r);
  if (v <= lo) return r.min > 0 ? 0 : 1;
  return Math.min(STEPS, (Math.log(v / lo) / Math.log(r.max / lo)) * STEPS);
}

/** A rounded value for a slider position: two significant figures, then the step. */
export function fromPos(r: Range, pos: number): number {
  if (!r.log) return pos;
  if (pos <= 0) return r.min;
  const lo = floor(r);
  const raw = lo * (r.max / lo) ** (pos / STEPS);
  const mag = 10 ** Math.floor(Math.log10(raw));
  const nice = Math.round(raw / (mag / 10)) * (mag / 10);
  return Math.min(r.max, Math.max(r.min, Math.round(nice / r.step) * r.step));
}

export function sliderBounds(r: Range): { min: number; max: number; step: number } {
  return r.log ? { min: 0, max: STEPS, step: 1 } : { min: r.min, max: r.max, step: r.step };
}

/** How far along the track a value sits, from 0 to 100, for the filled part. */
export function fillPct(r: Range, v: number): number {
  if (r.log) return (toPos(r, v) / STEPS) * 100;
  return Math.max(0, Math.min(100, ((v - r.min) / (r.max - r.min)) * 100));
}
