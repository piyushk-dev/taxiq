// The shape of what the Python engine returns (src/taxiq_money/answer.py).

export type Tone = "good" | "warn" | "bad" | "neutral";

export interface Line {
  label: string;
  value: string;
  note: string;
}

export interface Step {
  text: string;
  when: string;
  link: string;
  link_label: string;
}

export interface ChartSeries {
  name: string;
  points: [number, number][];
  tone?: "good" | "bad";
}

export interface LineChart {
  kind?: "line";
  title: string;
  x_label: string;
  series: ChartSeries[];
  mark: { x: number; label: string } | null;
  /** A shaded range, such as the futures a forecast thinks likely. */
  band?: { name: string; low: [number, number][]; high: [number, number][] } | null;
}

export interface BarChart {
  kind: "bars";
  title: string;
  bars: { label: string; value: number; note: string }[];
}

export type ChartSpec = LineChart | BarChart;

export interface Answer {
  title: string;
  headline: string;
  tone: Tone;
  figures: Line[];
  plan: Line[];
  chart: ChartSpec | null;
  working: Line[];
  working_title: string;
  show_working: boolean;
  changes: string[];
  steps: Step[];
  facts: string[];
  assumptions: string[];
  sources: { label: string; url: string }[];
  action: { label: string; href: string } | null;
  warning: string;
  letter: string;
  data: Record<string, unknown>;
}

export type Result = Answer | { error: string };

export interface Sign {
  key: string;
  text: string;
  hard: boolean;
}

export interface Kind {
  kind: string;
  label: string;
  group: "asset" | "debt" | "cover";
}

export interface Person {
  id: string;
  name: string;
  relation: string;
}

export interface Item {
  id: string;
  owner: string;
  kind: string;
  name: string;
  value: number | null;
  nominee?: string;
  emi?: number | null;
  rate?: number | null;
  date?: string;
  covers?: string[];
}

export interface MoneyFile {
  schema: "taxiq/v1";
  people: Person[];
  items: Item[];
  monthly: { take_home?: number | null; essentials?: number | null };
}
