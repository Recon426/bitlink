// Procedural pixel-art creature generator.
// Draws each form on a small indexed grid, then applies shading + selective outlines,
// producing crisp sprites with real animation frames (idle, walk, attack, hurt, sleep, happy, eat).
// Pure canvas code: works offline, no external art required.
import { formLook } from '../data/species.js';

export const SIZE = 64;
const GROUND = 61;
const STAGE_SCALE = [0, 0.5, 0.7, 0.85, 1.0];

// palette keys
const K = { B: 1, BE: 2, A: 3, H: 4, W: 5, I: 6, M: 7, BD: 8, AD: 9, INK: 10, PUP: 11, TONGUE: 12, WING: 13, HD: 14 };
const NOSHADE = new Set([K.W, K.I, K.M, K.INK, K.PUP, K.TONGUE]);

const hex = (h) => { const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
const dark = (c, t) => mix(c, [12, 8, 28], t);
const light = (c, t) => mix(c, [255, 255, 255], t);

class Grid {
  constructor() { this.c = new Uint8Array(SIZE * SIZE); }
  set(x, y, k) { x = Math.floor(x); y = Math.floor(y); if (x >= 0 && y >= 0 && x < SIZE && y < SIZE) this.c[y * SIZE + x] = k; }
  get(x, y) { return x >= 0 && y >= 0 && x < SIZE && y < SIZE ? this.c[y * SIZE + x] : 0; }
  ell(cx, cy, rx, ry, k, only) {
    if (rx <= 0 || ry <= 0) return;
    for (let y = Math.floor(cy - ry); y <= Math.ceil(cy + ry); y++)
      for (let x = Math.floor(cx - rx); x <= Math.ceil(cx + rx); x++) {
        const dx = (x + 0.5 - cx) / rx, dy = (y + 0.5 - cy) / ry;
        if (dx * dx + dy * dy <= 1) { if (only && !only.includes(this.get(x, y))) continue; this.set(x, y, k); }
      }
  }
  poly(pts, k, only) {
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (const [x, y] of pts) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    for (let y = Math.floor(y0); y <= Math.ceil(y1); y++)
      for (let x = Math.floor(x0); x <= Math.ceil(x1); x++) {
        const px = x + 0.5, py = y + 0.5; let inside = false;
        for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
          const [xi, yi] = pts[i], [xj, yj] = pts[j];
          if ((yi > py) !== (yj > py) && px < ((xj - xi) * (py - yi)) / (yj - yi) + xi) inside = !inside;
        }
        if (inside) { if (only && !only.includes(this.get(x, y))) continue; this.set(x, y, k); }
      }
  }
  line(x0, y0, x1, y1, r, k) {
    const steps = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) * 2));
    for (let i = 0; i <= steps; i++) { const t = i / steps; this.ell(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, k); }
  }
  // Draw a part with a 1px ink rim so overlapping parts stay readable.
  part(fn) { fn(K.INK, 1); fn(null, 0); }
}

// --- body plans -----------------------------------------------------------
function drawCreature(look, pose) {
  const g = new Grid();
  const st = look.stage || 1;
  const H = 58 * STAGE_SCALE[st];
  const hs = (look.headScale || 1) * [0, 1.35, 1.08, 0.95, 0.9][st];
  const cx = SIZE / 2;
  const ground = GROUND - (pose.bob || 0);
  const crouch = pose.crouch || 0;
  const lean = pose.lean || 0;
  const stocky = look.stocky || 1;
  const legLenF = (look.legLen || 1) * (1 - crouch * 0.7);
  const P = { g, H, hs, cx, ground, lean, stocky, legLenF, look, pose, st };
  const body = look.body || 'biped';
  if (body === 'quad') quad(P); else if (body === 'bird') bird(P); else biped(P);
  return g;
}

