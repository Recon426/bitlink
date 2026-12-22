// Procedural art for corrupted-data enemies. Each shape is painted in world units on a 2x
// canvas, then corrupted: torn scanlines, RGB split, dead pixels and a dark outline.
import { getGlitch, variantEl } from '../data/glitches.js';
import { registerSprite, hasArt } from './provider.js';

const RES = 2;
const PAL = {
  nature:   { a: '#4fae4a', b: '#24602c', c: '#a6e07e', x: '#b04ad8' },
  water:    { a: '#3a8dff', b: '#1a3f8a', c: '#a6dcff', x: '#ff2bd6' },
  fire:     { a: '#ff6a2b', b: '#9a2a14', c: '#ffc04a', x: '#7a2aff' },
  electric: { a: '#ffd23f', b: '#8a6a10', c: '#fff59a', x: '#ff2bd6' },
  earth:    { a: '#c08a50', b: '#6a4422', c: '#ecc68e', x: '#2bd6ff' },
  wind:     { a: '#bfeee8', b: '#5aa0b0', c: '#ffffff', x: '#ff2bd6' },
  light:    { a: '#ffe6a0', b: '#b8902a', c: '#ffffff', x: '#2b6bff' },
  dark:     { a: '#6a3aa8', b: '#22103e', c: '#c39aff', x: '#00f0ff' },
};
const EYE = '#ff2a4a', INK = '#0b0714';

function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
const hash = (str) => [...str].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);

// ---- tiny paint kit (units = world px; canvas is RES x) ----------------------
function kit(x) {
  const k = {
    r(a, b, w, h, c) { x.fillStyle = c; x.fillRect(a, b, w, h); },
    disc(cx, cy, r, c) { x.fillStyle = c; x.beginPath(); x.arc(cx, cy, r, 0, Math.PI * 2); x.fill(); },
    ell(cx, cy, rx, ry, c) { x.fillStyle = c; x.beginPath(); x.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2); x.fill(); },
    poly(pts, c) { x.fillStyle = c; x.beginPath(); pts.forEach(([a, b], i) => (i ? x.lineTo(a, b) : x.moveTo(a, b))); x.closePath(); x.fill(); },
    line(pts, c, w = 1) { x.strokeStyle = c; x.lineWidth = w; x.beginPath(); pts.forEach(([a, b], i) => (i ? x.lineTo(a, b) : x.moveTo(a, b))); x.stroke(); },
    // square "data" eye: white block, red pixel pupil looking forward (right)
    eye(cx, cy, s = 3, mad = false, col = EYE) { k.r(cx - s / 2, cy - s / 2, s, s, '#ffffff'); k.r(cx + s / 2 - s * 0.55, cy - s * 0.25, s * 0.5, s * 0.5, col); if (mad) k.poly([[cx - s / 2 - 0.5, cy - s / 2 - 1.5], [cx + s / 2 + 0.5, cy - s / 2 + 0.2], [cx + s / 2 + 0.5, cy - s / 2 - 0.6], [cx - s / 2 - 0.5, cy - s / 2 - 2.4]], INK); },
    checker(a, b, w, h, c, step = 2, clip) { x.fillStyle = c; for (let j = 0; j < h; j += step) for (let i = (j / step) % 2 ? step : 0; i < w; i += step * 2) if (!clip || clip(a + i, b + j)) x.fillRect(a + i, b + j, step / 2, step / 2); },
  };
  return k;
}

