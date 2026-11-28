// Isometric drawing kit for the home page: boxes, roofs, trees, people, vehicles, and one
// small scene per situation. Ground units: x runs down-right, y runs down-left, z is up.

import type { ReactNode } from "react";

export const K = 18; // pixels per ground unit
export const S = 0.5; // height of a plot

export const C = {
  top: "#ffffff",
  left: "#e9f1f0",
  right: "#d3e4e2",
  road: "#dde5e4",
  groundLeft: "#cfdcda",
  groundRight: "#bccfcc",
  plotTop: "#fdfbf6",
  plotLeft: "#f1e8d6",
  plotRight: "#e3d5bb",
  peacock: "#0b6b70",
  peacockDark: "#08545a",
  glass: "#bcdcd9",
  glassDark: "#8cc2be",
  marigold: "#f4a51c",
  marigoldDark: "#d98b0b",
  coral: "#e4674f",
  coralDark: "#c4503b",
  coralLight: "#f2957f",
  leaf: "#8fcbb4",
  plaster: "#f8f0e2",
  plasterDark: "#ebdfc9",
  red: "#c8372d",
  green: "#1f8a5b",
  autoGreen: "#2f8f4e",
  autoGreenDark: "#21703b",
  autoYellow: "#f6c53a",
  autoYellowDark: "#dca61b",
  wood: "#b98a5a",
  woodDark: "#97693f",
  wheel: "#24474a",
};

type Pt = [number, number];
export const pt = (x: number, y: number, z = 0): Pt => [(x - y) * K, ((x + y) * K) / 2 - z * K];
export const P = (x: number, y: number, z = 0) => pt(x, y, z).map((v) => v.toFixed(1)).join(",");
export const poly = (...ps: string[]) => ps.join(" ");

/** Transform for flat 2D art on the face y = Y (it faces down-left). Origin at (x, Y, z). */
const onLeft = (x: number, Y: number, z: number) => { const [a, b] = pt(x, Y, z); return `matrix(1 0.5 0 1 ${a.toFixed(1)} ${b.toFixed(1)})`; };

interface BoxProps { x: number; y: number; z?: number; w: number; d: number; h: number; top?: string; left?: string; right?: string }

export function Box({ x, y, z = 0, w, d, h, top = C.top, left = C.left, right = C.right }: BoxProps) {
  return (
    <g>
      <polygon points={poly(P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h))} fill={right} />
      <polygon points={poly(P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h))} fill={left} />
      <polygon points={poly(P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h))} fill={top} />
    </g>
  );
}

/** A rectangle on the face y = Y: from x a to b, height z c to e. */
const LeftRect = ({ Y, a, b, c, e, fill }: { Y: number; a: number; b: number; c: number; e: number; fill: string }) =>
  <polygon points={poly(P(a, Y, c), P(b, Y, c), P(b, Y, e), P(a, Y, e))} fill={fill} />;
/** A rectangle on the face x = X: from y a to b, height z c to e. */
const RightRect = ({ X, a, b, c, e, fill }: { X: number; a: number; b: number; c: number; e: number; fill: string }) =>
  <polygon points={poly(P(X, a, c), P(X, b, c), P(X, b, e), P(X, a, e))} fill={fill} />;
/** A rectangle lying flat at height z. */
const FlatRect = ({ x0, x1, y0, y1, z, fill }: { x0: number; x1: number; y0: number; y1: number; z: number; fill: string }) =>
  <polygon points={poly(P(x0, y0, z), P(x1, y0, z), P(x1, y1, z), P(x0, y1, z))} fill={fill} />;

const seg = (a: Pt, b: Pt, cls?: string) => <line className={cls} x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} />;

type TreeKind = "leaf" | "gold" | "coral";
const CROWN: Record<TreeKind, string> = { leaf: C.leaf, gold: C.marigold, coral: C.coral };

/** Neem by default; amaltas (gold) and gulmohar (coral) for colour. */
export function Tree({ x, y, kind = "leaf" }: { x: number; y: number; kind?: TreeKind }) {
  const [bx, by] = pt(x, y, S);
  const [cx, cy] = pt(x, y, S + 1.75);
  return (
    <g>
      <ellipse cx={bx} cy={by} rx={K * 0.85} ry={K * 0.42} fill="#173033" opacity={0.08} stroke="none" />
      <line x1={bx} y1={by} x2={bx} y2={cy + K * 0.5} />
      <circle cx={cx} cy={cy} r={K * 0.78} fill={CROWN[kind]} />
    </g>
  );
}