function wingsBack(P, ax, ay) {
  const { g, H, look, pose } = P; const w = look.wings; if (!w || w === 'none') return;
  const f = Math.sin(pose.wing || 0) * H * 0.06;
  if (w === 'mini') { g.part((ink, o) => g.ell(ax - H * 0.1, ay - H * 0.08 + f, H * 0.1 + o, H * 0.06 + o, ink || K.WING)); return; }
  const span = H * (w === 'angel' ? 0.5 : 0.44);
  const tipX = ax - span * 0.9, tipY = ay - span * 0.85 + f;
  const pts = w === 'bat'
    ? [[ax, ay], [tipX, tipY], [tipX - H * 0.02, ay - H * 0.02], [ax - span * 0.6, ay - H * 0.06], [ax - span * 0.35, ay + H * 0.04]]
    : [[ax, ay - H * 0.02], [tipX, tipY], [tipX + H * 0.06, ay - span * 0.35], [ax - span * 0.55, ay + H * 0.04], [ax - H * 0.05, ay + H * 0.06]];
  const key = w === 'bat' ? K.AD : w === 'leaf' ? K.AD : K.WING;
  g.part((ink, o) => g.poly(pts.map(([x, y]) => [x + (ink ? (x < ax ? -o : o) : 0), y + (ink ? (y < ay ? -o : o) : 0)]), ink || key));
  if (w === 'feather' || w === 'angel') for (let i = 1; i <= 3; i++) g.line(ax - span * 0.2 * i, ay - span * 0.25 * i + f * i / 3, ax - span * 0.15 * i - H * 0.02, ay + H * 0.02, 0.5, K.INK);
}
function wingsFront(P, ax, ay) {
  const { g, H, look, pose } = P; const w = look.wings; if (!w || w === 'none' || w === 'mini') return;
  const f = Math.sin((pose.wing || 0) + 0.6) * H * 0.07;
  const span = H * (w === 'angel' ? 0.42 : 0.36);
  const pts = [[ax + H * 0.04, ay], [ax - span * 0.7, ay - span * 0.95 + f], [ax - span * 0.5, ay - span * 0.3], [ax - span * 0.3, ay + H * 0.05]];
  const key = w === 'bat' || w === 'leaf' ? K.A : K.WING;
  g.part((ink, o) => g.poly(ink ? pts.map(([x, y], i) => [x + (i === 0 ? o : -o), y + (i === 1 ? -o : o)]) : pts, ink || key));
}

function tail(P, bx, by, dir = -1) {
  const { g, H, look, pose } = P; const t = look.tail; if (!t || t === 'none') return;
  const sway = Math.sin((pose.leg || 0) + 1) * H * 0.02;
  const ex = bx + dir * H * 0.3, ey = by - H * 0.12 + sway;
  if (t === 'thick' || t === 'flame' || t === 'leaf' || t === 'spade') {
    g.part((ink, o) => g.poly([[bx + 2, by - H * 0.08 - o], [bx + 1, by + H * 0.1 + o], [ex + dir * o, ey + H * 0.06 + o], [ex + dir * o * 2, ey - o]], ink || K.B));
    if (t === 'flame') g.part((ink, o) => { g.ell(ex + dir * 1, ey - 2, H * 0.06 + o, H * 0.09 + o, ink || K.A); g.ell(ex + dir * 1, ey - 1, H * 0.03, H * 0.05, ink ? null : K.H); });
    if (t === 'leaf') g.part((ink, o) => g.ell(ex + dir * H * 0.05, ey - 1, H * 0.08 + o, H * 0.05 + o, ink || K.A));
    if (t === 'spade') g.part((ink, o) => g.poly([[ex - o * dir, ey - H * 0.07 - o], [ex + dir * (H * 0.1 + o), ey], [ex - o * dir, ey + H * 0.07 + o]], ink || K.A));
  } else if (t === 'fluffy') {
    g.part((ink, o) => g.ell(bx + dir * H * 0.12, by - H * 0.14 + sway, H * 0.13 + o, H * 0.09 + o, ink || K.B));
    g.ell(bx + dir * H * 0.19, by - H * 0.17 + sway, H * 0.06, H * 0.05, K.BE);
  } else if (t === 'bolt') {
    const pts = [[bx, by], [bx + dir * H * 0.12, by - H * 0.16], [bx + dir * H * 0.06, by - H * 0.18], [bx + dir * H * 0.2, by - H * 0.34 + sway], [bx + dir * H * 0.14, by - H * 0.14], [bx + dir * H * 0.2, by - H * 0.12], [bx + dir * 1, by + 3]];
    g.part((ink, o) => g.poly(ink ? pts.map(([x, y]) => [x + dir * o, y - o]) : pts, ink || K.B));
    g.ell(bx + dir * H * 0.19, by - H * 0.3 + sway, 1.5, 2, K.A);
  } else if (t === 'feather') {
    for (let i = -1; i <= 1; i++) g.part((ink, o) => g.ell(bx + dir * H * 0.12, by + i * H * 0.05, H * 0.11 + o, H * 0.035 + o, ink || (i ? K.A : K.AD)));
  }
}