// ---- shapes. f = frame state { bob, phase, mode: idle|attack|hurt, lunge } ---------------
const SHAPES = {
  blob: { w: 34, h: 30, paint(k, P, f, g) {
    const cx = 17 + f.lunge, by = 29, h = 17 + (f.mode === 'attack' ? 2 : 0) - (f.mode === 'hurt' ? 3 : 0) + f.bob;
    const cookie = g.kind === 'cookie';
    if (cookie) for (let i = 0; i < 3; i++) { k.line([[cx - 6 + i * 6, by - 4], [cx - 9 + i * 6 + (f.phase % 2), by]], INK, 1.2); }
    k.ell(cx, by - h / 2 - (cookie ? 3 : 0), 14, h / 2, cookie ? '#c8904a' : P.a);
    k.ell(cx - 3, by - h * 0.62 - (cookie ? 3 : 0), 7, h * 0.22, cookie ? '#e0b070' : P.c);
    if (cookie) { for (const [a, b] of [[-7, -8], [3, -13], [8, -6], [-2, -5], [-9, -14]]) k.r(cx + a, by + b - 3, 2.5, 2.5, '#4a2a14'); }
    else { k.checker(cx - 12, by - h + 2, 24, h - 3, P.b, 2, (a, b) => (a - cx) ** 2 / 144 + (b - (by - h / 2)) ** 2 / ((h / 2) ** 2) < 0.8 && b > by - h * 0.4); for (let i = 0; i < 3; i++) k.r(cx - 8 + i * 7, by - 1, 1.5, 2 + ((i + f.phase) % 3), P.a); }
    k.eye(cx + 3, by - h * 0.62 - (cookie ? 3 : 0), 3.5, f.mode === 'attack'); k.eye(cx + 9, by - h * 0.6 - (cookie ? 3 : 0), 3, f.mode === 'attack');
    if (g.ring) { const ry = by - h - 7; for (let i = 0; i < 8; i++) { const a = (i / 8) * Math.PI * 2 + f.phase * 0.8; k.r(cx + Math.cos(a) * 5 - 1, ry + Math.sin(a) * 5 - 1, 2, 2, i === 0 ? '#ffffff' : P.c); } }
  } },
  worm: { w: 44, h: 26, paint(k, P, f) {
    const n = 6, segs = [];
    for (let i = 0; i < n; i++) { const t = i / (n - 1); segs.push([5 + t * 30 + f.lunge * t, 21 - Math.sin(t * 3.2 + f.phase * 0.9) * 4 - t * 4 + f.bob * t]); }
    segs.forEach(([a, b], i) => { const r = 4 + i * 0.5; k.disc(a, b, r, i % 2 ? P.a : P.b); k.r(a - r + 1, b + 1, r * 2 - 2, 1, '#3a7bd5'); if (i % 2) k.r(a - 1, b - r + 1, 2, 2, P.x); });
    const [hx, hy] = segs[n - 1];
    k.disc(hx + 3, hy - 1, 6, P.a); k.r(hx + 3, hy + 1 + (f.mode === 'attack' ? 0 : 1), 6, f.mode === 'attack' ? 3 : 1.5, INK);
    k.eye(hx + 3, hy - 3, 4, true);
  } },
  page: { w: 30, h: 34, paint(k, P, f, g) {
    const cx = 15 + f.lunge, top = 4 - f.bob + (f.mode === 'hurt' ? 2 : 0);
    if (g.kind === 'envelope') { // lost packet: envelope with flapping wings
      const wing = f.phase % 2 ? -4 : 1;
      k.poly([[cx - 8, top + 10], [cx - 18, top + 4 + wing], [cx - 15, top + 14]], P.c); k.poly([[cx + 8, top + 10], [cx + 17, top + 3 + wing], [cx + 14, top + 13]], P.c);
      k.r(cx - 10, top + 6, 20, 14, '#f4f6ff'); k.poly([[cx - 10, top + 6], [cx, top + 14], [cx + 10, top + 6]], P.b); k.r(cx - 10, top + 6, 20, 1, P.b);
      k.eye(cx - 3, top + 16, 3, f.mode === 'attack'); k.eye(cx + 4, top + 16, 3, f.mode === 'attack');
      for (let i = 0; i < 3; i++) k.r(cx - 6 + i * 5, 28 + (i + f.phase) % 3, 2, 2, P.x);
      return;
    }
    k.line([[cx - 4, top + 22], [cx - 5 - (f.phase % 2) * 2, 33]], INK, 1.5); k.line([[cx + 4, top + 22], [cx + 5 + (f.phase % 2) * 2, 33]], INK, 1.5);
    k.poly([[cx - 9, top], [cx + 5, top], [cx + 9, top + 4], [cx + 9, top + 22], [cx + 6, top + 20], [cx + 3, top + 23], [cx, top + 20], [cx - 3, top + 23], [cx - 6, top + 20], [cx - 9, top + 22]], '#f4f0e0');
    k.poly([[cx + 5, top], [cx + 9, top + 4], [cx + 5, top + 4]], '#c8c0a8');
    for (let i = 0; i < 4; i++) k.r(cx - 7, top + 10 + i * 2.5, 12 - (i % 2) * 4, 1, i === 2 ? '#3a7bd5' : '#9a9a9a');
    k.r(cx - 8, top + 3, 15, 5, P.a); k.eye(cx - 3, top + 5.5, 3, f.mode === 'attack'); k.eye(cx + 3, top + 5.5, 3, f.mode === 'attack');
  } },
  tree: { w: 64, h: 66, paint(k, P, f) {
    const cx = 32 + f.lunge * 0.5, sway = Math.sin(f.phase) * 1.5;
    for (let i = 0; i < 5; i++) k.line([[cx - 4 + i * 2, 54], [cx - 18 + i * 9 + sway, 64]], P.b, 2.5);
    const cols = ['#7a3a2a', '#2e5f9f', '#8a2a2a', '#5a3a7a', P.b];
    for (let j = 0; j < 7; j++) k.r(cx - 7, 54 - (j + 1) * 5, 14, 5, cols[j % 5]), k.r(cx - 7, 54 - (j + 1) * 5 + 2, 14, 1, '#e8d8a0');
    k.disc(cx + sway, 16, 18, P.b); k.disc(cx - 12 + sway, 22, 12, P.a); k.disc(cx + 12 + sway, 20, 12, P.a); k.disc(cx + sway, 10, 12, P.a);
    k.checker(cx - 18, 2, 36, 26, P.x, 3, (a, b) => (a - cx) ** 2 + (b - 16) ** 2 < 260 && ((a * 7 + b * 3) % 11 < 4));
    k.r(cx - 5, 30, 10, 7, INK); k.eye(cx, 33.5, 5, true); if (f.mode === 'attack') k.r(cx - 5, 40, 10, 3, EYE);
    for (let i = 0; i < 3; i++) k.line([[cx - 14 + i * 14 + sway, 28], [cx - 15 + i * 14 + sway + Math.sin(f.phase + i), 40 + i * 3]], '#3a7bd5', 1);
  } },
  swarm: { w: 40, h: 28, paint(k, P, f) {
    const fish = [[6, 8], [14, 4], [22, 9], [10, 16], [20, 18], [28, 13], [4, 22]];
    fish.forEach(([a, b], i) => { const dx = Math.sin(f.phase + i) * 2 + f.lunge, dy = Math.cos(f.phase * 1.3 + i) * 1.5; const X = a + dx, Y = b + dy;
      k.r(X, Y, 5, 3, i % 2 ? P.a : P.c); k.poly([[X, Y + 1.5], [X - 3, Y], [X - 3, Y + 3]], P.b); k.r(X + 3.5, Y + 0.5, 1, 1, INK); });
    const X = 28 + f.lunge, Y = 18 + f.bob; k.r(X, Y, 9, 6, P.a); k.r(X, Y + 4, 9, 2, P.b); k.poly([[X, Y + 3], [X - 5, Y], [X - 5, Y + 6]], P.b); k.eye(X + 6, Y + 2.5, 3, true);
  } },
  serpent: { w: 70, h: 64, paint(k, P, f, g) {
    const pts = []; for (let i = 0; i < 7; i++) { const t = i / 6; pts.push([8 + t * 40 + f.lunge * t, 54 - Math.sin(t * Math.PI * 1.5 + f.phase * 0.5) * 9 - t * 34]); }
    pts.forEach(([a, b], i) => {
      if (g.kind === 'cards') { k.r(a - 6, b - 5, 13, 10, '#1e1240'); k.r(a - 5, b - 4, 11, 8, '#2e2060'); k.disc(a - 2, b - 1, 1.8, [P.a, '#4fd6ff', '#ff5a8a'][i % 3]); k.r(a + 0.5, b - 2, 4, 0.8, '#b8a8e8'); k.r(a - 4, b + 2, 8, 0.8, '#8a7ac0'); }
      else { k.r(a - 6, b - 5, 13, 10, INK); k.r(a - 5, b - 4, 11, 8, i % 2 ? P.b : P.a); k.poly([[a - 1.5, b - 2], [a + 2.5, b], [a - 1.5, b + 2]], '#ffffff'); }
    });
    const [hx, hy] = pts[6];
    k.poly([[hx - 4, hy - 9], [hx + 12, hy - 6], [hx + 16, hy], [hx + 4, hy + 6], [hx - 4, hy + 6]], P.a);
    k.poly([[hx + 2, hy + (f.mode === 'attack' ? 1 : 3)], [hx + 16, hy + (f.mode === 'attack' ? 2 : 2)], [hx + 13, hy + (f.mode === 'attack' ? 9 : 5)], [hx + 2, hy + 6]], P.b);
    if (f.mode === 'attack') for (let i = 0; i < 3; i++) k.r(hx + 5 + i * 3.5, hy + 2, 1.5, 2, '#ffffff');
    k.r(hx - 2, hy - 10, 12, 2, P.x); k.eye(hx + 7, hy - 3, 4.5, true);
    if (g.kind !== 'cards') { k.r(hx - 2, hy + 8, 14, 1.5, '#4a5a7a'); k.r(hx - 2, hy + 8, 4 + (f.phase % 4) * 2.5, 1.5, '#ff3a3a'); }
  } },
  bubble: { w: 34, h: 36, paint(k, P, f) {
    const cx = 17 + f.lunge, top = 10 - f.bob;
    for (let i = 0; i < 4; i++) { const h = 6 + ((i + f.phase) % 3) * 2; k.poly([[cx - 10 + i * 6, top + 2], [cx - 7 + i * 6, top - h], [cx - 4 + i * 6, top + 2]], i % 2 ? P.a : P.c); }
    k.r(cx - 13, top, 26, 18, '#fff1e0'); k.r(cx - 13, top, 26, 2, P.c); k.poly([[cx - 6, top + 18], [cx - 10, top + 25], [cx, top + 18]], '#fff1e0');
    k.eye(cx - 4, top + 7, 4, true); k.eye(cx + 4, top + 7, 4, true);
    k.r(cx - 5, top + 12, 10, f.mode === 'attack' ? 4 : 2, INK);
    k.r(cx + 10, top + 3, 2, 6, EYE); k.r(cx + 10, top + 10, 2, 2, EYE);
    k.line([[cx - 8, top + 25], [cx - 10, 35]], INK, 1.3); k.line([[cx - 3, top + 21], [cx - 1, 35]], INK, 1.3);
  } },
  key: { w: 32, h: 32, paint(k, P, f) {
    const cx = 16 + f.lunge, top = 6 - f.bob + (f.mode === 'hurt' ? 2 : 0);
    k.line([[cx - 6, top + 20], [cx - 8 - (f.phase % 2) * 2, 31]], INK, 1.8); k.line([[cx + 6, top + 20], [cx + 8 + (f.phase % 2) * 2, 31]], INK, 1.8);
    k.poly([[cx - 13, top + 21], [cx + 13, top + 21], [cx + 11, top], [cx - 11, top]], P.b); k.poly([[cx - 10, top + 16], [cx + 10, top + 16], [cx + 9, top + 2], [cx - 9, top + 2]], '#3a2420');
    k.poly([[cx - 4, top + 8], [cx, top + 4], [cx + 4, top + 8]], P.c); k.r(cx - 2, top + 8, 4, 4, P.c); // up arrow
    k.r(cx + 6, top + 3, 2, 2, f.phase % 2 ? '#5ef08a' : '#1a5a2a');
    k.eye(cx - 5, top + 13, 3.5, true); k.eye(cx + 5, top + 13, 3.5, true);
    if (f.mode === 'attack') k.r(cx - 3, top + 17, 6, 2, EYE);
  } },
  tower: { w: 52, h: 68, paint(k, P, f, g) {
    const cx = 26 + f.lunge * 0.5, results = g.kind === 'results';
    for (let j = 0; j < 5; j++) { const off = results ? 0 : ((j % 3) - 1) * 3, y = 58 - (j + 1) * 10 + f.bob * (j / 5), w = 30 - j * 1.5;
      k.r(cx - w / 2 + off - 1, y - 1, w + 2, 10, INK); k.r(cx - w / 2 + off, y, w, 8, results ? '#ffffff' : '#4a1a1a');
      k.r(cx - w / 2 + off + 2, y + 2, w * 0.5, 1, results ? '#3a6ad0' : P.c); k.r(cx - w / 2 + off + 2, y + 4.5, w * 0.7, 1, results ? '#a8a29a' : '#ff8a4a88'); }
    for (let i = 0; i < 3; i++) k.line([[cx - 9 + i * 9, 58], [cx - 12 + i * 12, 67]], INK, 2.5);
    const hy = 2 + f.bob;
    if (results) { for (let i = 0; i < 14; i++) { const a = (i / 14) * Math.PI * 2 + f.phase * 0.3; k.r(cx + Math.cos(a) * 11 - 1, hy + 4 + Math.sin(a) * 4 - 1, 2, 2, P.b); } k.disc(cx, hy + 4, 5, '#ffffff'); k.disc(cx, hy + 4, 3, P.x); k.r(cx + 4, hy + 8, 6, 2, P.b); }
    else for (let i = 0; i < 5; i++) { const h = 6 + ((i + f.phase) % 3) * 3; k.poly([[cx - 12 + i * 6, hy + 8], [cx - 9 + i * 6, hy + 8 - h], [cx - 6 + i * 6, hy + 8]], i % 2 ? P.a : P.c); }
    k.eye(cx - 5, 15 + f.bob, 4.5, true, results ? P.x : EYE); k.eye(cx + 5, 15 + f.bob, 4.5, true, results ? P.x : EYE);
  } },
  bug: { w: 34, h: 32, paint(k, P, f, g) {
    const cx = 15 + f.lunge, cy = 15 + f.bob, up = f.phase % 2 === 0;
    const moth = g.kind === 'moth';
    if (moth) { k.poly([[cx, cy], [cx - 13, cy - (up ? 12 : 4)], [cx - 15, cy + 4]], '#f6f2e4'); k.poly([[cx, cy], [cx + 11, cy - (up ? 12 : 4)], [cx + 13, cy + 4]], '#f6f2e4'); for (let i = 0; i < 3; i++) { k.r(cx - 11 + i * 2, cy - 2 + i * 2, 6, 0.8, '#3a6ad0'); k.r(cx + 5, cy - 2 + i * 2, 6, 0.8, '#a8a29a'); } }
    else { x8(k, cx - 2, cy - 4, up, '#ffffff99'); x8(k, cx + 5, cy - 4, up, '#ffffff77'); }
    k.ell(cx, cy + 3, 9, 6, moth ? P.b : P.a); for (let i = 0; i < 3; i++) k.r(cx - 6 + i * 4, cy + 1, 2, 6, moth ? P.a : P.b);
    k.disc(cx + 9, cy + 1, 4.5, moth ? P.a : P.b); k.eye(cx + 10, cy, 3, true);
    for (let i = 0; i < 3; i++) k.line([[cx - 4 + i * 4, cy + 8], [cx - 6 + i * 4 + (f.phase % 2), cy + 14]], INK, 1);
    if (!moth) { k.disc(cx + 13, cy - 7, 4, '#ff3a5a'); k.r(cx + 12.5, cy - 10, 1.2, 3.5, '#ffffff'); k.r(cx + 12.5, cy - 5.6, 1.2, 1.2, '#ffffff'); }
    else { k.line([[cx + 10, cy - 3], [cx + 14, cy - 9]], INK, 0.8); k.line([[cx + 8, cy - 3], [cx + 9, cy - 10]], INK, 0.8); }
  } },
  angler: { w: 40, h: 34, paint(k, P, f) {
    const cx = 18 + f.lunge, cy = 20 + f.bob;
    k.line([[cx + 6, cy - 9], [cx + 12, cy - 18], [cx + 18, cy - 14]], P.b, 1.2);
    k.disc(cx + 18, cy - 13, 3 + (f.phase % 2), '#fff59a'); k.disc(cx + 18, cy - 13, 1.5, '#ffffff');
    k.poly([[cx - 16, cy - 7], [cx - 10, cy], [cx - 16, cy + 7]], P.b);
    k.ell(cx, cy, 13, 10, P.a); k.ell(cx - 2, cy + 4, 9, 4, P.c);
    k.poly([[cx + 2, cy + (f.mode === 'attack' ? -2 : 1)], [cx + 15, cy - 1], [cx + 14, cy + 8], [cx + 2, cy + 6]], INK);
    for (let i = 0; i < 4; i++) { k.poly([[cx + 4 + i * 3, cy + 1], [cx + 5.5 + i * 3, cy + 4], [cx + 7 + i * 3, cy + 1]], '#ffffff'); }
    k.eye(cx + 3, cy - 4, 4, true);
    k.line([[cx - 4, cy + 9], [cx - 6, cy + 13]], INK, 1.3); k.line([[cx + 2, cy + 9], [cx + 3, cy + 13]], INK, 1.3);
  } },
  parcel: { w: 34, h: 32, paint(k, P, f) {
    const cx = 17 + f.lunge, top = 10 - f.bob, open = f.mode === 'attack' ? 9 : 4 + (f.phase % 2) * 2;
    k.r(cx - 12, top + 4, 24, 18, P.a); k.r(cx - 12, top + 4, 24, 2, P.b); k.r(cx - 2, top + 4, 4, 18, '#e8d0a0');
    k.r(cx - 10, top + 8, 9, 5, '#f4f4f0'); k.r(cx - 9, top + 9.5, 6, 0.8, '#3a3a3a'); k.r(cx - 9, top + 11, 4, 0.8, '#3a3a3a');
    k.poly([[cx - 12, top + 4], [cx + 12, top + 4], [cx + 14, top + 4 - open], [cx - 10, top + 4 - open]], P.b);
    k.r(cx - 10, top + 2 - open / 2, 20, open / 2 + 2, INK);
    for (let i = 0; i < 6; i++) { k.poly([[cx - 10 + i * 3.4, top + 4], [cx - 8.3 + i * 3.4, top + 1.5], [cx - 6.6 + i * 3.4, top + 4]], '#ffffff'); }
    k.eye(cx + 3, top + 1 - open / 2, 2.5, true); k.eye(cx + 8, top + 1 - open / 2, 2.5, true);
    k.line([[cx - 8, top + 22], [cx - 10, 31]], INK, 1.6); k.line([[cx + 8, top + 22], [cx + 10, 31]], INK, 1.6);
  } },
  golem: { w: 60, h: 64, paint(k, P, f) {
    const cx = 30 + f.lunge * 0.6, b = f.bob;
    const box = (a, y, w, h, c) => { k.r(a - 0.5, y - 0.5, w + 1, h + 1, INK); k.r(a, y, w, h, c); k.r(a, y, w, 1.5, P.c); k.r(a + w / 2 - 1, y, 2, h, '#e8d0a0'); };
    box(cx - 14, 40 + b, 10, 12, P.b); box(cx + 4, 40 + b, 10, 12, P.b);
    k.disc(cx - 9, 56, 4, INK); k.disc(cx - 9, 56, 1.5, '#888'); k.disc(cx + 9, 56, 4, INK); k.disc(cx + 9, 56, 1.5, '#888');
    box(cx - 16, 18 + b, 32, 24, P.a);
    for (let i = 0; i < 4; i++) k.r(cx - 13 + i * 7, 26 + b, 1, 12, '#4a4f5a');
    box(cx - 26, 20 + b + (f.mode === 'attack' ? -6 : 0), 9, 18, P.b); box(cx + 17, 20 + b + (f.mode === 'attack' ? -8 : 0), 9, 18, P.b);
    box(cx - 9, 4 + b, 18, 14, P.a); k.eye(cx - 3, 11 + b, 4, true); k.eye(cx + 4, 11 + b, 4, true);
    k.r(cx - 10, 2 + b, 7, 3, '#e05a3a'); k.r(cx - 9, 2.8 + b, 1, 1.2, '#ffffff');
  } },
  wisp: { w: 34, h: 34, paint(k, P, f) {
    const cx = 17 + f.lunge, cy = 14 + f.bob;
    for (let i = 0; i < 10; i++) { const t = i / 10, a = t * 7 + f.phase * 0.7; k.disc(cx - 2 + Math.cos(a) * (2 + t * 6) - t * 6, cy + 6 + t * 12, 4 - t * 3, i % 2 ? P.a : P.c); }
    k.disc(cx, cy, 8, P.a); k.disc(cx - 2, cy - 2, 5, P.c);
    for (let i = 0; i < 2; i++) { const a0 = f.phase * 0.9 + i * Math.PI; const pts = []; for (let j = 0; j <= 6; j++) { const a = a0 + j * 0.3; pts.push([cx + Math.cos(a) * 13, cy + Math.sin(a) * 13]); } k.line(pts, P.b, 1.5); const [ex, ey] = pts[6]; k.disc(ex, ey, 1.5, P.b); }
    k.eye(cx + 1, cy, 3, true); k.eye(cx + 6, cy + 1, 2.5, true);
  } },
  cloudboss: { w: 72, h: 62, paint(k, P, f) {
    const cx = 36 + f.lunge * 0.5, cy = 22 + f.bob;
    for (const [a, b, r] of [[-18, 4, 11], [18, 4, 12], [-8, -6, 13], [9, -7, 12], [0, 6, 14]]) k.disc(cx + a, cy + b, r, '#e8f2fa');
    for (const [a, b, r] of [[-18, 7, 8], [18, 8, 8], [0, 10, 10]]) k.disc(cx + a, cy + b, r, '#b8cfe0');
    k.r(cx - 12, cy - 4, 24, 18, '#2a3448'); for (let j = 0; j < 4; j++) { k.r(cx - 10, cy - 2 + j * 4, 20, 3, '#3a4660'); for (let i = 0; i < 3; i++) k.r(cx - 8 + i * 3, cy - 1 + j * 4, 1.5, 1, (i + j + f.phase) % 3 ? '#5ef08a' : '#ff3a3a'); }
    k.eye(cx + 2, cy + 2, 4, true, '#00f0ff'); k.eye(cx + 8, cy + 2, 3.5, true, '#00f0ff');
    for (let i = 0; i < 3; i++) if ((i + f.phase) % 2 === 0 || f.mode === 'attack') { const X = cx - 16 + i * 16; k.line([[X, cy + 18], [X - 3, cy + 26], [X + 2, cy + 27], [X - 2, cy + 38]], '#ffe14a', 1.8); }
    for (let i = 0; i < 4; i++) k.r(cx - 22 + i * 13 + Math.sin(f.phase + i) * 2, 54 + (i % 2) * 3, 8, 1, P.b);
  } },
  eye: { w: 40, h: 40, paint(k, P, f, g) {
    const cx = 20 + f.lunge * 0.5, cy = 18 + f.bob, v = g.kind === 'void';
    if (v) { for (let i = 0; i < 20; i++) { const a = (i / 20) * Math.PI * 2 + f.phase * 0.4; if (i % 3) k.r(cx + Math.cos(a) * 17 - 1, cy + Math.sin(a) * 6 - 1, 3, 2, i % 2 ? P.c : '#00f0ff'); }
      k.disc(cx, cy, 13, '#000000'); k.disc(cx, cy, 11, '#05020c');
      for (let i = 0; i < 5; i++) { const a = i * 1.3 + 0.4; k.line([[cx + Math.cos(a) * 6, cy + Math.sin(a) * 6], [cx + Math.cos(a) * 12, cy + Math.sin(a) * 12 + 1]], P.c, 0.8); }
      k.disc(cx + 2, cy, f.mode === 'attack' ? 4 : 3, '#ffffff'); k.disc(cx + 2, cy, 1.5, P.x);
      return; }
    k.disc(cx, cy, 12, INK); k.disc(cx, cy, 11, '#f8f8f0');
    k.checker(cx - 11, cy - 11, 22, 22, '#9aa0b0', 1, (a, b) => (((a - cx + 11) % 5.5 < 0.6) || ((b - cy + 11) % 5.5 < 0.6)) && (a - cx) ** 2 + (b - cy) ** 2 < 110);
    k.disc(cx + 3, cy, 5.5, P.b); k.disc(cx + 3, cy, 3, f.mode === 'attack' ? '#ff2a4a' : '#101018'); k.r(cx + 4, cy - 2, 1.5, 1.5, '#ffffff');
    const w = f.phase % 2 ? 2 : -2;
    k.poly([[cx - 10, cy - 4], [cx - 20, cy - 10 + w], [cx - 18, cy + 2]], P.a); k.poly([[cx + 10, cy - 6], [cx + 19, cy - 13 + w], [cx + 19, cy]], P.a);
    k.r(cx - 1, cy + 12, 2, 6, P.b); k.r(cx - 5, 34, 10, 2, P.b);
  } },
  ghost: { w: 32, h: 36, paint(k, P, f) {
    const cx = 15 + f.lunge, top = 3 + f.bob;
    const pts = [[cx - 11, top + 12]]; for (let i = 0; i <= 6; i++) pts.push([cx - 11 + i * 3.7, top + 29 + ((i + f.phase) % 2 ? 3 : 0)]);
    pts.push([cx + 11, top + 12]); k.disc(cx, top + 12, 11, P.a); k.poly(pts, P.a);
    k.r(cx - 10, top + 16, 20, 7, P.b);
    const d = (n, X) => { const g = { 4: ['#.#', '#.#', '###', '..#', '..#'], 0: ['###', '#.#', '#.#', '#.#', '###'] }[n]; g.forEach((row, j) => [...row].forEach((c, i) => c === '#' && k.r(X + i * 1.2, top + 17 + j * 1.2, 1.2, 1.2, P.c))); };
    d(4, cx - 8); d(0, cx - 2); d(4, cx + 4);
    k.eye(cx - 3, top + 9, 4, f.mode === 'attack', '#00f0ff'); k.eye(cx + 5, top + 9, 4, f.mode === 'attack', '#00f0ff');
  } },
  window: { w: 36, h: 36, paint(k, P, f) {
    const cx = 18 + f.lunge, top = 4 + f.bob;
    const pts = []; for (let i = 0; i <= 5; i++) pts.push([cx - 12 + i * 4.8, top + 28 + ((i + f.phase) % 2 ? 4 : 0)]);
    k.poly([[cx - 12, top + 20], ...pts, [cx + 12, top + 20]], P.b);
    k.r(cx - 14, top, 28, 24, INK); k.r(cx - 13, top + 1, 26, 22, P.a); k.r(cx - 13, top + 1, 26, 5, P.c);
    k.r(cx + 7, top + 2, 5, 3, '#ff3a5a'); k.line([[cx + 8, top + 2.5], [cx + 11, top + 4.5]], '#ffffff', 0.8); k.line([[cx + 11, top + 2.5], [cx + 8, top + 4.5]], '#ffffff', 0.8);
    k.r(cx - 11, top + 2.5, 10, 1.5, '#ffffff99');
    k.eye(cx - 4, top + 12, 4.5, true, '#00f0ff'); k.eye(cx + 5, top + 12, 4.5, true, '#00f0ff');
    k.r(cx - 6, top + 18, 12, f.mode === 'attack' ? 4 : 1.5, INK);
  } },
};
function x8(k, a, b, up, c) { k.ell(a, b - (up ? 4 : 1), 4, up ? 6 : 3, c); }

