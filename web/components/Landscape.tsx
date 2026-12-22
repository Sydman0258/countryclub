import type { PlateVariant } from "@/lib/types";

/**
 * Illustrated landscape "plates". Each villa gets its own hour of the day and its own
 * ridgeline, generated deterministically from a seed so server and client always agree.
 * Real photographs from the API replace these automatically wherever they exist.
 */

type Palette = {
  sky: [string, string, string];
  sun: string;
  sunAt: [number, number];
  sunR: number;
  glow: number;
  layers: string[];
  stars: boolean;
  lit: boolean;
};

const PALETTES: Record<PlateVariant, Palette> = {
  dawn: {
    sky: ["#3b2a4f", "#b4688a", "#f5c08c"],
    sun: "#ffe7bd",
    sunAt: [900, 470],
    sunR: 52,
    glow: 0.55,
    layers: ["#a77a96", "#8a6483", "#6c4f73", "#503c63", "#38284c", "#241833"],
    stars: false,
    lit: true,
  },
  noon: {
    sky: ["#8fb0a9", "#c9dccf", "#eef2e2"],
    sun: "#fffbe8",
    sunAt: [760, 210],
    sunR: 40,
    glow: 0.5,
    layers: ["#b9c9b2", "#9bb294", "#7a9577", "#5c7858", "#425e41", "#2c442f"],
    stars: false,
    lit: false,
  },
  dusk: {
    sky: ["#1c1030", "#5b2c63", "#e08a62"],
    sun: "#ffc383",
    sunAt: [700, 520],
    sunR: 58,
    glow: 0.6,
    layers: ["#8a4f78", "#6c3d68", "#512e5a", "#3a2149", "#271636", "#170d22"],
    stars: true,
    lit: true,
  },
  night: {
    sky: ["#0d0819", "#1e1437", "#3f2d5e"],
    sun: "#f3eeff",
    sunAt: [900, 200],
    sunR: 34,
    glow: 0.28,
    layers: ["#3a2d57", "#2e2348", "#251b3b", "#1c1430", "#140e24", "#0b0715"],
    stars: true,
    lit: true,
  },
  mist: {
    sky: ["#aab4a9", "#d0d6c8", "#eceee2"],
    sun: "#fbf8ea",
    sunAt: [820, 300],
    sunR: 46,
    glow: 0.4,
    layers: ["#c8cfc0", "#aeb9a8", "#93a18f", "#76876f", "#586a55", "#3d4e3d"],
    stars: false,
    lit: false,
  },
};