function head(P, hx, hy, hr, opts = {}) {
  const { g, H, look, pose } = P;
  // ears/horns behind head
  const ears = look.ears;
  if (ears === 'pointy' || ears === 'bigpointy') {
    const s = ears === 'bigpointy' ? 1.4 : 1;
    for (const [dx, key] of [[-0.55, K.BD], [-0.05, K.B]]) g.part((ink, o) => g.poly([[hx + hr * dx - hr * 0.35 - o, hy - hr * 0.5], [hx + hr * dx - hr * 0.1, hy - hr * (1.25 * s) - o * 1.5], [hx + hr * dx + hr * 0.35 + o, hy - hr * 0.55]], ink || key));
    g.poly([[hx - hr * 0.15, hy - hr * 0.6], [hx - hr * 0.12, hy - hr * 1.05 * s], [hx + hr * 0.15, hy - hr * 0.62]], K.A);
  } else if (ears === 'long') {
    for (const [dx, key] of [[-0.6, K.BD], [-0.1, K.B]]) g.part((ink, o) => g.poly([[hx + hr * dx - hr * 0.25 - o, hy - hr * 0.4], [hx + hr * dx - hr * 0.45, hy - hr * 1.7 - o], [hx + hr * dx + hr * 0.05 + o, hy - hr * 1.6 - o], [hx + hr * dx + hr * 0.3 + o, hy - hr * 0.5]], ink || key));
    g.poly([[hx - hr * 0.3, hy - hr * 0.6], [hx - hr * 0.5, hy - hr * 1.5], [hx - hr * 0.15, hy - hr * 1.45], [hx + hr * 0.1, hy - hr * 0.6]], K.A);
  } else if (ears === 'round') {
    g.part((ink, o) => g.ell(hx - hr * 0.55, hy - hr * 0.75, hr * 0.32 + o, hr * 0.32 + o, ink || K.B));
    g.ell(hx - hr * 0.55, hy - hr * 0.75, hr * 0.16, hr * 0.16, K.A);
  } else if (ears === 'floppy') {
    g.part((ink, o) => g.ell(hx - hr * 0.75, hy - hr * 0.05, hr * 0.32 + o, hr * 0.62 + o, ink || K.A));
  } else if (ears === 'fin') {
    g.part((ink, o) => g.poly([[hx - hr * 0.3, hy - hr * 0.7 - o], [hx - hr * 1.35 - o, hy - hr * 0.9 - o], [hx - hr * 0.7, hy - hr * 0.1 + o]], ink || K.A));
  } else if (ears === 'leaf') {
    g.part((ink, o) => g.ell(hx - hr * 0.25, hy - hr * 1.05, hr * 0.22 + o, hr * 0.45 + o, ink || K.A));
    g.part((ink, o) => g.ell(hx + hr * 0.15, hy - hr * 1.0, hr * 0.18 + o, hr * 0.38 + o, ink || K.A));
  }
  // horns
  const hn = look.horns || 0, hl = (look.hornLen || 1) * hr;
  const hornAt = (bx, by, len, lean2) => g.part((ink, o) => g.poly([[bx - hr * 0.16 - o, by + o], [bx + lean2 * len, by - len - o * 1.5], [bx + hr * 0.16 + o, by + o]], ink || K.H));
  if (hn === 1 && (look.snout || 0) > 0.5) hornAt(hx + hr * 0.95, hy - hr * 0.2, hl * 0.7, 0.4);
  else if (hn === 1) hornAt(hx + hr * 0.1, hy - hr * 0.85, hl * 0.9, 0.3);
  if (hn >= 2) { hornAt(hx - hr * 0.45, hy - hr * 0.7, hl * 0.95, -0.35); hornAt(hx + hr * 0.2, hy - hr * 0.85, hl * 0.95, 0.35); }
  if (hn >= 3) hornAt(hx + hr * 0.95, hy - hr * 0.15, hl * 0.6, 0.5);
  // crest / mane
  if (look.crest) for (let i = 0; i < 3; i++) g.part((ink, o) => g.poly([[hx - hr * (0.1 + i * 0.35) - o, hy - hr * 0.75], [hx - hr * (0.45 + i * 0.4), hy - hr * (1.35 - i * 0.2) - o], [hx - hr * (0.25 + i * 0.4) + o, hy - hr * 0.55]], ink || K.A));
  if (look.mane) g.part((ink, o) => { for (let i = 0; i < 4; i++) g.ell(hx - hr * (0.6 + i * 0.12), hy + hr * (-0.4 + i * 0.32), hr * 0.42 + o, hr * 0.32 + o, ink || K.A); });

  // skull
  g.part((ink, o) => g.ell(hx, hy, hr + o, hr * 0.92 + o, ink || K.B));
  const sn = look.snout ?? 0.6;
  const mouthOpen = pose.mouth || 0;
  if (opts.beak) {
    g.part((ink, o) => g.poly([[hx + hr * 0.6, hy - hr * 0.3 - o], [hx + hr * 1.6 + o, hy + hr * 0.05 + mouthOpen], [hx + hr * 0.6, hy + hr * 0.35 + o]], ink || K.H));
    if (mouthOpen > 0.3) g.line(hx + hr * 0.7, hy + hr * 0.05, hx + hr * 1.35, hy + hr * 0.1, 0.5, K.M);
  } else if (sn > 0.3) {
    const sx = hx + hr * 0.7, sy = hy + hr * 0.25, srx = hr * 0.55 * sn + hr * 0.15, sry = hr * 0.42;
    g.part((ink, o) => g.ell(sx, sy, srx + o, sry + o, ink || K.B));
    g.ell(sx + srx * 0.15, sy + sry * 0.35, srx * 0.85, sry * 0.55, K.BE, [K.B]);
    g.set(sx + srx * 0.8, sy - sry * 0.45, K.INK);
    if (mouthOpen > 0.3) {
      g.poly([[sx - srx * 0.6, sy + 1], [sx + srx * 1.05, sy - 1 + mouthOpen], [sx + srx * 1.05, sy + sry * 1.3 + mouthOpen * 2]], K.M);
      g.ell(sx + srx * 0.2, sy + sry * 0.9 + mouthOpen, srx * 0.4, 1.2, K.TONGUE, [K.M]);
      g.set(sx + srx * 0.85, sy + 1, K.W); g.set(sx + srx * 0.3, sy + 1, K.W);
    } else g.line(sx - srx * 0.4, sy + sry * 0.35, sx + srx * 0.95, sy + sry * 0.25, 0.45, K.INK);
  } else {
    if (mouthOpen > 0.3) g.ell(hx + hr * 0.55, hy + hr * 0.45, hr * 0.22, hr * 0.18 + mouthOpen, K.M);
    else { g.set(hx + hr * 0.45, hy + hr * 0.5, K.INK); g.set(hx + hr * 0.6, hy + hr * 0.55, K.INK); g.set(hx + hr * 0.75, hy + hr * 0.5, K.INK); }
  }
  // armor helmet
  if (look.armor) {
    g.ell(hx - hr * 0.1, hy - hr * 0.35, hr * 1.02, hr * 0.62, K.H, [K.B]);
    g.line(hx - hr * 0.9, hy - hr * 0.05, hx + hr * 0.8, hy - hr * 0.15, 0.5, K.HD);
  }
  // eyes
  const ex = hx + hr * (opts.beak ? 0.3 : 0.32), ey = hy - hr * 0.05;
  const er = Math.max(1.6, hr * 0.28 * (P.st === 1 ? 1.1 : 0.85));
  const eyes = pose.eyes || 'open';
  if (eyes === 'closed' || eyes === 'half') {
    g.line(ex - er, ey + (eyes === 'half' ? 0 : er * 0.4), ex + er, ey + (eyes === 'half' ? 0 : er * 0.4), 0.5, K.INK);
    if (eyes === 'half') g.ell(ex, ey + er * 0.4, er * 0.8, er * 0.5, K.I);
  } else if (eyes === 'happy') {
    g.line(ex - er, ey + er * 0.4, ex, ey - er * 0.5, 0.5, K.INK); g.line(ex, ey - er * 0.5, ex + er, ey + er * 0.4, 0.5, K.INK);
  } else if (eyes === 'hurt') {
    g.line(ex - er, ey - er * 0.6, ex + er * 0.6, ey, 0.5, K.INK); g.line(ex + er * 0.6, ey, ex - er, ey + er * 0.6, 0.5, K.INK);
  } else {
    g.ell(ex, ey, er, er * 1.25, K.W);
    g.ell(ex + er * 0.3, ey + er * 0.1, er * 0.7, er * 1.0, K.I);
    g.ell(ex + er * 0.4, ey + er * 0.2, er * 0.35, er * 0.5, K.PUP);
    g.set(ex + er * 0.05, ey - er * 0.45, K.W);
    if (look.armor || P.st >= 3) g.line(ex - er * 1.1, ey - er * 1.2, ex + er * 1.1, ey - er * 0.9, 0.5, K.INK); // determined brow
  }
}

