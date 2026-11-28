import { useEffect, useRef, useState, type RefObject } from "react";
import { short } from "../format";
import type { ChartSpec } from "../types";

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
  const svg = useRef<SVGSVGElement>(null);
  const u = useUnit(svg);
  const all = spec.series.flatMap((s) => s.points);
  if (all.length < 2) return null;
  const fs = TEXT * u;
  const pad = { left: fs * 6.2, right: fs * 1.2, top: fs * 1.9, bottom: fs * 2.4 };
  const xs = all.map((p) => p[0]);
  const x0 = Math.min(...xs);
  const x1 = Math.max(...xs, spec.mark?.x ?? -Infinity);
  const yMax = niceMax(Math.max(...all.map((p) => p[1])));
  const X = (x: number) => pad.left + ((x - x0) / (x1 - x0 || 1)) * (W - pad.left - pad.right);
  const Y = (y: number) => H - pad.bottom - (y / yMax) * (H - pad.top - pad.bottom);
  const ticks = [0, yMax / 2, yMax];
  const xTicks = [...new Set([Math.ceil(x0), Math.round((x0 + x1) / 2), Math.floor(x1)])].filter((t) => t >= x0 && t <= x1);
  const path = (pts: [number, number][]) => pts.map((p, i) => `${i ? "L" : "M"}${X(p[0]).toFixed(1)} ${Y(p[1]).toFixed(1)}`).join(" ");
  const first = spec.series[0];
  const area = `${path(first.points)} L${X(first.points[first.points.length - 1][0]).toFixed(1)} ${Y(0)} L${X(first.points[0][0]).toFixed(1)} ${Y(0)} Z`;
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
        <path d={area} className={first.tone ? `area tone-${first.tone}` : "area"} />
        {spec.series.map((s, i) => <path key={s.name} d={path(s.points)} className={lineClass(i)} />)}
        {spec.mark && (
          <g className="mark">
            <line x1={markX} x2={markX} y1={pad.top} y2={H - pad.bottom} />
            <text x={markX > W * 0.7 ? markX - fs * 0.4 : markX + fs * 0.4} y={pad.top - fs * 0.5} textAnchor={markX > W * 0.7 ? "end" : "start"} fontSize={fs}>{spec.mark.label}</text>
          </g>
        )}
      </svg>
      <div className="chart-foot">
        <span>{spec.x_label}</span>
        {spec.series.length > 1 && (
          <span className="legend">
            {spec.series.map((s, i) => <span key={s.name}><i className={keyClass(i)} aria-hidden="true" />{s.name}</span>)}
          </span>
        )}
      </div>
    </figure>
  );
}