export function Person({ x, y, z = S, color = C.peacock, small = false }: { x: number; y: number; z?: number; color?: string; small?: boolean }) {
  const [bx, by] = pt(x, y, z);
  const f = small ? 0.7 : 1;
  return (
    <g>
      <path d={`M${bx - 3.2 * f} ${by} L${bx - 3.7 * f} ${by - 9 * f} Q${bx} ${by - 12.5 * f} ${bx + 3.7 * f} ${by - 9 * f} L${bx + 3.2 * f} ${by} Z`} fill={color} />
      <circle cx={bx} cy={by - 14.5 * f} r={3 * f} fill="#c48a5c" />
    </g>
  );
}

function Lamp({ x, y }: { x: number; y: number }) {
  const [bx, by] = pt(x, y, S);
  return (
    <g>
      <line x1={bx} y1={by} x2={bx} y2={by - 34} />
      <path d={`M${bx} ${by - 34} q7 -1 9 4`} fill="none" />
      <circle cx={bx + 9} cy={by - 29} r={2.6} fill={C.marigold} />
    </g>
  );
}

const Wheel = ({ at }: { at: Pt }) => <circle cx={at[0]} cy={at[1]} r={3.2} fill={C.wheel} />;

/** Auto-rickshaw, facing along x. */
export function Auto({ x, y }: { x: number; y: number }) {
  return (
    <g>
      <Box x={x} y={y} z={0.12} w={1.3} d={0.75} h={0.45} top={C.autoGreen} left={C.autoGreen} right={C.autoGreenDark} />
      <Box x={x + 0.05} y={y} z={0.57} w={0.95} d={0.75} h={0.55} top={C.autoYellow} left={C.autoYellow} right={C.autoYellowDark} />
      <Wheel at={pt(x + 0.3, y + 0.75, 0.12)} />
      <Wheel at={pt(x + 1.05, y + 0.75, 0.12)} />
    </g>
  );
}

/** City bus, facing along y. */
export function Bus({ x, y }: { x: number; y: number }) {
  const w = 1.15, d = 3.4;
  return (
    <g>
      <Box x={x} y={y} z={0.15} w={w} d={d} h={1.25} top="#f3f6f6" left={C.coral} right={C.coralDark} />
      <RightRect X={x + w} a={y + 0.3} b={y + d - 0.4} c={0.75} e={1.15} fill={C.glass} />
      <LeftRect Y={y + d} a={x + 0.15} b={x + w - 0.15} c={0.7} e={1.2} fill={C.glass} />
      <Wheel at={pt(x + w, y + 0.7, 0.15)} />
      <Wheel at={pt(x + w, y + d - 0.7, 0.15)} />
    </g>
  );
}

/** Car, facing along x. */
export function Car({ x, y, color = "#ffffff" }: { x: number; y: number; color?: string }) {
  return (
    <g>
      <Box x={x} y={y} z={0.12} w={1.6} d={0.8} h={0.42} top={color} left={color} right={C.right} />
      <Box x={x + 0.4} y={y + 0.06} z={0.54} w={0.8} d={0.68} h={0.36} top={C.glass} left={C.glass} right={C.glassDark} />
      <Wheel at={pt(x + 0.35, y + 0.8, 0.12)} />
      <Wheel at={pt(x + 1.25, y + 0.8, 0.12)} />
    </g>
  );
}

/** Gable roof. along "x": the ridge runs along x and the triangle faces down-right. */
function Roof({ x0, x1, y0, y1, h, rh, along, slope, back, end }: { x0: number; x1: number; y0: number; y1: number; h: number; rh: number; along: "x" | "y"; slope: string; back: string; end: string }) {
  if (along === "x") {
    const ym = (y0 + y1) / 2;
    return (
      <g>
        <polygon points={poly(P(x0, y0, h), P(x1, y0, h), P(x1, ym, h + rh), P(x0, ym, h + rh))} fill={back} />
        <polygon points={poly(P(x1, y0, h), P(x1, y1, h), P(x1, ym, h + rh))} fill={end} />
        <polygon points={poly(P(x0, y1, h), P(x1, y1, h), P(x1, ym, h + rh), P(x0, ym, h + rh))} fill={slope} />
      </g>
    );
  }
  const xm = (x0 + x1) / 2;
  return (
    <g>
      <polygon points={poly(P(x0, y0, h), P(x0, y1, h), P(xm, y1, h + rh), P(xm, y0, h + rh))} fill={back} />
      <polygon points={poly(P(x1, y0, h), P(x1, y1, h), P(xm, y1, h + rh), P(xm, y0, h + rh))} fill={slope} />
      <polygon points={poly(P(x0, y1, h), P(x1, y1, h), P(xm, y1, h + rh))} fill={end} />
    </g>
  );
}

export function Plot({ ox, oy }: { ox: number; oy: number }) {
  return <Box x={ox} y={oy} w={8} d={8} h={S} top={C.plotTop} left={C.plotLeft} right={C.plotRight} />;
}

// ---------- one scene per situation, each on an 8 x 8 plot ----------