function spikesAlong(P, x0, y0, x1, y1, n, key = K.A) {
  const { g, H } = P; if (!n) return;
  for (let i = 0; i < n; i++) {
    const t = (i + 0.5) / n, x = x0 + (x1 - x0) * t, y = y0 + (y1 - y0) * t, s = H * 0.07;
    g.part((ink, o) => g.poly([[x - s * 0.6 - o, y + 1], [x - s * 0.5, y - s * 1.4 - o * 1.5], [x + s * 0.6 + o, y + 1]], ink || key));
  }
}

function marks(P, cx, cy, rx, ry) {
  const { g, look } = P;
  if (look.marks === 'stripes') for (let i = -1; i <= 1; i++) g.ell(cx + i * rx * 0.45, cy - ry * 0.65, rx * 0.12, ry * 0.35, K.A, [K.B]);
  if (look.marks === 'spots') { g.ell(cx - rx * 0.4, cy - ry * 0.3, rx * 0.16, ry * 0.16, K.A, [K.B]); g.ell(cx + rx * 0.05, cy - ry * 0.6, rx * 0.12, ry * 0.12, K.A, [K.B]); g.ell(cx - rx * 0.6, cy + ry * 0.2, rx * 0.1, ry * 0.1, K.A, [K.B]); }
}