const rng = (seed: number) => {
  let a = seed * 2654435761;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

const W = 1600;
const H = 900;
const LAYERS = 6;
const DEPTH = [0.34, 0.26, 0.18, 0.11, 0.06, 0.02];

function makeRidge(seed: number, i: number) {
  const r = rng(seed * 17 + i * 101);
  const base = 400 + i * 74;
  const far = i < 2;
  const comps = [
    { a: (far ? 62 : 38) * (0.7 + r() * 0.6), f: 0.0021 + r() * 0.0012, p: r() * 6.28 },
    { a: (far ? 34 : 22) * (0.7 + r() * 0.6), f: 0.0049 + r() * 0.002, p: r() * 6.28 },
    { a: (far ? 16 : 9) * (0.6 + r() * 0.8), f: 0.011 + r() * 0.005, p: r() * 6.28 },
  ];
  const y = (x: number) => base - comps.reduce((s, c) => s + c.a * Math.sin(x * c.f + c.p), 0);
  let d = `M-40,${H + 220}`;
  for (let x = -40; x <= W + 40; x += 16) d += ` L${x},${y(x).toFixed(1)}`;
  d += ` L${W + 40},${H + 220} Z`;
  return { y, d };
}

type Props = {
  variant: PlateVariant;
  seed: number;
  /** adds film grain; costs a little paint time so reserve it for large plates */
  grain?: boolean;
  /** tiny villa silhouette with a lit window */
  house?: boolean;
  className?: string;
  label?: string;
  sunAt?: [number, number];
};

export function Landscape({ variant, seed, grain = false, house = true, className, label, sunAt }: Props) {
  const p = { ...PALETTES[variant], sunAt: sunAt ?? PALETTES[variant].sunAt };
  const id = `ls-${variant}-${seed}`;
  const r = rng(seed);
  const ridges = Array.from({ length: LAYERS }, (_, i) => makeRidge(seed, i));

  // villa on the fourth ridge
  const hx = 360 + Math.floor(r() * 880);
  const hy = ridges[3].y(hx);
  const lit = p.lit ? "#f6c872" : p.layers[4];

  // orchard rows on the fifth ridge, tall cypress on the sixth
  const trees: { x: number; y: number; rx: number; ry: number; layer: number }[] = [];
  for (let x = 30; x < W; x += 26 + r() * 30) {
    if (r() < 0.28) continue;
    const ry = 13 + r() * 11;
    trees.push({ x, y: ridges[4].y(x) - ry * 0.55, rx: ry * 0.78, ry, layer: 4 });
  }
  for (let x = 70; x < W; x += 140 + r() * 260) {
    const ry = 40 + r() * 34;
    trees.push({ x, y: ridges[5].y(x) - ry * 0.7, rx: 9 + r() * 4, ry, layer: 5 });
  }

  const stars = p.stars
    ? Array.from({ length: 70 }, () => ({ x: r() * W, y: r() * 360, s: 0.6 + r() * 1.4, o: 0.25 + r() * 0.6 }))
    : [];

  return (
    <svg
      className={`landscape ${className ?? ""}`}
      viewBox={`0 0 ${W} ${H}`}
      preserveAspectRatio="xMidYMid slice"
      role={label ? "img" : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
      focusable="false"
    >
      <defs>
        <linearGradient id={`${id}-sky`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={p.sky[0]} />
          <stop offset="0.24" stopColor={p.sky[1]} />
          <stop offset="0.42" stopColor={p.sky[2]} />
          <stop offset="1" stopColor={p.sky[2]} />
        </linearGradient>
        <radialGradient id={`${id}-glow`}>
          <stop offset="0" stopColor={p.sun} stopOpacity={p.glow} />
          <stop offset="1" stopColor={p.sun} stopOpacity="0" />
        </radialGradient>
        {grain && (
          <filter id={`${id}-grain`} x="0" y="0" width="100%" height="100%">
            <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" stitchTiles="stitch" />
            <feColorMatrix type="saturate" values="0" />
          </filter>
        )}
      </defs>

      <rect x="-40" y="-40" width={W + 80} height={H + 300} fill={`url(#${id}-sky)`} />
      {stars.map((s, i) => (
        <circle key={i} cx={s.x} cy={s.y} r={s.s} fill="#fff" opacity={s.o} />
      ))}
      <circle cx={p.sunAt[0]} cy={p.sunAt[1]} r={p.sunR * 7} fill={`url(#${id}-glow)`} />
      <circle cx={p.sunAt[0]} cy={p.sunAt[1]} r={p.sunR} fill={p.sun} />

      {ridges.map((ridge, i) => (
        <g key={i} className="ls-layer" style={{ ["--d" as string]: DEPTH[i] }}>
          <path d={ridge.d} fill={p.layers[i]} />
          {trees
            .filter((t) => t.layer === i)
            .map((t, k) => (
              <ellipse key={k} cx={t.x} cy={t.y} rx={t.rx} ry={t.ry} fill={p.layers[i]} />
            ))}
          {house && i === 3 && (
            <g transform={`translate(${hx} ${hy})`}>
              <path d="M-34,2 L-34,-24 L-22,-24 L-22,-34 L34,-34 L34,2 Z" fill={p.layers[4]} />
              <path d="M-40,-24 L0,-50 L40,-34 L-22,-34 Z" fill={p.layers[5]} />
              <rect x="-4" y="-26" width="12" height="16" fill={lit} />
              <rect x="14" y="-26" width="9" height="16" fill={lit} opacity={p.lit ? 0.8 : 0.35} />
            </g>
          )}
        </g>
      ))}

      {grain && <rect width={W} height={H} filter={`url(#${id}-grain)`} opacity="0.1" style={{ mixBlendMode: "multiply" }} />}
    </svg>
  );
}