function Office(ox: number, oy: number) {
  const rows = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0];
  return (
    <>
      <Box x={ox + 2} y={oy + 2} z={S} w={4} d={4} h={8.4} left={C.glass} right={C.glassDark} />
      {rows.map((r) => <LeftRect key={`l${r}`} Y={oy + 6} a={ox + 2.25} b={ox + 5.75} c={S + r} e={S + r + 0.45} fill={C.peacock} />)}
      {rows.map((r) => <RightRect key={`r${r}`} X={ox + 6} a={oy + 2.25} b={oy + 5.75} c={S + r} e={S + r + 0.45} fill={C.peacockDark} />)}
      <Box x={ox + 3} y={oy + 3} z={S + 8.4} w={2} d={2} h={0.6} />
      <Box x={ox + 3.1} y={oy + 6} z={S} w={1.8} d={0.9} h={1.1} left={C.peacock} right={C.peacockDark} />
      <Person x={ox + 2.4} y={oy + 7.3} color={C.coral} />
      <Person x={ox + 5.6} y={oy + 7.1} color={C.peacockDark} />
      <Tree x={ox + 1} y={oy + 7.1} />
      <Tree x={ox + 7.1} y={oy + 1} kind="gold" />
    </>
  );
}

function Bank(ox: number, oy: number) {
  const x0 = ox + 1.2, x1 = ox + 6.8, y0 = oy + 1.2, y1 = oy + 6.3, h = S + 3.7;
  return (
    <>
      <Box x={ox + 1} y={oy + 1} z={S} w={6} d={6.2} h={0.35} />
      <Box x={ox + 1.5} y={oy + 1.5} z={S + 0.35} w={5} d={3.6} h={2.9} />
      <LeftRect Y={oy + 5.1} a={ox + 3.4} b={ox + 4.6} c={S + 0.35} e={S + 1.9} fill={C.peacockDark} />
      {[1.85, 3.0, 4.6, 5.75].map((px) => (
        <Box key={px} x={ox + px} y={oy + 5.4} z={S + 0.35} w={0.42} d={0.42} h={2.9} left="#f6fafa" right="#dde9e8" />
      ))}
      <Box x={ox + 1.4} y={oy + 1.4} z={S + 3.25} w={5.2} d={4.9} h={0.45} />
      <g transform={onLeft(ox + 2.55, oy + 6.3, S + 3.33)}>
        <text className="sign" fontSize="8.5" letterSpacing="2.2" fill={C.peacockDark}>BANK</text>
      </g>
      <Roof x0={x0} x1={x1} y0={y0} y1={y1} h={h} rh={1.5} along="y" slope={C.peacock} back={C.peacockDark} end="#ffffff" />
      <g transform={onLeft((x0 + x1) / 2 - 0.36, y1, h + 0.22)}>
        <text className="sign" fontSize="15" fill={C.peacock}>₹</text>
      </g>
      <Person x={ox + 4.9} y={oy + 7.5} color={C.marigoldDark} />
      <Tree x={ox + 0.6} y={oy + 7.4} kind="gold" />
      <Tree x={ox + 7.4} y={oy + 7.4} />
    </>
  );
}

function Flats(ox: number, oy: number) {
  const floors = [0.6, 1.8, 3.0, 4.2];
  const hook = (z: number) => pt(ox + 6.6, oy + 5.4, z);
  return (
    <>
      <Box x={ox + 1.5} y={oy + 2} z={S} w={4} d={4.5} h={5.4} />
      {floors.map((f) => [1.9, 3.1, 4.3].map((c) => <LeftRect key={`${f}-${c}`} Y={oy + 6.5} a={ox + c} b={ox + c + 0.75} c={S + f} e={S + f + 0.75} fill={C.glass} />))}
      {floors.map((f) => [2.4, 3.6, 4.8].map((c) => <RightRect key={`r${f}-${c}`} X={ox + 5.5} a={oy + c} b={oy + c + 0.8} c={S + f} e={S + f + 0.75} fill={C.glassDark} />))}
      <Box x={ox + 1.5} y={oy + 2} z={S + 5.4} w={4} d={4.5} h={0.25} top="#f4f8f8" />
      <Box x={ox + 6.4} y={oy + 1} z={S} w={0.4} d={0.4} h={8.6} top={C.marigold} left={C.marigold} right={C.marigoldDark} />
      <Box x={ox + 6.4} y={oy - 0.6} z={S + 8.6} w={0.4} d={7.2} h={0.32} top={C.marigold} left={C.marigold} right={C.marigoldDark} />
      <Box x={ox + 6.25} y={oy + 0.85} z={S + 7.7} w={0.75} d={0.75} h={0.85} top={C.marigold} left={C.marigold} right={C.marigoldDark} />
      {seg(hook(S + 8.6), hook(S + 6.9))}
      <Box x={ox + 6.2} y={oy + 5} z={S + 6.4} w={0.8} d={0.8} h={0.5} left={C.glass} right={C.glassDark} />
      <Person x={ox + 2.2} y={oy + 7.4} color={C.peacock} />
      <Tree x={ox + 0.8} y={oy + 7.3} kind="coral" />
    </>
  );
}