function biped(P) {
  const { g, H, hs, cx, ground, lean, stocky, legLenF, look, pose } = P;
  const legL = H * 0.17 * legLenF;
  const brx = H * 0.19 * stocky, bry = H * 0.22;
  const bcx = cx - 2 + lean, bcy = ground - legL - bry * 0.8;
  const hr = H * 0.17 * hs;
  const hx = bcx + brx * 0.35 + lean * 0.6, hy = bcy - bry * 0.75 - hr * 0.55;
  const lp = pose.leg || 0;
  const legW = H * 0.065 * Math.max(1, stocky * 0.9);
  const legAt = (x, ph, key) => {
    const dx = Math.sin(ph) * H * 0.05, lift = Math.max(0, Math.cos(ph)) * H * 0.04 * (pose.walking ? 1 : 0);
    g.part((ink, o) => { g.line(x, bcy + bry * 0.4, x + dx, ground - legW - lift, legW + o, ink || key); g.ell(x + dx + legW * 0.6, ground - legW * 0.8 - lift, legW * 1.5 + o, legW * 0.9 + o, ink || key); });
    if (look.claws) { g.set(x + dx + legW * 2, ground - 1 - lift, K.W); g.set(x + dx + legW * 1.2, ground - 1 - lift, K.W); }
  };
  wingsBack(P, bcx - brx * 0.3, bcy - bry * 0.5);
  tail(P, bcx - brx * 0.7, bcy + bry * 0.4);
  legAt(bcx - brx * 0.35, lp + Math.PI, K.BD);
  // back arm
  const shx = bcx + brx * 0.25, shy = bcy - bry * 0.35, ar = pose.arm || 0;
  g.part((ink, o) => g.line(shx - 2, shy, shx - 2 + H * 0.06, shy + H * 0.12 - ar * H * 0.2, H * 0.035 + o, ink || K.BD));
  spikesAlong(P, bcx - brx * 0.95, bcy - bry * 0.1, bcx - brx * 0.2, bcy - bry * 0.95, look.spikes || 0);
  g.part((ink, o) => g.ell(bcx, bcy, brx + o, bry + o, ink || K.B));
  marks(P, bcx - brx * 0.25, bcy, brx, bry);
  g.ell(bcx + brx * 0.3, bcy + bry * 0.15, brx * 0.6, bry * 0.72, K.BE, [K.B, K.A]);
  if (look.armor) { g.ell(bcx + brx * 0.25, bcy - bry * 0.05, brx * 0.75, bry * 0.6, K.H, [K.B, K.BE, K.A]); g.line(bcx - brx * 0.3, bcy + bry * 0.2, bcx + brx * 0.9, bcy + bry * 0.05, 0.5, K.HD); }
  legAt(bcx + brx * 0.3, lp, K.B);
  head(P, hx, hy, hr);
  // front arm
  const hx2 = shx + H * 0.08 + ar * H * 0.04, hy2 = shy + H * 0.11 - ar * H * 0.24;
  g.part((ink, o) => { g.line(shx, shy, hx2, hy2, H * 0.04 + o, ink || K.B); g.ell(hx2, hy2, H * 0.045 + o, H * 0.045 + o, ink || K.B); });
  if (look.armor) g.ell(shx, shy, H * 0.06, H * 0.05, K.H);
  if (look.claws) { g.set(hx2 + H * 0.05, hy2 - 1, K.W); g.set(hx2 + H * 0.05, hy2 + 1, K.W); }
  wingsFront(P, bcx - brx * 0.1, bcy - bry * 0.55);
}

