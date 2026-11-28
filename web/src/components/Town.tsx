// The home page drawing: a small Indian town where each building opens a situation.
// Plots and vehicles are painted back to front by depth (x + y).

import { useEffect, useLayoutEffect, useRef, useState, type ReactNode, type RefObject } from "react";
import { SITUATIONS } from "../situations";
import { Auto, Box, Bus, C, Car, K, Lamp, Plot, pt, S, SCENES } from "./iso";

interface Spot { id: string; i: number; j: number; label: [number, number, number] }

// i runs down-right, j runs down-left.
const SPOTS: Spot[] = [
  { id: "first-salary", i: 0, j: 0, label: [4, 4, S + 9.2] },
  { id: "loan", i: 1, j: 0, label: [4, 3.8, S + 5.3] },
  { id: "hospital", i: 0, j: 1, label: [3.9, 3.6, S + 5.9] },
  { id: "home", i: 2, j: 0, label: [3.5, 4.2, S + 5.8] },
  { id: "scam", i: 1, j: 1, label: [4.1, 3.5, S + 8.1] },
  { id: "emi-offer", i: 0, j: 2, label: [4, 3.5, S + 4.5] },
  { id: "parents", i: 2, j: 1, label: [3.75, 3.75, S + 3.7] },
  { id: "policy", i: 1, j: 2, label: [4.1, 4.2, S + 5.3] },
  { id: "save", i: 2, j: 2, label: [4, 4.15, S + 7.1] },
];

const STEP = 11; // plot 8 + road 3

// Traffic on the roads between plots, with the depth used for painting order.
const TRAFFIC: [number, ReactNode][] = [
  [11.9, <Auto key="a1" x={2.6} y={8.4} />],
  [26.6, <Car key="c1" x={14.2} y={10.1} />],
  [36.9, <Auto key="a2" x={26} y={8.4} />],
  [21.6, <Car key="c2" x={1.4} y={19.5} color="#f6c53a" />],
  [45.4, <Bus key="b1" x={19.5} y={24} />],
  [44.6, <Auto key="a3" x={23.6} y={20.3} />],
  [24.3, <Bus key="b2" x={8.7} y={12} />],
];
const LAMPS: [number, number][] = [[8.4, 2], [19.4, 13.2], [2, 19.3], [13.2, 21.6], [30.3, 9]];

const VIEW = { x: -600, y: -175, w: 1200, h: 765 };
const pct = ([x, y]: [number, number]) => ({ left: `${((x - VIEW.x) / VIEW.w) * 100}%`, top: `${((y - VIEW.y) / VIEW.h) * 100}%` });

// The demo: a cursor visits these buildings once, to show that each one opens something.
const TOUR = ["hospital", "scam", "loan"];
const aim = (id: string) => {
  const s = SPOTS.find((x) => x.id === id)!;
  return pct(pt(s.i * STEP + 4.2, s.j * STEP + 4.6, S + 1.6));
};

// The buildings finish rising about 1.6 s after the town appears (see the "build" animation).
const BUILT_MS = 1900;

/**
 * Plays the tour once, on screens with a mouse, unless the person prefers less motion.
 * It starts when the town is on screen in a visible tab, and stops for good as soon as
 * the person moves their own mouse over the town.
 */
function useTour(town: RefObject<HTMLDivElement | null>, stop: boolean) {
  const [at, setAt] = useState<{ left: string; top: string }>({ left: "84%", top: "92%" });
  const [visible, setVisible] = useState(false);
  const [showing, setShowing] = useState<string | null>(null);
  const timers = useRef<number[]>([]);
  const stopped = useRef(stop);
  stopped.current = stop;

  useEffect(() => {
    const el = town.current;
    const able = window.matchMedia("(hover: hover) and (pointer: fine)").matches && !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!el || !able) return;
    const born = performance.now();
    let played = false;
    const later = (ms: number, fn: () => void) => timers.current.push(window.setTimeout(() => { if (!stopped.current) fn(); }, ms));
    const play = () => {
      if (played || stopped.current) return;
      played = true;
      let t = Math.max(400, BUILT_MS - (performance.now() - born));
      later(t, () => setVisible(true));
      TOUR.forEach((id) => {
        t += 300;
        later(t, () => { setShowing(null); setAt(aim(id)); });
        t += 950;
        later(t, () => setShowing(id));
        t += 1700;
      });
      later(t, () => { setShowing(null); setVisible(false); });
    };
    // Play once at least half the town is on screen in a visible tab. Checked on a timer and on
    // scroll, so it does not depend on when the browser repaints.
    const tryPlay = () => {
      if (played || document.visibilityState !== "visible") return;
      const r = el.getBoundingClientRect();
      const seen = Math.min(r.bottom, window.innerHeight) - Math.max(r.top, 0);
      if (r.height && seen >= r.height * 0.5) play();
    };
    const first = window.setTimeout(tryPlay, 60);
    window.addEventListener("scroll", tryPlay, { passive: true });
    document.addEventListener("visibilitychange", tryPlay);
    return () => {
      clearTimeout(first);
      window.removeEventListener("scroll", tryPlay);
      document.removeEventListener("visibilitychange", tryPlay);
      timers.current.forEach(clearTimeout);
      timers.current = [];
    };
  }, [town]);

  useEffect(() => {
    if (!stop) return;
    timers.current.forEach(clearTimeout);
    timers.current = [];
    setShowing(null);
    setVisible(false);
  }, [stop]);
  return { at, visible, showing };
}