function Hospital(ox: number, oy: number) {
  return (
    <>
      <Box x={ox + 1} y={oy + 1.5} z={S} w={6} d={4.5} h={3.6} />
      {[0.8, 2.1].map((r) => [1.4, 2.5, 4.9, 6.0].map((c) => <LeftRect key={`${r}-${c}`} Y={oy + 6} a={ox + c} b={ox + c + 0.7} c={S + r} e={S + r + 0.75} fill={C.glass} />))}
      {[0.8, 2.1].map((r) => [1.9, 3.0, 4.1, 5.2].map((c) => <RightRect key={`r${r}-${c}`} X={ox + 7} a={oy + c} b={oy + c + 0.6} c={S + r} e={S + r + 0.75} fill={C.glassDark} />))}
      <LeftRect Y={oy + 6} a={ox + 3.4} b={ox + 4.6} c={S} e={S + 1.3} fill={C.glass} />
      <Box x={ox + 3} y={oy + 6} z={S + 1.35} w={2} d={1.1} h={0.22} top={C.peacock} left={C.peacockDark} right={C.peacockDark} />
      <Box x={ox + 2.6} y={oy + 3.4} z={S + 3.6} w={2.6} d={0.35} h={2.1} />
      <g transform={onLeft(ox + 3.9, oy + 3.75, S + 4.65)}>
        <rect x={-9} y={-3} width={18} height={6} fill={C.green} stroke="none" />
        <rect x={-3} y={-9} width={6} height={18} fill={C.green} stroke="none" />
      </g>
      <Person x={ox + 5.4} y={oy + 7.3} color={C.coral} />
      <Person x={ox + 6.0} y={oy + 7.0} color={C.marigoldDark} />
      <Tree x={ox + 0.6} y={oy + 7.3} />
      <Tree x={ox + 7.3} y={oy + 7.3} kind="gold" />
    </>
  );
}

function Phone(ox: number, oy: number) {
  const [rx, ry] = pt(ox + 6.5, oy + 3.6, S + 7.6);
  const [wx, wy] = pt(ox + 1.7, oy + 3.6, S + 6.6);
  return (
    <>
      <Box x={ox + 1.4} y={oy + 2.8} z={S} w={5.4} d={1.5} h={0.25} />
      <Box x={ox + 2} y={oy + 3.2} z={S + 0.25} w={4.2} d={0.55} h={7.6} top="#2a4648" left="#1b3335" right="#2f4f51" />
      <g transform={onLeft(ox + 2.25, oy + 3.75, S + 7.6)}>
        <rect x={0} y={0} width={67} height={128} rx={5} fill="#f7fbfb" />
        <circle cx={33.5} cy={6} r={1.8} fill="#1b3335" stroke="none" />
        <circle cx={33.5} cy={38} r={14} fill="#dbeae8" />
        <circle cx={33.5} cy={34} r={5} fill={C.glassDark} stroke="none" />
        <path d="M24.5 47 a9 7 0 0 1 18 0 z" fill={C.glassDark} stroke="none" />
        <rect x={16} y={60} width={35} height={4} rx={2} fill="#9fb8b6" stroke="none" />
        <rect x={22} y={68} width={23} height={3} rx={1.5} fill="#c4d6d4" stroke="none" />
        <circle cx={18} cy={104} r={8} fill={C.red} />
        <circle cx={49} cy={104} r={8} fill={C.green} />
        <rect x={24} y={122} width={19} height={1.6} rx={0.8} fill="#1b3335" stroke="none" />
      </g>
      <path className="ring" d={`M${wx - 6} ${wy - 10} q-7 10 0 20 M${wx - 14} ${wy - 16} q-11 16 0 32`} fill="none" stroke={C.peacock} />
      <g transform={`translate(${rx.toFixed(1)} ${ry.toFixed(1)})`}>
        <path d="M-6 13 L-14 24 L3 15 Z" fill={C.red} />
        <circle r={16} fill={C.red} />
        <rect x={-2} y={-9} width={4} height={11} rx={2} fill="#fff" stroke="none" />
        <circle cy={7} r={2.4} fill="#fff" stroke="none" />
      </g>
      <Person x={ox + 4.6} y={oy + 6.2} color={C.marigoldDark} />
      <Tree x={ox + 0.8} y={oy + 7.2} kind="gold" />
      <Tree x={ox + 7.2} y={oy + 0.9} />
      <Tree x={ox + 7.2} y={oy + 7.2} kind="coral" />
    </>
  );
}