// ---- corruption post-process (operates on real pixels) ------------------------
function corrupt(cv, R, amt, P, hurt) {
  const x = cv.getContext('2d'), w = cv.width, h = cv.height;
  let img = x.getImageData(0, 0, w, h), d = img.data;
  const A = (i, j) => (i < 0 || j < 0 || i >= w || j >= h ? 0 : d[(j * w + i) * 4 + 3]);
  // dark outline (2px = 1 world px)
  const out = new Uint8ClampedArray(d);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    if (A(i, j) > 40) continue;
    let near = false; for (let dj = -2; dj <= 2 && !near; dj++) for (let di = -2; di <= 2; di++) if (Math.abs(di) + Math.abs(dj) <= 2 && A(i + di, j + dj) > 120) { near = true; break; }
    if (near) { const o = (j * w + i) * 4; out[o] = 11; out[o + 1] = 7; out[o + 2] = 20; out[o + 3] = 255; }
  }
  img = new ImageData(out, w, h); d = img.data;
  // dead pixels and static inside the body
  const dead = Math.floor(6 + amt * 30);
  for (let n = 0; n < dead; n++) { const i = Math.floor(R() * w), j = Math.floor(R() * h), o = (j * w + i) * 4; if (d[o + 3] > 200) { const c = R() < 0.5 ? [0, 240, 255] : R() < 0.5 ? [255, 43, 214] : [255, 255, 255]; for (let q = 0; q < 2 && i + q < w; q++) { d[o + q * 4] = c[0]; d[o + q * 4 + 1] = c[1]; d[o + q * 4 + 2] = c[2]; } } }
  if (hurt) for (let o = 0; o < d.length; o += 4) if (d[o + 3]) { d[o] = 255 - d[o] * 0.4; d[o + 1] = d[o + 1] * 0.5; d[o + 2] = d[o + 2] * 0.6; }
  x.putImageData(img, 0, 0);
  // torn scanlines: shift a few bands sideways
  const bands = Math.floor(amt * 5);
  for (let n = 0; n < bands; n++) {
    const bh = 1 + Math.floor(R() * 4) * 2, by = Math.floor(R() * (h - bh)), dx = Math.round((R() - 0.5) * 12 * (0.4 + amt));
    const band = x.getImageData(0, by, w, bh); x.clearRect(0, by, w, bh); x.putImageData(band, dx, by);
  }
  // RGB split ghosts behind the body
  if (amt > 0.3) {
    const t = document.createElement('canvas'); t.width = w; t.height = h; const tx = t.getContext('2d');
    for (const [col, off] of [['#00f0ff', -2], ['#ff2bd6', 2]]) {
      tx.clearRect(0, 0, w, h); tx.globalCompositeOperation = 'source-over'; tx.drawImage(cv, 0, 0); tx.globalCompositeOperation = 'source-in'; tx.fillStyle = col; tx.fillRect(0, 0, w, h);
      x.globalCompositeOperation = 'destination-over'; x.globalAlpha = 0.55; x.drawImage(t, off, 0); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over';
    }
  }
}