function quad(P) {
  const { g, H, hs, cx, ground, lean, stocky, legLenF, look, pose } = P;
  const legL = H * 0.2 * legLenF;
  const brx = H * 0.29 * stocky, bry = H * 0.15 * Math.max(1, stocky * 0.95);
  const bcx = cx - H * 0.08 + lean, bcy = ground - legL - bry * 0.55;
  const hr = H * 0.16 * hs;
  const hx = bcx + brx * 0.9 + lean * 0.5, hy = bcy - bry * 1.15 - hr * 0.35;
  const lp = pose.leg || 0, legW = H * 0.055 * Math.max(1, stocky);
  const legAt = (x, ph, key) => {
    const dx = Math.sin(ph) * H * 0.06, lift = Math.max(0, Math.cos(ph)) * H * 0.04 * (pose.walking ? 1 : 0);
    g.part((ink, o) => { g.line(x, bcy, x + dx, ground - legW - lift, legW + o, ink || key); g.ell(x + dx + legW * 0.5, ground - legW * 0.7 - lift, legW * 1.3 + o, legW * 0.8 + o, ink || key); });
    if (look.claws) g.set(x + dx + legW * 1.6, ground - 1 - lift, K.W);
  };
  wingsBack(P, bcx, bcy - bry * 0.6);
  tail(P, bcx - brx * 0.85, bcy - bry * 0.2);
  legAt(bcx - brx * 0.55, lp + Math.PI * 0.5, K.BD);
  legAt(bcx + brx * 0.5, lp + Math.PI * 1.5, K.BD);
  spikesAlong(P, bcx - brx * 0.7, bcy - bry * 0.85, bcx + brx * 0.4, bcy - bry * 0.95, look.spikes || 0);
  g.part((ink, o) => g.ell(bcx, bcy, brx + o, bry + o, ink || K.B));
  marks(P, bcx, bcy, brx, bry);
  g.ell(bcx + brx * 0.1, bcy + bry * 0.45, brx * 0.75, bry * 0.5, K.BE, [K.B, K.A]);
  if (look.armor) { g.ell(bcx - brx * 0.1, bcy - bry * 0.4, brx * 0.7, bry * 0.55, K.H, [K.B, K.A]); }
  // neck
  g.part((ink, o) => g.poly([[bcx + brx * 0.45 - o, bcy - bry * 0.3], [hx - hr * 0.5 - o, hy - o], [hx + hr * 0.2 + o, hy + hr * 0.3], [bcx + brx * 0.95 + o, bcy + bry * 0.1]], ink || K.B));
  g.ell(bcx + brx * 0.9, bcy - bry * 0.1, hr * 0.45, hr * 0.55, K.BE, [K.B]);
  legAt(bcx - brx * 0.45, lp, K.B);
  legAt(bcx + brx * 0.6, lp + Math.PI, K.B);
  head(P, hx, hy, hr);
  wingsFront(P, bcx + brx * 0.1, bcy - bry * 0.7);
}