function House(ox: number, oy: number, roof: [string, string] = [C.coral, C.coralDark]) {
  const x0 = ox + 1.3, x1 = ox + 6.2, y0 = oy + 1.8, y1 = oy + 5.7;
  return (
    <>
      <Box x={ox + 1.5} y={oy + 2} z={S} w={4.5} d={3.5} h={2.2} left={C.plaster} right={C.plasterDark} />
      <LeftRect Y={oy + 5.5} a={ox + 2.4} b={ox + 3.2} c={S} e={S + 1.45} fill={C.peacockDark} />
      <LeftRect Y={oy + 5.5} a={ox + 3.9} b={ox + 5.2} c={S + 0.7} e={S + 1.55} fill={C.glass} />
      <RightRect X={ox + 6} a={oy + 2.9} b={oy + 4.0} c={S + 0.7} e={S + 1.55} fill={C.glassDark} />
      <Roof x0={x0} x1={x1} y0={y0} y1={y1} h={S + 2.2} rh={1.35} along="x" slope={roof[0]} back={roof[1]} end={C.plasterDark} />
    </>
  );
}

function ParentsHome(ox: number, oy: number) {
  const leg = (lx: number) => seg(pt(ox + lx, oy + 7.3, S), pt(ox + lx, oy + 7.3, S + 0.42));
  return (
    <>
      {House(ox, oy)}
      <Box x={ox + 1.9} y={oy + 6.8} z={S + 0.42} w={2} d={0.55} h={0.14} top={C.marigold} left={C.marigoldDark} right={C.marigoldDark} />
      <Box x={ox + 1.9} y={oy + 6.8} z={S + 0.56} w={2} d={0.12} h={0.5} top={C.marigold} left={C.marigold} right={C.marigoldDark} />
      {leg(2.0)}
      {leg(3.75)}
      <Person x={ox + 4.6} y={oy + 7.2} color="#ffffff" />
      <Person x={ox + 5.2} y={oy + 6.9} color={C.coral} />
      <Tree x={ox + 6.9} y={oy + 6.9} kind="gold" />
      <Tree x={ox + 6.9} y={oy + 1} />
    </>
  );
}

function FamilyHome(ox: number, oy: number) {
  return (
    <>
      {House(ox, oy, [C.peacock, C.peacockDark])}
      <Person x={ox + 2.4} y={oy + 7.0} color={C.peacock} />
      <Person x={ox + 3.1} y={oy + 7.3} color={C.marigold} small />
      <Person x={ox + 3.8} y={oy + 7.0} color={C.coral} />
      <Tree x={ox + 6.9} y={oy + 6.9} kind="coral" />
      <Tree x={ox + 6.9} y={oy + 1} />
    </>
  );
}

function Shop(ox: number, oy: number) {
  const stripes = [1.7, 2.45, 3.2, 3.95, 4.7, 5.45];
  return (
    <>
      <Box x={ox + 1.5} y={oy + 1.5} z={S} w={5} d={4} h={3} />
      <LeftRect Y={oy + 5.5} a={ox + 2} b={ox + 4.3} c={S + 0.35} e={S + 1.85} fill={C.glass} />
      <LeftRect Y={oy + 5.5} a={ox + 4.8} b={ox + 5.9} c={S} e={S + 1.9} fill={C.peacockDark} />
      {stripes.map((a, i) => (
        <g key={a}>
          <polygon points={poly(P(ox + a, oy + 5.5, S + 2.4), P(ox + a + 0.75, oy + 5.5, S + 2.4), P(ox + a + 0.75, oy + 6.6, S + 1.95), P(ox + a, oy + 6.6, S + 1.95))} fill={i % 2 ? "#ffffff" : C.marigold} />
          <LeftRect Y={oy + 6.6} a={ox + a} b={ox + a + 0.75} c={S + 1.7} e={S + 1.95} fill={i % 2 ? "#ffffff" : C.marigoldDark} />
        </g>
      ))}
      <Box x={ox + 1.9} y={oy + 4.9} z={S + 3} w={4.2} d={0.3} h={1.35} />
      <g transform={onLeft(ox + 2.25, oy + 5.2, S + 3.32)}>
        <text className="sign" fontSize="15.5" fill={C.peacock}>0% EMI</text>
      </g>
      <Person x={ox + 3.0} y={oy + 7.3} color={C.coral} />
      <Person x={ox + 3.7} y={oy + 7.5} color={C.peacock} />
      <Tree x={ox + 7.2} y={oy + 1.1} />
      <Tree x={ox + 0.8} y={oy + 7.2} kind="coral" />
    </>
  );
}