function renderFrame(g, el, mode, i, R) {
  const S = SHAPES[g.shape], P = PAL[el];
  const pad = 6, sc = g.scale || (g.boss ? 1.1 : 1.3), W = Math.ceil((S.w * sc + pad * 2) * RES), H = Math.ceil((S.h * sc + pad) * RES);
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  const x = cv.getContext('2d'); x.setTransform(RES * sc, 0, 0, RES * sc, pad * RES, pad * RES);
  const f = { mode, phase: i, bob: mode === 'idle' ? [0, -1, -1.5, -1][i % 4] : 0, lunge: mode === 'attack' ? [0, 3, 5][i] || 0 : mode === 'hurt' ? -2 : 0 };
  S.paint(kit(x), P, f, g);
  x.setTransform(1, 0, 0, 1, 0, 0);
  const amt = mode === 'hurt' ? 0.9 : mode === 'attack' ? 0.55 : i === 2 ? 0.6 : 0.15;
  corrupt(cv, R, amt, P, mode === 'hurt' && i === 0);
  return cv;
}

// Build and register frames for one enemy variant (formId like 'g_linkrot@fire').
export function ensureGlitchArt(formId) {
  if (hasArt(formId)) return formId;
  const g = getGlitch(formId), el = variantEl(formId), R = rng(hash(formId));
  const idle = [0, 1, 2, 3].map((i) => renderFrame(g, el, 'idle', i, R));
  const attack = [0, 1, 2].map((i) => renderFrame(g, el, 'attack', i, R));
  const hurt = [0, 1].map((i) => renderFrame(g, el, 'hurt', i, R));
  registerSprite(formId, { idle, walk: idle, run: idle, attack, hurt, guard: [idle[0]], happy: idle, tired: [idle[0]], sleep: [idle[0]] }, RES);
  return formId;
}