export function Town() {
  const box = useRef<HTMLDivElement>(null);
  const [hovered, setHovered] = useState<string | null>(null);
  // Only real mouse movement counts. Browsers also send hover events when the page loads
  // or scrolls under a resting mouse; those must not cancel the tour or pick a building.
  const [moved, setMoved] = useState(false);
  const tour = useTour(box, moved);
  const active = moved ? hovered : tour.showing;
  const spot = SPOTS.find((s) => s.id === active);
  let tip: { left: string; top: string; text: string } | null = null;
  if (spot) {
    tip = { ...pct(pt(spot.i * STEP + spot.label[0], spot.j * STEP + spot.label[1], spot.label[2])), text: SITUATIONS[spot.id].title };
  }
  const road = (a: [number, number], b: [number, number]) => <line className="road" x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} />;

  const layers: [number, ReactNode][] = [
    ...TRAFFIC,
    ...LAMPS.map(([x, y], n): [number, ReactNode] => [x + y, <Lamp key={`l${n}`} x={x} y={y} />]),
    ...SPOTS.map((s, n): [number, ReactNode] => {
      const ox = s.i * STEP, oy = s.j * STEP;
      const sit = SITUATIONS[s.id];
      return [ox + oy + 8, (
        <a key={s.id} href={`#/s/${s.id}`} aria-label={sit.title} className={active === s.id ? "spot on" : "spot"} style={{ ["--n" as string]: n }}
          onMouseEnter={() => setHovered(s.id)} onMouseLeave={() => setHovered(null)} onFocus={() => { setMoved(true); setHovered(s.id); }} onBlur={() => setHovered(null)}>
          <Plot ox={ox} oy={oy} />
          <g className="lift">{SCENES[s.id](ox, oy)}</g>
        </a>
      )];
    }),
  ];
  layers.sort((a, b) => a[0] - b[0]);

  return (
    <div className="town" ref={box} onPointerMove={(e) => { if (e.pointerType === "mouse" && (e.movementX || e.movementY)) setMoved(true); }}>
      <svg viewBox={`${VIEW.x} ${VIEW.y} ${VIEW.w} ${VIEW.h}`} role="group" aria-label="A town. Each building opens a situation.">
        <Box x={-1.5} y={-1.5} z={-0.9} w={33} d={33} h={0.9} top={C.road} left={C.groundLeft} right={C.groundRight} />
        {[9.5, 20.5].map((v) => <g key={v}>{road(pt(v, -1.5), pt(v, 31.5))}{road(pt(-1.5, v), pt(31.5, v))}</g>)}
        {layers.map(([, node]) => node)}
      </svg>
      {tip && <span className="town-tip" style={{ left: tip.left, top: tip.top }} aria-hidden="true">{tip.text}</span>}
      <span className={tour.visible ? "town-cursor on" : "town-cursor"} style={tour.at} aria-hidden="true">
        <svg width="30" height="34" viewBox="0 0 30 34">
          <path d="M10.5 2.5a2.5 2.5 0 0 1 5 0v10.2l1.1-.2a2.4 2.4 0 0 1 2.9 1.8l.1.3 1-.1a2.4 2.4 0 0 1 2.7 1.9l1.2-.1a2.4 2.4 0 0 1 2.6 2.4v5.3c0 5.2-3.7 9.3-9.1 9.3h-1.8c-3 0-5.3-1.3-7-3.8L3.3 21a2.5 2.5 0 0 1 3.9-3.1l3.3 3.2z"
            fill="#ffffff" stroke="#13282b" strokeWidth="1.6" strokeLinejoin="round" />
        </svg>
        {tour.showing && <i className="town-ping" />}
      </span>
    </div>
  );
}

/** One situation's drawing on its own plot, for the situation cards. */
export function Mini({ id }: { id: string }) {
  const draw = SCENES[id];
  const all = useRef<SVGGElement>(null);
  const [box, setBox] = useState(`${-9 * K} ${-10.6 * K} ${18 * K} ${19.6 * K}`);
  // Fit the view to the drawing, so a low scene fills its card as well as a tall one.
  useLayoutEffect(() => {
    const b = all.current?.getBBox();
    if (!b || !b.width) return;
    const pad = 10;
    setBox(`${(b.x - pad).toFixed(1)} ${(b.y - pad).toFixed(1)} ${(b.width + 2 * pad).toFixed(1)} ${(b.height + 2 * pad).toFixed(1)}`);
  }, [id]);
  if (!draw) return null;
  return (
    <svg className="mini" viewBox={box} aria-hidden="true" focusable="false">
      <g ref={all}>
        <Plot ox={0} oy={0} />
        <g className="lift">{draw(0, 0)}</g>
      </g>
    </svg>
  );
}