function Kiosk(ox: number, oy: number) {
  const [cx, cy] = pt(ox + 4.1, oy + 4.2, S + 3.9);
  const [, ay] = pt(ox + 4.1, oy + 4.2, S + 5.15);
  const rx = 2.5 * K * Math.SQRT2, ry = rx / 2;
  const e = (t: number): Pt => [cx + rx * Math.cos(t), cy + ry * Math.sin(t)];
  const parts = 6;
  const wedge = (i: number) => {
    const [x1, y1] = e((Math.PI * i) / parts);
    const [x2, y2] = e((Math.PI * (i + 1)) / parts);
    return `M${cx.toFixed(1)} ${ay.toFixed(1)} L${x1.toFixed(1)} ${y1.toFixed(1)} A${rx.toFixed(1)} ${ry.toFixed(1)} 0 0 1 ${x2.toFixed(1)} ${y2.toFixed(1)} Z`;
  };
  const [lx, ly] = e(Math.PI);
  const [rgx, rgy] = e(0);
  const [hx, hy] = pt(ox + 4.1, oy + 3.4, S + 1.75);
  return (
    <>
      <path d={`M${hx - 9} ${hy + 14} q0 -12 9 -12 q9 0 9 12 z`} fill={C.peacockDark} />
      <circle cx={hx} cy={hy - 4} r={5.5} fill="#c48a5c" />
      <Box x={ox + 2.8} y={oy + 3.9} z={S} w={2.6} d={1.1} h={1.15} left={C.peacock} right={C.peacockDark} />
      {seg(pt(ox + 4.1, oy + 4.2, S + 1.15), [cx, ay])}
      <path d={`M${lx.toFixed(1)} ${ly.toFixed(1)} L${cx.toFixed(1)} ${ay.toFixed(1)} L${rgx.toFixed(1)} ${rgy.toFixed(1)} A${rx.toFixed(1)} ${ry.toFixed(1)} 0 0 1 ${lx.toFixed(1)} ${ly.toFixed(1)} Z`} fill="#ffffff" />
      {Array.from({ length: parts }, (_, i) => i).filter((i) => i % 2 === 0).map((i) => <path key={i} d={wedge(i)} fill={C.marigold} />)}
      <Box x={ox + 5.9} y={oy + 5} z={S} w={1.7} d={0.2} h={3.1} />
      <g transform={onLeft(ox + 6.1, oy + 5.2, S + 2.4)}>
        <text className="sign" fontSize="17" fill={C.peacock}>8%*</text>
        <rect x={1} y={8} width={24} height={2} fill="#a9c3c1" stroke="none" />
        <rect x={1} y={13} width={17} height={2} fill="#a9c3c1" stroke="none" />
      </g>
      <Person x={ox + 3.6} y={oy + 6.6} color={C.coral} />
      <Tree x={ox + 1} y={oy + 7.2} />
      <Tree x={ox + 7.1} y={oy + 1} kind="gold" />
    </>
  );
}

function School(ox: number, oy: number) {
  const ax = ox + 4, ay = oy + 4.15, top = S + 4.4;
  const apex = P(ax, ay, S + 5.6);
  const [px, py] = pt(ax, ay, S + 5.6);
  return (
    <>
      <Box x={ox + 1} y={oy + 2} z={S} w={2.2} d={3.5} h={2.6} left={C.plaster} right={C.plasterDark} />
      <Box x={ox + 3.2} y={oy + 2.4} z={S} w={1.6} d={3.5} h={4.4} left={C.plaster} right={C.plasterDark} />
      <Box x={ox + 4.8} y={oy + 2} z={S} w={2.2} d={3.5} h={2.6} left={C.plaster} right={C.plasterDark} />
      {[1.3, 2.2].map((c) => <LeftRect key={c} Y={oy + 5.5} a={ox + c} b={ox + c + 0.6} c={S + 0.9} e={S + 1.8} fill={C.glass} />)}
      {[5.2, 6.1].map((c) => <LeftRect key={c} Y={oy + 5.5} a={ox + c} b={ox + c + 0.6} c={S + 0.9} e={S + 1.8} fill={C.glass} />)}
      {[2.5, 3.6, 4.7].map((c) => <RightRect key={c} X={ox + 7} a={oy + c} b={oy + c + 0.6} c={S + 0.9} e={S + 1.8} fill={C.glassDark} />)}
      <LeftRect Y={oy + 5.9} a={ox + 3.6} b={ox + 4.4} c={S} e={S + 1.4} fill={C.peacockDark} />
      <g transform={onLeft(ox + 4, oy + 5.9, S + 3.3)}>
        <circle r={7.5} fill="#ffffff" />
        <line x1={0} y1={0} x2={0} y2={-5} />
        <line x1={0} y1={0} x2={3.5} y2={1.5} />
      </g>
      <polygon points={poly(P(ox + 3.2, oy + 2.4, top), P(ox + 4.8, oy + 2.4, top), apex)} fill={C.coralDark} />
      <polygon points={poly(P(ox + 3.2, oy + 2.4, top), P(ox + 3.2, oy + 5.9, top), apex)} fill={C.coralDark} />
      <polygon points={poly(P(ox + 4.8, oy + 2.4, top), P(ox + 4.8, oy + 5.9, top), apex)} fill={C.coralDark} />
      <polygon points={poly(P(ox + 3.2, oy + 5.9, top), P(ox + 4.8, oy + 5.9, top), apex)} fill={C.coral} />
      <line x1={px} y1={py} x2={px} y2={py - 26} />
      <path d={`M${px} ${py - 26} l15 5 l-15 5 z`} fill={C.marigold} />
      <Person x={ox + 2.6} y={oy + 7.0} color={C.peacock} small />
      <Person x={ox + 3.2} y={oy + 7.3} color={C.coral} small />
      <Tree x={ox + 0.6} y={oy + 7.1} />
      <Tree x={ox + 7.4} y={oy + 7.1} kind="gold" />
    </>
  );
}

