import { useEffect, useRef, useState, type RefObject } from "react";
import { short } from "../format";
import type { BarChart, ChartSpec, ColumnChart, LineChart } from "../types";

const W = 640;
const H = 260;
const TEXT = 13; // label size in screen pixels, whatever the chart's width

function niceMax(v: number): number {
  if (v <= 0) return 1;
  const p = 10 ** Math.floor(Math.log10(v));
  return [1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].map((m) => m * p).find((m) => m >= v) ?? v;
}

/** How many viewBox units make one screen pixel at the chart's current width. */
function useUnit(ref: RefObject<SVGSVGElement | null>): number {
  const [unit, setUnit] = useState(1);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => e.contentRect.width && setUnit(W / e.contentRect.width));
    ro.observe(el);
    return () => ro.disconnect();
  }, [ref]);
  return unit;
}

export function Chart({ spec }: { spec: ChartSpec }) {
  return spec.kind === "bars" ? <Bars spec={spec} /> : <Lines spec={spec} />;
}

/** One column a month; the last is the forecast, with its likely range as a whisker. */
export function Columns({ spec }: { spec: ColumnChart }) {
  const max = niceMax(Math.max(...spec.columns.map((c) => c.high ?? c.value), 1));
  const pc = (v: number) => `${(v / max) * 100}%`;
  const next = spec.columns.find((c) => c.next);
  const label = spec.columns.map((c) => `${c.label} ${short(c.value)}`).join(", ");
  return (
    <figure className="chart columns">
      <figcaption>{spec.title}</figcaption>
      <div className="cols" role="img" aria-label={`${spec.title}: ${label}`}>
        {spec.columns.map((c, i) => (
          <div key={i} className={c.next ? "col next" : "col"} title={`${c.label}: ${short(c.value)}`}>
            <div className="col-plot">
              <i style={{ height: pc(c.value) }} />
              {c.high != null && c.low != null && <span className="whisker" style={{ bottom: pc(c.low), height: pc(c.high - c.low) }} />}
            </div>
            <span className="col-label">{c.label}</span>
          </div>
        ))}
      </div>
      {next && (
        <div className="chart-foot">
          <span className="legend">
            <span><i className="key past" aria-hidden="true" />Past months</span>
            <span><i className="key" aria-hidden="true" />Next month: {short(next.value)}, with its likely range</span>
          </span>
        </div>
      )}
    </figure>
  );
}

/** Bars for a breakdown, largest first, as the engine orders them. */
function Bars({ spec }: { spec: BarChart }) {
  const max = Math.max(...spec.bars.map((b) => b.value), 1);
  return (
    <figure className="chart bars">
      <figcaption>{spec.title}</figcaption>
      <ul>
        {spec.bars.map((b) => (
          <li key={b.label}>
            <span className="bar-label">{b.label}{b.note && <small>{b.note}</small>}</span>
            <span className="bar-track" aria-hidden="true"><i style={{ width: `${Math.max(1.5, (b.value / max) * 100)}%` }} /></span>
            <span className="bar-value">{short(b.value)}</span>
          </li>
        ))}
      </ul>
    </figure>
  );
}

function Lines({ spec }: { spec: LineChart }) {
  const svg = useRef<SVGSVGElement>(null);
  const u = useUnit(svg);
  const band = spec.band ?? null;
  const all = [...spec.series.flatMap((s) => s.points), ...(band ? band.high : [])];
  if (all.length < 2) return null;
  const fs = TEXT * u;
  const pad = { left: fs * 6.2, right: fs * 1.2, top: fs * 1.9, bottom: fs * 2.4 };
  const xs = all.map((p) => p[0]);
  const x0 = Math.min(...xs);
  const x1 = Math.max(...xs, spec.mark?.x ?? -Infinity);
  const yMax = niceMax(Math.max(...all.map((p) => p[1])));
  const low = Math.min(0, ...all.map((p) => p[1]), ...(band ? band.low.map((p) => p[1]) : []));
  const yMin = low < 0 ? -niceMax(-low) : 0;
  const X = (x: number) => pad.left + ((x - x0) / (x1 - x0 || 1)) * (W - pad.left - pad.right);
  const Y = (y: number) => H - pad.bottom - ((y - yMin) / (yMax - yMin)) * (H - pad.top - pad.bottom);
  const ticks = yMin < 0 ? [yMin, yMax / 2, yMax] : [0, yMax / 2, yMax];
  const xTicks = [...new Set([Math.ceil(x0), Math.round((x0 + x1) / 2), Math.floor(x1)])].filter((t) => t >= x0 && t <= x1);
  const path = (pts: [number, number][]) => pts.map((p, i) => `${i ? "L" : "M"}${X(p[0]).toFixed(1)} ${Y(p[1]).toFixed(1)}`).join(" ");
  const first = spec.series[0];
  const area = band
    ? `${path(band.high)} ${band.low.slice().reverse().map((p) => `L${X(p[0]).toFixed(1)} ${Y(p[1]).toFixed(1)}`).join(" ")} Z`
    : `${path(first.points)} L${X(first.points[first.points.length - 1][0]).toFixed(1)} ${Y(0)} L${X(first.points[0][0]).toFixed(1)} ${Y(0)} Z`;
  const summary = spec.series.map((s) => `${s.name}: ${short(s.points[0][1])} to ${short(s.points[s.points.length - 1][1])}`).join("; ");
  const lineClass = (i: number) => (spec.series[i].tone ? `line tone-${spec.series[i].tone}` : i === 0 ? "line" : "line second");
  const keyClass = (i: number) => (spec.series[i].tone ? `key tone-${spec.series[i].tone}` : i === 0 ? "key" : "key second");
  const markX = spec.mark ? X(spec.mark.x) : 0;

  return (
    <figure className="chart">
      <figcaption>{spec.title}</figcaption>
      <svg ref={svg} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${spec.title}. ${summary}.`}>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={pad.left} x2={W - pad.right} y1={Y(t)} y2={Y(t)} className="grid" />
            <text x={pad.left - fs * 0.7} y={Y(t) + fs * 0.35} textAnchor="end" className="tick" fontSize={fs}>{short(t)}</text>
          </g>
        ))}
        {xTicks.map((t) => (
          <text key={t} x={X(t)} y={H - pad.bottom + fs * 1.6} textAnchor="middle" className="tick" fontSize={fs}>{t}</text>
        ))}
        <path d={area} className={band ? "area range" : first.tone ? `area tone-${first.tone}` : "area"} />
        {spec.series.map((s, i) => <path key={s.name} d={path(s.points)} className={lineClass(i)} />)}
        {yMin < 0 && <line x1={pad.left} x2={W - pad.right} y1={Y(0)} y2={Y(0)} className="zero" />}
        {spec.mark && (
          <g className="mark">
            <line x1={markX} x2={markX} y1={pad.top} y2={H - pad.bottom} />
            <text x={markX > W * 0.7 ? markX - fs * 0.4 : markX + fs * 0.4} y={pad.top - fs * 0.5} textAnchor={markX > W * 0.7 ? "end" : "start"} fontSize={fs}>{spec.mark.label}</text>
          </g>
        )}
      </svg>
      <div className="chart-foot">
        <span>{spec.x_label}</span>
        {(spec.series.length > 1 || band) && (
          <span className="legend">
            {spec.series.map((s, i) => <span key={s.name}><i className={keyClass(i)} aria-hidden="true" />{s.name}</span>)}
            {band && <span><i className="key range" aria-hidden="true" />{band.name}</span>}
          </span>
        )}
      </div>
    </figure>
  );
}