function bird(P) {
  const { g, H, hs, cx, ground, lean, stocky, legLenF, look, pose } = P;
  const legL = H * 0.13 * legLenF;
  const brx = H * 0.22 * stocky, bry = H * 0.24;
  const bcx = cx - 1 + lean, bcy = ground - legL - bry * 0.85;
  const hr = H * 0.15 * hs;
  const hx = bcx + brx * 0.4 + lean * 0.5, hy = bcy - bry * 0.7 - hr * 0.3;
  const lp = pose.leg || 0;
  const legAt = (x, ph, key) => {
    const dx = Math.sin(ph) * H * 0.04, lift = Math.max(0, Math.cos(ph)) * H * 0.04 * (pose.walking ? 1 : 0);
    g.line(x, bcy + bry * 0.6, x + dx, ground - 1 - lift, 0.7, key);
    g.line(x + dx - 1, ground - 1 - lift, x + dx + H * 0.06, ground - 1 - lift, 0.6, key);
    if (look.claws) g.set(x + dx + H * 0.07, ground - 1 - lift, K.W);
  };
  wingsBack(P, bcx - brx * 0.1, bcy - bry * 0.4);
  tail(P, bcx - brx * 0.8, bcy + bry * 0.2);
  legAt(bcx - brx * 0.15, lp + Math.PI, K.HD);
  g.part((ink, o) => g.ell(bcx, bcy, brx + o, bry + o, ink || K.B));
  g.ell(bcx + brx * 0.3, bcy + bry * 0.2, brx * 0.6, bry * 0.65, K.BE, [K.B]);
  if (look.armor) g.ell(bcx + brx * 0.2, bcy - bry * 0.1, brx * 0.7, bry * 0.45, K.H, [K.B, K.BE]);
  legAt(bcx + brx * 0.25, lp, K.H);
  head(P, hx, hy, hr, { beak: true });
  // side wing (flaps)
  const f = Math.sin(pose.wing || 0) * H * 0.08;
  if (!look.wings || look.wings === 'feather' || look.wings === 'mini')
    g.part((ink, o) => g.poly([[bcx + brx * 0.3 + o, bcy - bry * 0.3 - o], [bcx - brx * 1.1 - o, bcy - bry * 0.1 + f - o], [bcx - brx * 0.7, bcy + bry * 0.5 + o], [bcx + brx * 0.1, bcy + bry * 0.35 + o]], ink || K.A));
  else wingsFront(P, bcx, bcy - bry * 0.3);
}

// --- rasterise ------------------------------------------------------------
function paletteFor(look) {
  const p = look.pal;
  const b = hex(p.b), be = hex(p.be), a = hex(p.a), h = hex(p.h), e = hex(p.e);
  const w = p.w ? hex(p.w) : light(a, 0.55);
  return {
    [K.B]: b, [K.BE]: be, [K.A]: a, [K.H]: h, [K.W]: [255, 255, 255], [K.I]: e, [K.M]: [120, 20, 40],
    [K.BD]: dark(b, 0.28), [K.AD]: dark(a, 0.25), [K.INK]: dark(b, 0.72), [K.PUP]: [16, 10, 24], [K.TONGUE]: [255, 110, 140],
    [K.WING]: w, [K.HD]: dark(h, 0.4),
  };
}