function CardStack(ox: number, oy: number) {
  const cards: [string, string][] = [[C.coral, C.coralDark], [C.marigold, C.marigoldDark], [C.peacock, C.peacockDark]];
  const n = cards.length - 1;
  const tx = ox + 1.6 + n * 0.35, ty = oy + 2.2 - n * 0.5, zt = S + n * 0.55 + 0.22;
  return (
    <>
      {cards.map(([f, dk], i) => (
        <Box key={f} x={ox + 1.6 + i * 0.35} y={oy + 2.2 - i * 0.5} z={S + i * 0.55} w={4.6} d={3} h={0.22} top={f} left={dk} right={dk} />
      ))}
      <FlatRect x0={tx + 0.5} x1={tx + 1.4} y0={ty + 0.6} y1={ty + 1.3} z={zt} fill="#f3d27a" />
      {seg(pt(tx + 0.5, ty + 2.2, zt), pt(tx + 3.9, ty + 2.2, zt), "card-line")}
      <Person x={ox + 5.6} y={oy + 7.0} color={C.marigoldDark} />
      <Tree x={ox + 1} y={oy + 7.1} kind="coral" />
      <Tree x={ox + 7.2} y={oy + 1} />
    </>
  );
}

function GiftBox(ox: number, oy: number) {
  const z = S + 3;
  const [bx, by] = pt(ox + 4, oy + 4, z);
  return (
    <>
      <Box x={ox + 2} y={oy + 2} z={S} w={4} d={4} h={3} top={C.coralLight} left={C.coral} right={C.coralDark} />
      <LeftRect Y={oy + 6} a={ox + 3.6} b={ox + 4.4} c={S} e={z} fill={C.marigold} />
      <RightRect X={ox + 6} a={oy + 3.6} b={oy + 4.4} c={S} e={z} fill={C.marigoldDark} />
      <FlatRect x0={ox + 2} x1={ox + 6} y0={oy + 3.6} y1={oy + 4.4} z={z} fill={C.marigold} />
      <FlatRect x0={ox + 3.6} x1={ox + 4.4} y0={oy + 2} y1={oy + 6} z={z} fill={C.marigold} />
      <ellipse cx={bx - 9} cy={by - 6} rx={10} ry={6} transform={`rotate(-20 ${bx - 9} ${by - 6})`} fill={C.marigold} />
      <ellipse cx={bx + 9} cy={by - 6} rx={10} ry={6} transform={`rotate(20 ${bx + 9} ${by - 6})`} fill={C.marigold} />
      <circle cx={bx} cy={by - 3} r={3.5} fill={C.marigoldDark} />
      <Tree x={ox + 0.8} y={oy + 7.2} />
      <Tree x={ox + 7.2} y={oy + 7.2} kind="gold" />
    </>
  );
}

function Clipboard(ox: number, oy: number) {
  const z = S + 0.25;
  const lines = [2.9, 3.7, 4.5, 5.3];
  return (
    <>
      <Box x={ox + 1.8} y={oy + 1.3} z={S} w={4.4} d={5.6} h={0.25} top={C.wood} left={C.woodDark} right={C.woodDark} />
      <FlatRect x0={ox + 2.2} x1={ox + 5.8} y0={oy + 1.9} y1={oy + 6.5} z={z} fill="#ffffff" />
      {lines.map((y) => (
        <g key={y}>
          <FlatRect x0={ox + 2.5} x1={ox + 2.9} y0={oy + y - 0.2} y1={oy + y + 0.2} z={z} fill={y < 4 ? C.peacock : "#ffffff"} />
          {seg(pt(ox + 3.2, oy + y, z), pt(ox + 5.4, oy + y, z), "paper-line")}
        </g>
      ))}
      <Box x={ox + 3.2} y={oy + 1.1} z={z} w={1.6} d={0.6} h={0.35} top={C.peacock} left={C.peacockDark} right={C.peacockDark} />
      <Tree x={ox + 7.1} y={oy + 1.2} />
      <Tree x={ox + 7.1} y={oy + 7.0} />
    </>
  );
}