function rasterize(grid, look) {
  const pal = paletteFor(look);
  const img = new Uint8ClampedArray(SIZE * SIZE * 4);
  const c = grid.c;
  for (let y = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++) {
    const k = c[y * SIZE + x]; if (!k) continue;
    let col = pal[k];
    if (!NOSHADE.has(k)) {
      const up = grid.get(x, y - 1), dn = grid.get(x, y + 1), lf = grid.get(x - 1, y);
      if (!up || up === K.INK) col = light(col, 0.28);
      else if (!dn || dn === K.INK) col = dark(col, 0.22);
      else if (!lf || lf === K.INK) col = dark(col, 0.1);
    }
    const i = (y * SIZE + x) * 4; img[i] = col[0]; img[i + 1] = col[1]; img[i + 2] = col[2]; img[i + 3] = 255;
  }
  // selective outline around silhouette
  const out = img.slice();
  for (let y = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++) {
    if (c[y * SIZE + x]) continue;
    let n = 0;
    for (const [dx, dy] of [[0, 1], [1, 0], [-1, 0], [0, -1]]) { const k = grid.get(x + dx, y + dy); if (k) { n = k; break; } }
    if (!n) continue;
    const col = n === K.INK ? pal[K.INK] : dark(pal[n] || pal[K.B], 0.7);
    const i = (y * SIZE + x) * 4; out[i] = col[0]; out[i + 1] = col[1]; out[i + 2] = col[2]; out[i + 3] = 255;
  }
  return out;
}

// --- animations -----------------------------------------------------------
export const ANIMS = {
  idle:   { ms: 420, frames: [{ bob: 0, wing: 0 }, { bob: 1, wing: 1.2 }, { bob: 0, wing: 0 }, { bob: 1, wing: 1.2, eyes: 'closed' }] },
  walk:   { ms: 140, frames: [0, 1, 2, 3].map((i) => ({ walking: 1, leg: (i * Math.PI) / 2, bob: i % 2, wing: i })) },
  attack: { ms: 110, frames: [{ lean: -3, arm: 0.3, mouth: 0.4 }, { lean: 5, arm: 1, mouth: 1, wing: 2 }, { lean: 3, arm: 0.6, mouth: 0.6 }] },
  hurt:   { ms: 160, frames: [{ lean: -4, eyes: 'hurt', mouth: 0.5 }, { lean: -2, eyes: 'hurt' }] },
  sleep:  { ms: 900, frames: [{ crouch: 1, eyes: 'closed' }, { crouch: 1, eyes: 'closed', bob: -1 }] },
  happy:  { ms: 150, frames: [{ bob: 0, arm: 0.6, eyes: 'happy', mouth: 0.6 }, { bob: 4, arm: 1, eyes: 'happy', mouth: 0.8, wing: 2 }, { bob: 6, arm: 1, eyes: 'happy', mouth: 0.8, wing: 3 }, { bob: 3, arm: 0.8, eyes: 'happy', mouth: 0.6 }] },
  eat:    { ms: 220, frames: [{ lean: 2, mouth: 1, bob: 0 }, { lean: 3, mouth: 0, bob: 1, eyes: 'happy' }] },
  tired:  { ms: 700, frames: [{ crouch: 0.4, eyes: 'half' }, { crouch: 0.45, eyes: 'half', bob: -1 }] },
  guard:  { ms: 300, frames: [{ crouch: 0.3, lean: -2, arm: 1 }] },
};

const cache = new Map();
export function renderFrame(formId, anim, i) {
  const key = formId + '|' + anim + '|' + i;
  if (cache.has(key)) return cache.get(key);
  const look = formLook(formId);
  const pose = ANIMS[anim].frames[i];
  const data = rasterize(drawCreature(look, pose), look);
  const cv = makeCanvas(SIZE, SIZE);
  cv.getContext('2d').putImageData(new ImageData(data, SIZE, SIZE), 0, 0);
  cache.set(key, cv);
  return cv;
}

function makeCanvas(w, h) {
  if (typeof OffscreenCanvas !== 'undefined' && typeof document === 'undefined') return new OffscreenCanvas(w, h);
  const c = document.createElement('canvas'); c.width = w; c.height = h; return c;
}

// Approximate visual bounds (for placing shadows / hit effects)
export function formHeight(formId) { return 58 * STAGE_SCALE[formLook(formId).stage]; }
export { STAGE_SCALE };