/** Columns for the months so far and a dashed one for the month the model predicts. */
function Forecast(ox: number, oy: number) {
  const cols: [number, number][] = [[1.1, 1.4], [2.6, 2.3], [4.1, 3.1], [5.6, 4.2]];
  const y = oy + 3.1, base = S + 0.3;
  const tops = cols.map(([x, h]) => pt(ox + x + 0.55, y + 0.55, base + h));
  return (
    <>
      <Box x={ox + 0.7} y={oy + 2.6} z={S} w={6.6} d={2.1} h={0.3} />
      {cols.map(([x, h], i) => i === cols.length - 1 ? (
        <g key={x} className="ghost">
          <Box x={ox + x} y={y} z={base} w={1.1} d={1.1} h={h} top="#fffaf0" left="#fdebc8" right="#f9dca4" />
        </g>
      ) : <Box key={x} x={ox + x} y={y} z={base} w={1.1} d={1.1} h={h} top={C.glass} left={C.peacock} right={C.peacockDark} />)}
      <polyline className="trend" points={tops.map((p) => p.map((v) => v.toFixed(1)).join(",")).join(" ")} />
      {tops.map(([x, yy], i) => <circle key={i} cx={x} cy={yy} r={3.4} className="trend-dot" fill={i === tops.length - 1 ? C.marigold : "#ffffff"} />)}
      <Person x={ox + 2.0} y={oy + 6.9} color={C.coral} />
      <Person x={ox + 2.8} y={oy + 7.2} color={C.marigoldDark} />
      <Tree x={ox + 7.2} y={oy + 7.0} />
      <Tree x={ox + 7.1} y={oy + 1.4} kind="gold" />
    </>
  );
}

/** A tower with a board on the roof showing a rising line. */
function Exchange(ox: number, oy: number) {
  const rows = [1.0, 2.0, 3.0, 4.0, 5.0];
  const top = S + 6.4;
  return (
    <>
      <Box x={ox + 2} y={oy + 1.5} z={S} w={4} d={4} h={6.4} left={C.plaster} right={C.plasterDark} />
      {rows.map((r) => [2.35, 3.6, 4.85].map((c) => <LeftRect key={`${r}-${c}`} Y={oy + 5.5} a={ox + c} b={ox + c + 0.8} c={S + r} e={S + r + 0.55} fill={C.glass} />))}
      {rows.map((r) => [1.85, 3.1, 4.35].map((c) => <RightRect key={`r${r}-${c}`} X={ox + 6} a={oy + c} b={oy + c + 0.8} c={S + r} e={S + r + 0.55} fill={C.glassDark} />))}
      <LeftRect Y={oy + 5.5} a={ox + 3.5} b={ox + 4.5} c={S} e={S + 0.85} fill={C.peacockDark} />
      <Box x={ox + 2.4} y={oy + 4.3} z={top} w={0.25} d={0.25} h={0.7} />
      <Box x={ox + 5.35} y={oy + 4.3} z={top} w={0.25} d={0.25} h={0.7} />
      <Box x={ox + 2.0} y={oy + 4.4} z={top + 0.7} w={4.0} d={0.3} h={2.5} top="#e6efee" left={C.peacockDark} right="#0a4247" />
      <g transform={onLeft(ox + 2.0, oy + 4.7, top + 3.2)}>
        <polyline points="7,36 18,28 28,32 40,18 52,22 64,8" fill="none" stroke="#7ee0b0" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" />
        <circle cx={64} cy={8} r={3.5} fill="#7ee0b0" stroke="none" />
      </g>
      <Person x={ox + 2.5} y={oy + 7.2} color={C.peacock} />
      <Person x={ox + 5.2} y={oy + 7.0} color={C.coral} />
      <Tree x={ox + 0.8} y={oy + 7.2} kind="gold" />
      <Tree x={ox + 7.2} y={oy + 1.2} />
    </>
  );
}

/** The drawing for each situation, on a plot whose corner is (ox, oy). */
export const SCENES: Record<string, (ox: number, oy: number) => ReactNode> = {
  forecast: Forecast,
  invest: Exchange,
  hospital: Hospital,
  scam: Phone,
  death: Clipboard,
  debts: CardStack,
  loan: Bank,
  policy: Kiosk,
  "emi-offer": Shop,
  "first-salary": Office,
  bonus: GiftBox,
  save: School,
  home: Flats,
  family: FamilyHome,
  parents: ParentsHome,
};

export { Lamp };
