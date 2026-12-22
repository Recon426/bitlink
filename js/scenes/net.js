// The Net: side-scrolling adventure zones drawn procedurally as parallax layers.
// Each zone has three looping 200px-wide layers (far, mid, ground) plus animated ambience.
import { W, H, GROUND_Y, mixHex } from './world.js';
import { drawSprite, Particles, bubble, moveBubble, nameTag } from './engine.js';
import { spriteHeight } from '../sprites/provider.js';
import { STOPS, ROOM_W, COLS, ROWS, roomKey } from '../data/zones.js';
import { homeForm } from '../systems/care.js';

const TW = 200;            // tile width of every looping layer
export const PATH_Y = 150; // where the partner walks

function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
const cv = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
const R = (x, c, a, b, w, h) => { x.fillStyle = c; x.fillRect(Math.round(a), Math.round(b), Math.round(w), Math.round(h)); };
function disc(x, cx, cy, r, c) { x.fillStyle = c; for (let y = -r; y <= r; y++) { const w = Math.round(Math.sqrt(r * r - y * y)); x.fillRect(Math.round(cx - w), Math.round(cy + y), w * 2, 1); } }
function ring(x, cx, cy, r, c, n = 10, s = 2) { x.fillStyle = c; for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2; x.fillRect(Math.round(cx + Math.cos(a) * r - s / 2), Math.round(cy + Math.sin(a) * r - s / 2), s, s); } }
// draw something that may cross the tile edge so the tile loops seamlessly
const wrap = (fn) => { for (const o of [-TW, 0, TW]) fn(o); };
function sky(x, top, bot, h = GROUND_Y) { const n = 10; for (let i = 0; i < n; i++) R(x, mixHex(top, bot, i / (n - 1)), 0, Math.floor((i * h) / n), W, Math.ceil(h / n) + 1); }
function puff(x, cx, cy, r, c) { disc(x, cx, cy, r, c); disc(x, cx - r * 0.9, cy + r * 0.3, r * 0.7, c); disc(x, cx + r * 0.9, cy + r * 0.35, r * 0.65, c); R(x, c, cx - r * 1.5, cy + r * 0.3, r * 3, r * 0.7); }

// Tiny 3x5 pixel font for signs.
const FONT = {
  0: ['###', '#.#', '#.#', '#.#', '###'], 1: ['.#.', '##.', '.#.', '.#.', '###'], 4: ['#.#', '#.#', '###', '..#', '..#'], 9: ['###', '#.#', '###', '..#', '###'],
  '!': ['.#.', '.#.', '.#.', '...', '.#.'], '?': ['###', '..#', '.##', '...', '.#.'], '$': ['.##', '##.', '.#.', '.##', '##.'], '+': ['...', '.#.', '###', '.#.', '...'],
  X: ['#.#', '#.#', '.#.', '#.#', '#.#'], '<': ['..#', '.#.', '#..', '.#.', '..#'], '>': ['#..', '.#.', '..#', '.#.', '#..'], ' ': ['...', '...', '...', '...', '...'],
};
export function text(x, str, px, py, c, s = 1) {
  x.fillStyle = c; let cx = px;
  for (const ch of String(str)) { const g = FONT[ch] || FONT[' ']; g.forEach((row, j) => [...row].forEach((v, i) => { if (v === '#') x.fillRect(Math.round(cx + i * s), Math.round(py + j * s), s, s); })); cx += 4 * s; }
}
const textW = (str, s = 1) => String(str).length * 4 * s - s;

// ---------------------------------------------------------------------------
// Zone painters. Each returns { sky, far, mid, ground, amb(x, t, scroll), path }
const PAINT = {
  archive_grove(r) {
    return {
      sky(x) { sky(x, '#8ad8c0', '#eaf7d6'); for (let i = 0; i < 4; i++) puff(x, 20 + i * 52, 18 + (i % 2) * 10, 5, '#ffffff88'); },
      far(x) { // tall silhouettes of shelf-trees
        for (let i = 0; i < 6; i++) wrap((o) => { const cx = o + i * 34 + 8, h = 40 + (i * 13) % 24; R(x, '#6fb08e', cx - 3, GROUND_Y - h, 6, h); disc(x, cx, GROUND_Y - h - 6, 13 + (i % 3) * 2, '#7cc29a'); disc(x, cx - 6, GROUND_Y - h + 2, 9, '#7cc29a'); });
      },
      mid(x) {
        for (const [tx, sc] of [[40, 1], [140, 0.85]]) wrap((o) => {
          const cx = o + tx, base = GROUND_Y + 8;
          // trunk of stacked book spines
          const cols = ['#a0522d', '#2e6fbf', '#c0392b', '#6a3f8a', '#2f8a5a'];
          for (let k = 0; k < 9; k++) { R(x, cols[k % 5], cx - 5 * sc, base - (k + 1) * 6 * sc, 10 * sc, 6 * sc); R(x, '#f4e2b0', cx - 5 * sc, base - (k + 1) * 6 * sc + 2 * sc, 10 * sc, 1); }
          disc(x, cx, base - 62 * sc, 22 * sc, '#3f9a4e'); disc(x, cx - 10 * sc, base - 54 * sc, 15 * sc, '#4fb05a'); disc(x, cx + 12 * sc, base - 56 * sc, 14 * sc, '#5cbf6a');
          // pages among the leaves
          for (let p = 0; p < 6; p++) { const px = cx - 18 * sc + ((p * 13) % 34) * sc, py = base - 76 * sc + ((p * 17) % 26) * sc; R(x, '#fbf6e6', px, py, 6, 8); R(x, '#9aa0a8', px + 1, py + 2, 4, 1); R(x, '#9aa0a8', px + 1, py + 4, 3, 1); R(x, '#3a7bd5', px + 1, py + 6, 4, 1); }
          // hyperlink vines
          for (let v = 0; v < 3; v++) { const vx = cx - 14 * sc + v * 13 * sc; for (let y = 0; y < 20 + v * 6; y += 2) R(x, '#3a7bd5', vx + Math.round(Math.sin(y / 4) * 1.5), base - 50 * sc + y, 1, 2); }
        });
      },
      ground(x) {
        R(x, '#5aa84a', 0, GROUND_Y, TW, H - GROUND_Y); R(x, '#4a9a3e', 0, GROUND_Y, TW, 3);
        R(x, '#e2d4a0', 0, PATH_Y - 10, TW, 18); R(x, '#cfbf86', 0, PATH_Y - 10, TW, 2);
        for (let i = 0; i < 10; i++) R(x, '#c4b27a', (i * 23 + 7) % TW, PATH_Y - 6 + (i * 7) % 12, 6, 2);
        for (let i = 0; i < 40; i++) R(x, i % 3 ? '#3e8a34' : '#8fd85a', (i * 37) % TW, GROUND_Y + 4 + (i * 11) % 18, 1, 2);
        for (let i = 0; i < 4; i++) { const px = (i * 53 + 20) % TW, py = H - 10 + (i % 2) * 3; R(x, '#fbf6e6', px, py, 5, 4); R(x, '#9aa0a8', px + 1, py + 1, 3, 1); }
      },
      amb(x, t) { for (let i = 0; i < 9; i++) { const px = (i * 41 - t / 30) % (W + 20); const X = (px + W + 20) % (W + 20) - 10, Y = 20 + ((t / 50 + i * 29) % 90); R(x, i % 3 ? '#7ccf6a' : '#fbf6e6', X + Math.sin(t / 400 + i) * 3, Y, 2, i % 3 ? 2 : 3); } },
    };
  },
  stream_rapids() {
    return {
      sky(x) { sky(x, '#0b1f4a', '#2a6ab8'); for (let i = 0; i < 25; i++) R(x, '#bfe0ff66', (i * 47) % W, (i * 31) % 60, 1, 1); },
      far(x) {
        for (let i = 0; i < 3; i++) wrap((o) => { const sx = o + i * 68 + 6, sy = 22 + (i % 2) * 14, w = 52, h = 30;
          R(x, '#081430', sx - 2, sy - 2, w + 4, h + 4); R(x, '#1f4f8f', sx, sy, w, h); R(x, '#2f6fbf', sx, sy, w, 10);
          for (let k = 0; k < 8; k++) { const th = 14 - k * 1.75; R(x, '#e8f2ff', sx + w / 2 - 4 + k, sy + h / 2 - th / 2, 1, th); }
          R(x, '#4a5a7a', sx + 3, sy + h - 4, w - 6, 2); R(x, '#4fd6ff', sx + 3, sy + h - 4, (w - 6) * (0.3 + i * 0.25), 2);
          R(x, '#081430', sx + w / 2 - 1, sy + h + 2, 2, GROUND_Y - sy - h); });
      },
      mid(x) {
        wrap((o) => { // rocks with buffering rings
          for (const [rx, rr] of [[30, 9], [120, 12], [178, 7]]) { disc(x, o + rx, GROUND_Y + 2, rr, '#2a3f5a'); disc(x, o + rx - 2, GROUND_Y - 1, rr - 3, '#3c5a7a'); }
          ring(x, o + 120, GROUND_Y - 22, 7, '#bfe8ff', 8, 2); R(x, '#4fd6ff', o + 120 + 6, GROUND_Y - 23, 2, 2);
        });
      },
      ground(x) {
        R(x, '#1a6ad0', 0, GROUND_Y, TW, PATH_Y - 12 - GROUND_Y); // river
        for (let i = 0; i < 16; i++) R(x, '#5ab8ff', (i * 29) % TW, GROUND_Y + 2 + (i * 5) % (PATH_Y - 16 - GROUND_Y), 6, 1);
        R(x, '#d8c890', 0, PATH_Y - 12, TW, H - PATH_Y + 12); R(x, '#f0e2a8', 0, PATH_Y - 12, TW, 2);
        for (let i = 0; i < 18; i++) R(x, '#bfa870', (i * 31) % TW, PATH_Y - 6 + (i * 7) % 22, 2, 1);
        for (let i = 0; i < 5; i++) { const fx = (i * 43 + 9) % TW; R(x, '#2a3f5a', fx, H - 9 - (i % 2) * 4, 6, 4); R(x, '#4fd6ff', fx + 1, H - 8 - (i % 2) * 4, 4, 2); }
      },
      amb(x, t, sc) {
        x.fillStyle = '#bfe8ff'; for (let i = 0; i < 12; i++) { const X = ((i * 37 - sc - t / 25) % W + W) % W; x.fillRect(Math.round(X), GROUND_Y + 3 + (i * 7) % (PATH_Y - 18 - GROUND_Y), 4, 1); }
        for (let i = 0; i < 6; i++) { const Y = GROUND_Y - ((t / 30 + i * 21) % 60); x.globalAlpha = 0.6; ring(x, (i * 33 + 15) % W, Y, 1.5, '#bfe8ff', 6, 1); x.globalAlpha = 1; }
      },
    };
  },
  flame_forum() {
    return {
      sky(x) { sky(x, '#1c0610', '#b8401c'); disc(x, 150, 70, 26, '#ff8a3a33'); },
      far(x) {
        for (let i = 0; i < 4; i++) wrap((o) => { const tx = o + i * 50 + 4, n = 5 + (i * 3) % 4;
          for (let k = 0; k < n; k++) { const ind = (k % 3) * 3, y = GROUND_Y - (k + 1) * 11; R(x, '#4a1a1a', tx + ind, y, 30, 10); R(x, '#7a2a22', tx + ind + 1, y + 1, 28, 2); R(x, '#ff8a4a88', tx + ind + 3, y + 5, 14 + (k * 7) % 10, 1); R(x, '#ff8a4a55', tx + ind + 3, y + 7, 10, 1); }
          for (let f = 0; f < 5; f++) disc(x, tx + 6 + f * 5 + (n % 3) * 3, GROUND_Y - n * 11 - 3, 3, f % 2 ? '#ff6a2b' : '#ffb03a'); });
      },
      mid(x) {
        for (const [bx, msg] of [[30, '!!!'], [120, '?!'], [168, '!!']]) wrap((o) => { const X = o + bx, Y = GROUND_Y - 36;
          R(x, '#2a0c0c', X - 2, Y - 2, textW(msg, 2) + 12, 18); R(x, '#fff1e0', X, Y, textW(msg, 2) + 8, 14); R(x, '#fff1e0', X + 4, Y + 14, 4, 4); R(x, '#fff1e0', X + 3, Y + 17, 2, 2);
          text(x, msg, X + 4, Y + 2, '#e0281e', 2); R(x, '#6a2a1a', X + 5, Y + 20, 2, GROUND_Y - Y - 12); });
      },
      ground(x) {
        R(x, '#3a1612', 0, GROUND_Y, TW, H - GROUND_Y); R(x, '#5a2418', 0, PATH_Y - 10, TW, 20); R(x, '#7a321e', 0, PATH_Y - 10, TW, 2);
        for (let i = 0; i < 12; i++) { const cx = (i * 29) % TW, cy = GROUND_Y + 4 + (i * 13) % (H - GROUND_Y - 8); R(x, '#ff6a2b', cx, cy, 4, 1); R(x, '#ff6a2b', cx + 3, cy + 1, 3, 1); }
        for (let i = 0; i < 8; i++) R(x, '#2a0e0c', (i * 41) % TW, PATH_Y - 4 + (i * 9) % 12, 7, 2);
      },
      amb(x, t) { for (let i = 0; i < 16; i++) { const X = (i * 29 + Math.sin(t / 500 + i) * 6 + W) % W, Y = H - ((t / 18 + i * 37) % H); x.globalAlpha = 0.5 + 0.5 * Math.sin(t / 200 + i); R(x, i % 3 ? '#ffb03a' : '#ff5a2a', X, Y, 1, i % 4 ? 1 : 2); } x.globalAlpha = 1; },
    };
  },
  feed_circuit() {
    return {
      sky(x) { sky(x, '#0e0624', '#3a1a72'); for (let i = 0; i < 30; i++) R(x, '#c99bff55', (i * 53) % W, (i * 29) % 90, 1, 1); },
      far(x) {
        for (let i = 0; i < 3; i++) wrap((o) => { const px = o + i * 66 + 10, py = 10 + (i % 2) * 8, w = 40, h = GROUND_Y - py;
          R(x, '#06030f', px - 2, py - 2, w + 4, h + 2); R(x, '#1e1240', px, py, w, h);
          for (let k = 0; k < 6; k++) { const cy = py + 4 + k * 17; R(x, '#2e2060', px + 3, cy, w - 6, 14); disc(x, px + 8, cy + 5, 3, ['#ffe14a', '#4fd6ff', '#ff5a8a'][(k + i) % 3]); R(x, '#8a7ac0', px + 13, cy + 3, 16, 1); R(x, '#6a5aa0', px + 13, cy + 6, 20, 1); R(x, '#6a5aa0', px + 6, cy + 10, 26, 1); } });
      },
      mid(x) {
        wrap((o) => { // notification bells with badges, and hearts
          for (const bx of [36, 140]) { const X = o + bx, Y = GROUND_Y - 30; R(x, '#5a4a20', X - 1, Y + 14, 2, 22); disc(x, X, Y + 6, 7, '#ffe14a'); R(x, '#ffe14a', X - 8, Y + 9, 16, 4); R(x, '#c8a020', X - 8, Y + 12, 16, 1); disc(x, X, Y + 14, 2, '#c8a020');
            R(x, '#ff3a5a', X + 4, Y - 4, textW('99+') + 4, 7); text(x, '99+', X + 6, Y - 3, '#ffffff'); }
          const hx = o + 92, hy = GROUND_Y - 20; for (const [a, b] of [[0, 0], [4, 0]]) disc(x, hx + a, hy + b, 3, '#ff5a8a'); x.fillStyle = '#ff5a8a'; for (let k = 0; k < 5; k++) x.fillRect(hx - 3 + k, hy + 1 + k, 10 - 2 * k, 1);
        });
      },
      ground(x) {
        R(x, '#122222', 0, GROUND_Y, TW, H - GROUND_Y); R(x, '#1a3030', 0, PATH_Y - 10, TW, 20);
        x.fillStyle = '#c8a020'; for (let i = 0; i < 6; i++) { const y = GROUND_Y + 4 + i * 8; x.fillRect(0, y, TW, 1); for (let k = 0; k < 4; k++) { const cx = (i * 47 + k * 53) % TW; x.fillRect(cx, y, 1, 5); disc(x, cx, y + 5, 1, '#ffe14a'); x.fillStyle = '#c8a020'; } }
        R(x, '#244040', 0, PATH_Y - 10, TW, 2);
      },
      amb(x, t) { for (let i = 0; i < 5; i++) { const ph = (t / 90 + i * 17) % 40; if (ph > 8) continue; let X = (i * 43 + 20) % W, Y = 30 + (i * 23) % 70; x.fillStyle = '#ffe14a'; for (let k = 0; k < 4; k++) { x.fillRect(X, Y, 2, 3); X += k % 2 ? 2 : -2; Y += 3; } } for (let i = 0; i < 6; i++) { const Y = GROUND_Y - ((t / 25 + i * 31) % 100); x.globalAlpha = 0.5; R(x, '#4fd6ff', (i * 37 + 8) % W, Y, 2, 2); x.globalAlpha = 1; } },
    };
  },
  cart_canyon() {
    return {
      sky(x) { sky(x, '#f08a50', '#ffe2a0'); disc(x, 40, 30, 12, '#fff2c0'); },
      far(x) { // mesas of stacked boxes
        wrap((o) => { for (const [mx, mw, mh] of [[0, 60, 56], [70, 44, 38], [128, 70, 64]]) { for (let y = GROUND_Y - mh; y < GROUND_Y; y += 8) for (let bx = 0; bx < mw; bx += 12) { const X = o + mx + bx + ((y / 8) % 2) * 6; R(x, '#b07a45', X, y, 12, 8); R(x, '#8a5a30', X, y + 7, 12, 1); R(x, '#8a5a30', X + 11, y, 1, 8); R(x, '#e0c080', X + 5, y, 2, 8); } } });
      },
      mid(x) {
        wrap((o) => { // shopping cart + price tag
          const X = o + 50, Y = GROUND_Y + 2; x.fillStyle = '#4a4f5a';
          for (let k = 0; k < 18; k++) x.fillRect(X + k, Y - 14, 1, 10); R(x, '#6a707e', X, Y - 15, 20, 2); R(x, '#6a707e', X - 1, Y - 5, 20, 2); R(x, '#4a4f5a', X + 19, Y - 20, 2, 7); R(x, '#4a4f5a', X + 19, Y - 21, 6, 2);
          disc(x, X + 3, Y - 1, 2, '#222'); disc(x, X + 15, Y - 1, 2, '#222'); R(x, '#c87a3a', X + 3, Y - 20, 8, 6); R(x, '#e0a060', X + 10, Y - 19, 7, 5);
          const tx = o + 150, ty = GROUND_Y - 26; R(x, '#7a5a2a', tx + 4, ty + 10, 2, 20); R(x, '#fff4d0', tx, ty, 12, 10); R(x, '#e05a3a', tx, ty, 12, 2); text(x, '$', tx + 4, ty + 3, '#2a7a3a');
        });
      },
      ground(x) {
        R(x, '#d8a060', 0, GROUND_Y, TW, H - GROUND_Y); R(x, '#c08850', 0, GROUND_Y, TW, 3);
        R(x, '#e6c088', 0, PATH_Y - 10, TW, 20); R(x, '#c89a5a', 0, PATH_Y - 10, TW, 1); R(x, '#c89a5a', 0, PATH_Y + 9, TW, 1);
        for (let i = 0; i < 10; i++) R(x, '#b88a4a', (i * 23) % TW, PATH_Y - 1, 12, 2); // tape line
        for (let i = 0; i < 20; i++) R(x, '#b07a45', (i * 37) % TW, GROUND_Y + 4 + (i * 7) % 20, 2, 1);
      },
      amb(x, t) { for (let i = 0; i < 12; i++) { const X = ((i * 41 + t / 20) % (W + 10)) - 5, Y = GROUND_Y - 4 - (i * 9) % 50 + Math.sin(t / 600 + i) * 3; x.globalAlpha = 0.45; R(x, '#fff2c0', X, Y, 2, 1); } x.globalAlpha = 1; },
    };
  },
  cloud_heights() {
    return {
      sky(x) { sky(x, '#5ab4ff', '#e4f4ff'); },
      far(x) {
        wrap((o) => { for (const [cx, cy, r] of [[30, 40, 10], [110, 28, 8], [170, 52, 12]]) { puff(x, o + cx, cy, r, '#ffffffcc'); const fx = o + cx - 7, fy = cy - r - 6; R(x, '#f0c040', fx, fy, 6, 2); R(x, '#ffd860', fx, fy + 2, 14, 9); R(x, '#e0b030', fx, fy + 10, 14, 1); } puff(x, o + 70, GROUND_Y - 10, 18, '#f4faff'); puff(x, o + 150, GROUND_Y - 6, 22, '#eef6ff'); });
      },
      mid(x) {
        wrap((o) => { for (const [ax, ay] of [[40, GROUND_Y - 40], [130, GROUND_Y - 30]]) { R(x, '#4fa8ff', o + ax - 1, ay, 3, 10); x.fillStyle = '#4fa8ff'; for (let k = 0; k < 4; k++) x.fillRect(o + ax - 3 + k, ay - k, 7 - 2 * k, 1); } });
      },
      ground(x) {
        R(x, '#e8f2ff', 0, GROUND_Y, TW, H - GROUND_Y);
        wrap((o) => { for (let i = 0; i < 8; i++) puff(x, o + i * 26 + 6, GROUND_Y + 2 + (i % 2) * 2, 6, '#ffffff'); for (let i = 0; i < 6; i++) disc(x, o + i * 34 + 14, H - 6, 5, '#d4e6fa'); });
        R(x, '#f6faff', 0, PATH_Y - 9, TW, 18); R(x, '#cfe2f8', 0, PATH_Y + 8, TW, 1);
      },
      amb(x, t) { x.fillStyle = '#ffffff'; for (let i = 0; i < 8; i++) { const X = ((i * 53 - t / 6) % (W + 40) + W + 40) % (W + 40) - 20, Y = 16 + (i * 13) % 90; x.globalAlpha = 0.7; x.fillRect(Math.round(X), Y, 14 + (i % 3) * 6, 1); } x.globalAlpha = 1; },
    };
  },
  beacon_index() {
    return {
      sky(x) { sky(x, '#fff0b8', '#fffaf0'); x.globalAlpha = 0.25; x.fillStyle = '#ffe39a'; for (let i = 0; i < 6; i++) { x.beginPath(); x.moveTo(100, -10); x.lineTo(i * 40 - 10, GROUND_Y); x.lineTo(i * 40 + 6, GROUND_Y); x.fill(); } x.globalAlpha = 1; },
      far(x) { // towers of ranked results
        for (let i = 0; i < 4; i++) wrap((o) => { const tx = o + i * 50 + 6, h = 50 + (i * 17) % 30, ty = GROUND_Y - h;
          R(x, '#d8cfb8', tx - 1, ty - 1, 34, h + 1); R(x, '#ffffff', tx, ty, 32, h);
          for (let y = ty + 4; y < GROUND_Y - 6; y += 9) { R(x, '#3a6ad0', tx + 3, y, 16 + (y % 10), 1); R(x, '#2a9a5a', tx + 3, y + 2, 10, 1); R(x, '#a8a29a', tx + 3, y + 4, 24, 1); }
          if (i === 1) { ring(x, tx + 16, ty - 10, 6, '#c8a040', 14, 2); R(x, '#c8a040', tx + 20, ty - 5, 2, 2); R(x, '#c8a040', tx + 22, ty - 3, 2, 2); } });
      },
      mid(x) {
        wrap((o) => { for (const lx of [24, 124]) { const X = o + lx; R(x, '#b8a070', X - 1, GROUND_Y - 30, 3, 36); R(x, '#d8c090', X - 4, GROUND_Y - 33, 9, 3); disc(x, X, GROUND_Y - 37, 4, '#fff6c0'); x.globalAlpha = 0.35; disc(x, X, GROUND_Y - 37, 8, '#ffe39a'); x.globalAlpha = 1; } });
      },
      ground(x) {
        R(x, '#f2e8d0', 0, GROUND_Y, TW, H - GROUND_Y);
        for (let k = 0; k < TW; k += 20) R(x, '#e0cfa0', k, GROUND_Y, 1, H - GROUND_Y);
        for (let y = GROUND_Y + 10; y < H; y += 12) R(x, '#e0cfa0', 0, y, TW, 1);
        R(x, '#fffaf0', 0, PATH_Y - 9, TW, 18); R(x, '#d8b860', 0, PATH_Y - 9, TW, 1); R(x, '#d8b860', 0, PATH_Y + 8, TW, 1);
      },
      amb(x, t) { for (let i = 0; i < 14; i++) { const X = (i * 31 + Math.sin(t / 700 + i) * 5 + W) % W, Y = GROUND_Y - ((t / 35 + i * 19) % 100); x.globalAlpha = 0.4 + 0.4 * Math.sin(t / 250 + i); R(x, '#ffd23f', X, Y, 1, 1); if (i % 4 === 0) R(x, '#ffd23f', X - 1, Y, 3, 1); } x.globalAlpha = 1; },
    };
  },
  dead_link_abyss() {
    return {
      sky(x) { sky(x, '#030208', '#24093a'); for (let i = 0; i < 20; i++) R(x, '#a66bff44', (i * 61) % W, (i * 23) % 100, 1, 1); },
      far(x) {
        wrap((o) => {
          text(x, '404', o + 20, 20, '#3a1a5a', 4); text(x, '404', o + 130, 50, '#2a1046', 3);
          for (const [fx, fy, fw] of [[90, 30, 22], [170, 18, 16], [60, 70, 18]]) { R(x, '#1a1028', o + fx, fy, fw, 14); R(x, '#3a2a50', o + fx, fy, fw, 2); for (let k = 0; k < fw; k += 3) R(x, '#1a1028', o + fx + k, fy + 14, 2, 1 + (k % 4)); }
        });
      },
      mid(x) {
        wrap((o) => { for (const [wx, wy, w] of [[30, GROUND_Y - 40, 34], [128, GROUND_Y - 30, 28]]) { const X = o + wx;
          R(x, '#0a0614', X - 1, wy - 1, w + 2, 26); R(x, '#2a1a40', X, wy, w, 24); R(x, '#5a3a8a', X, wy, w, 5); R(x, '#ff3a5a', X + w - 5, wy + 1, 4, 3); R(x, '#ffffff', X + w - 4, wy + 2, 2, 1); R(x, '#a66bff', X + 3, wy + 9, w - 10, 1); R(x, '#6a4a9a', X + 3, wy + 13, w - 14, 1);
          x.strokeStyle = '#000000'; x.lineWidth = 1; x.beginPath(); x.moveTo(X + w * 0.4, wy + 5); x.lineTo(X + w * 0.5, wy + 12); x.lineTo(X + w * 0.42, wy + 17); x.lineTo(X + w * 0.55, wy + 24); x.stroke(); } });
      },
      ground(x) {
        R(x, '#0e0818', 0, GROUND_Y, TW, H - GROUND_Y);
        x.fillStyle = '#3a1a5a'; for (let k = 0; k < TW; k += 10) x.fillRect(k, GROUND_Y, 1, H - GROUND_Y); for (let y = GROUND_Y; y < H; y += 8) x.fillRect(0, y, TW, 1);
        R(x, '#1e1230', 0, PATH_Y - 9, TW, 18); R(x, '#a66bff', 0, PATH_Y - 9, TW, 1);
        for (const hx of [40, 120, 176]) R(x, '#000000', hx, H - 12 + (hx % 3), 10, 5);
      },
      amb(x, t) { for (let i = 0; i < 8; i++) { if (Math.sin(t / 120 + i * 3.1) < 0.7) continue; R(x, i % 2 ? '#a66bff' : '#4fd6ff', (i * 47 + Math.floor(t / 300) * 13) % W, (i * 29 + Math.floor(t / 300) * 7) % GROUND_Y, 3 + (i % 3) * 3, 1); } for (let i = 0; i < 5; i++) { const Y = (t / 40 + i * 40) % H; x.globalAlpha = 0.5; R(x, '#5a3a8a', (i * 41 + 13) % W, Y, 3, 3); } x.globalAlpha = 1; },
    };
  },
};

// Bake one zone's layers into canvases (cached).
const baked = new Map();
export function zoneArt(id) {
  if (baked.has(id)) return baked.get(id);
  const P = PAINT[id](rng(id.length * 131));
  const s = cv(W, H), f = cv(TW, H), m = cv(TW, H), g = cv(TW, H);
  P.sky(s.getContext('2d')); P.far(f.getContext('2d')); P.mid(m.getContext('2d')); P.ground(g.getContext('2d'));
  const art = { sky: s, far: f, mid: m, ground: g, amb: P.amb };
  baked.set(id, art); return art;
}
function layer(x, c, off) { const o = ((-off % TW) + TW) % TW; for (let k = -1; k * TW - o < W; k++) x.drawImage(c, k * TW + (TW - o) - TW, 0); }
export function drawZone(x, id, scroll, t, room = null) {
  const a = zoneArt(id);
  x.drawImage(a.sky, 0, 0); layer(x, a.far, scroll * 0.2 + (room?.far || 0)); layer(x, a.ground, scroll);
  if (room?.wash) { x.globalAlpha = 0.12; x.fillStyle = room.wash; x.fillRect(0, 0, W, GROUND_Y); x.globalAlpha = 1; }
  if (room?.open) {} else if (room?.flip) { x.save(); x.translate(W, 0); x.scale(-1, 1); layer(x, a.mid, -scroll * 0.6 + room.mid); x.restore(); } else layer(x, a.mid, scroll * 0.6 + (room?.mid || 0));
  if (room) x.drawImage(room.canvas, -Math.round(scroll), 0);
  a.amb(x, t, scroll);
}
// Static preview image for the map (data URL).
export function zoneThumb(id, scroll = 40) {
  const c = cv(W, H); drawZone(c.getContext('2d'), id, scroll, 4000); return c.toDataURL();
}

// ---------------------------------------------------------------------------
// Free-roaming exploration. A zone is a grid of rooms; each room is ROOM_W wide with a
// walkable floor band. Walk off the left/right edge or through a portal (back = room above,
// front = room below) to move between rooms.
const TOP = GROUND_Y + 10, BOT = H - 6;          // walkable floor band

// ---------------------------------------------------------------------------
// Per-room procedural dressing. Every room bakes its own prop layer from its seed: a mix of
// zone-themed props along the back of the floor, the odd big landmark, and floor decals.
const ZDECO = {
  archive_grove:   { a: '#3f9a4e', b: '#8a5a32', c: '#fbf6e6', d: '#3a7bd5', f: '#cfbf86', g: '?', kinds: ['bush', 'books', 'post', 'mush', 'pages', 'rock'] },
  stream_rapids:   { a: '#2f8fd8', b: '#1f4a7a', c: '#dff4ff', d: '#ff4a6a', f: '#7fc8ee', g: '>', kinds: ['reeds', 'rock', 'screen', 'buoy', 'post', 'puddle'] },
  flame_forum:     { a: '#e0582a', b: '#5a2a22', c: '#ffd8a0', d: '#ffb03a', f: '#a04a32', g: '!', kinds: ['brazier', 'bubble', 'rock', 'post', 'pillar', 'ash'] },
  feed_circuit:    { a: '#ffd23f', b: '#2a3550', c: '#e8f4ff', d: '#ff3a5a', f: '#3a4a6a', g: '!', kinds: ['lamp', 'screen', 'badge', 'coil', 'crate', 'post'] },
  cart_canyon:     { a: '#d89a4a', b: '#7a4a22', c: '#fff2c0', d: '#2a8a5a', f: '#c89a5a', g: '$', kinds: ['crate', 'cart', 'cactus', 'post', 'rock', 'tag'] },
  cloud_heights:   { a: '#ffffff', b: '#7a8aa8', c: '#dff6ff', d: '#4fd6ff', f: '#cfe6f5', g: '+', kinds: ['cloud', 'dish', 'pylon', 'post', 'crystal', 'sock'] },
  beacon_index:    { a: '#ffd23f', b: '#4a4a7a', c: '#fffbe0', d: '#7a6aff', f: '#e8dca0', g: '?', kinds: ['lamp', 'crystal', 'lens', 'post', 'pillar', 'tile'] },
  dead_link_abyss: { a: '#8a5aff', b: '#2a1f40', c: '#cdbfff', d: '#4fd6ff', f: '#3a2a5a', g: 'X', kinds: ['window', 'grave', 'crystal', 'pillar', 'post', 'crack'] },
};
const PROP = {
  bush(x, X, Y, P, r, k) { const s = k; disc(x, X, Y - 5 * s, 6 * s, P.a); disc(x, X - 6 * s, Y - 3 * s, 4 * s, P.a); disc(x, X + 6 * s, Y - 3 * s, 4 * s, P.a); disc(x, X - 2 * s, Y - 7 * s, 3 * s, '#ffffff33'); },
  rock(x, X, Y, P, r, k) { disc(x, X, Y - 4 * k, 6 * k, P.b); disc(x, X + 5 * k, Y - 2 * k, 4 * k, P.b); R(x, '#ffffff33', X - 3 * k, Y - 8 * k, 3 * k, 1); },
  books(x, X, Y, P, r, k) { const cols = ['#a0522d', '#2e6fbf', '#c0392b', '#6a3f8a', '#2f8a5a']; const n = 2 + Math.floor(r() * 4); for (let i = 0; i < n; i++) { R(x, cols[(i + Math.floor(r() * 5)) % 5], X - 6 * k + (r() - 0.5) * 2, Y - (i + 1) * 3 * k, 12 * k, 3 * k); R(x, P.c, X - 6 * k, Y - (i + 1) * 3 * k + 1, 12 * k, 1); } },
  pages(x, X, Y, P, r, k) { for (let i = 0; i < 4; i++) { const px = X - 8 + r() * 16, py = Y - 3 - r() * 3; R(x, P.c, px, py, 5, 3); R(x, '#9aa0a8', px + 1, py + 1, 3, 1); } },
  mush(x, X, Y, P, r, k) { R(x, P.c, X - 1 * k, Y - 6 * k, 3 * k, 6 * k); disc(x, X, Y - 7 * k, 4 * k, P.d); R(x, '#ffffff', X - 2 * k, Y - 9 * k, 1, 1); },
  post(x, X, Y, P, r, k) { R(x, P.b, X - 1, Y - 16 * k, 2, 16 * k); R(x, P.b, X - 8, Y - 20 * k, 16, 9); R(x, P.c, X - 7, Y - 19 * k, 14, 7); text(x, P.g, X - 1, Y - 18 * k, P.b); },
  reeds(x, X, Y, P, r, k) { for (let i = 0; i < 6; i++) { const h = 6 + r() * 10; R(x, '#3a8a5a', X - 6 + i * 2, Y - h * k, 1, h * k); } R(x, P.d, X - 3, Y - 14 * k, 2, 3); },
  screen(x, X, Y, P, r, k) { R(x, P.b, X - 1, Y - 6 * k, 2, 6 * k); R(x, P.b, X - 9 * k, Y - 18 * k, 18 * k, 12 * k); R(x, '#0a1020', X - 8 * k, Y - 17 * k, 16 * k, 10 * k); R(x, P.d, X - 6 * k, Y - 13 * k, Math.round((4 + r() * 8) * k), 2); R(x, P.c, X - 2, Y - 15 * k, 1, 3); },
  buoy(x, X, Y, P, r, k) { disc(x, X, Y - 5 * k, 5 * k, P.d); R(x, '#ffffff', X - 5 * k, Y - 6 * k, 10 * k, 2); },
  puddle(x, X, Y, P, r, k) { disc(x, X, Y - 1, 4, P.f); R(x, P.f, X - 9, Y - 2, 18, 3); R(x, '#ffffff66', X - 4, Y - 2, 4, 1); },
  brazier(x, X, Y, P, r, k) { R(x, P.b, X - 4 * k, Y - 6 * k, 8 * k, 6 * k); R(x, P.b, X - 6 * k, Y - 8 * k, 12 * k, 2); disc(x, X, Y - 11 * k, 3 * k, P.a); disc(x, X, Y - 12 * k, 2 * k, P.d); },
  bubble(x, X, Y, P, r, k) { R(x, P.c, X - 9 * k, Y - 16 * k, 18 * k, 10 * k); R(x, P.c, X - 4 * k, Y - 6 * k, 3, 3); for (let i = 0; i < 3; i++) R(x, P.b, X - 6 * k, Y - 14 * k + i * 3, Math.round((8 + r() * 6) * k), 1); },
  pillar(x, X, Y, P, r, k) { const h = (14 + r() * 14) * k; R(x, P.b, X - 4 * k, Y - h, 8 * k, h); R(x, '#ffffff22', X - 3 * k, Y - h, 2, h); R(x, P.b, X - 6 * k, Y - 3, 12 * k, 3); for (let i = 0; i < 3; i++) R(x, P.b, X - 4 * k + r() * 8 * k, Y - h - 2, 2, 2); },
  ash(x, X, Y, P, r, k) { for (let i = 0; i < 8; i++) R(x, i % 2 ? '#3a3030' : P.d, X - 8 + r() * 16, Y - 2 - r() * 2, 2, 1); },
  lamp(x, X, Y, P, r, k) { R(x, P.b, X - 1, Y - 22 * k, 2, 22 * k); R(x, P.b, X - 4, Y - 24 * k, 8, 3); disc(x, X, Y - 26 * k, 3, P.a); x.globalAlpha = 0.25; disc(x, X, Y - 26 * k, 7, P.a); x.globalAlpha = 1; },
  badge(x, X, Y, P, r, k) { R(x, P.b, X - 1, Y - 10 * k, 2, 10 * k); disc(x, X, Y - 14 * k, 5 * k, P.d); text(x, String(1 + Math.floor(r() * 9)).replace(/[235678]/, '9'), X - 1, Y - 16 * k, '#ffffff'); },
  coil(x, X, Y, P, r, k) { for (let i = 0; i < 3; i++) ring(x, X, Y - 3 - i, 6 - i, i % 2 ? P.a : P.b, 12, 1); },
  crate(x, X, Y, P, r, k) { const n = 1 + Math.floor(r() * 3); for (let i = 0; i < n; i++) { const bx = X - 6 * k + (i === 2 ? 4 : i * 10 - 4), by = Y - (i === 2 ? 20 : 10) * k; R(x, P.b, bx, by, 10 * k, 10 * k); R(x, P.a, bx + 1, by + 1, 10 * k - 2, 10 * k - 2); R(x, P.b, bx + 1, by + 4 * k, 10 * k - 2, 1); } },
  cart(x, X, Y, P, r, k) { R(x, '#9aa0a8', X - 8, Y - 12, 16, 1); for (let i = 0; i < 4; i++) R(x, '#9aa0a8', X - 8 + i * 5, Y - 12, 1, 8); R(x, '#9aa0a8', X - 8, Y - 5, 16, 1); R(x, '#9aa0a8', X + 8, Y - 15, 1, 4); disc(x, X - 5, Y - 2, 2, '#222'); disc(x, X + 5, Y - 2, 2, '#222'); },
  cactus(x, X, Y, P, r, k) { R(x, P.d, X - 2 * k, Y - 18 * k, 4 * k, 18 * k); R(x, P.d, X - 7 * k, Y - 12 * k, 3 * k, 6 * k); R(x, P.d, X - 7 * k, Y - 8 * k, 6 * k, 2 * k); for (let i = 0; i < 4; i++) R(x, '#0a3020', X - 1, Y - 16 * k + i * 4, 2, 1); },
  tag(x, X, Y, P, r, k) { R(x, P.c, X - 5, Y - 6, 10, 5); R(x, P.b, X - 5, Y - 6, 2, 2); text(x, '$', X - 1, Y - 6, P.d); },
  cloud(x, X, Y, P, r, k) { puff(x, X, Y - 5 * k, 4 * k, P.a); },
  dish(x, X, Y, P, r, k) { R(x, P.b, X - 1, Y - 10 * k, 2, 10 * k); disc(x, X + 2, Y - 14 * k, 5 * k, P.c); disc(x, X + 3, Y - 14 * k, 3 * k, P.b); },
  pylon(x, X, Y, P, r, k) { R(x, P.b, X - 2, Y - 20 * k, 4, 20 * k); for (let i = 0; i < 3; i++) { R(x, P.d, X - 1 - i, Y - 24 * k + i + i * 6, 3 + i * 2, 1); } },
  crystal(x, X, Y, P, r, k) { const h = (8 + r() * 10) * k; for (let i = 0; i < h; i++) { const w = Math.max(1, Math.round((1 - Math.abs(i - h * 0.35) / h) * 5 * k)); R(x, P.a, X - w, Y - h + i, w * 2, 1); } R(x, P.c, X - 1, Y - h + 2, 1, Math.round(h * 0.4)); },
  sock(x, X, Y, P, r, k) { R(x, P.b, X - 1, Y - 18 * k, 2, 18 * k); for (let i = 0; i < 4; i++) R(x, i % 2 ? '#ffffff' : P.d, X + 1 + i * 3, Y - 18 * k, 3, 4 - Math.floor(i / 2)); },
  lens(x, X, Y, P, r, k) { R(x, P.b, X - 3, Y - 4, 6, 4); R(x, P.b, X - 1, Y - 12 * k, 2, 8 * k); ring(x, X, Y - 17 * k, 5 * k, P.a, 16, 2); x.globalAlpha = 0.3; disc(x, X, Y - 17 * k, 4 * k, P.c); x.globalAlpha = 1; },
  tile(x, X, Y, P, r, k) { R(x, P.c, X - 8, Y - 3, 16, 3); R(x, P.d, X - 6, Y - 2, 6, 1); },
  window(x, X, Y, P, r, k) { const w = 18 * k, h = 13 * k; R(x, P.b, X - 1, Y - 6, 2, 6); R(x, '#c0c4d0', X - w / 2, Y - h - 6, w, h); R(x, '#3a50a0', X - w / 2, Y - h - 6, w, 3); R(x, '#ff3a5a', X + w / 2 - 3, Y - h - 6, 3, 3); R(x, '#ffffff', X - w / 2 + 2, Y - h, w - 4, h - 8); },
  grave(x, X, Y, P, r, k) { R(x, P.b, X - 6 * k, Y - 14 * k, 12 * k, 14 * k); disc(x, X, Y - 14 * k, 6 * k, P.b); text(x, '404', X - 5, Y - 12 * k, P.c); },
  crack(x, X, Y, P, r, k) { let cx = X - 8, cy = Y - 2; x.fillStyle = '#000000aa'; for (let i = 0; i < 12; i++) { x.fillRect(Math.round(cx), Math.round(cy), 2, 1); cx += 1.5; cy += r() < 0.5 ? -0.6 : 0.6; } R(x, P.d, X - 1, Y - 2, 1, 1); },
};
const FLAT = new Set(['puddle', 'ash', 'pages', 'tag', 'tile', 'crack']);
const roomArt = new Map();
export function roomDeco(zoneId, room) {
  const key = zoneId + ':' + room.key + ':' + room.seed;
  if (roomArt.has(key)) return roomArt.get(key);
  const Z = ZDECO[zoneId], r = rng(room.seed * 7919 + 13), c = cv(ROOM_W, H), x = c.getContext('2d');
  const tall = Z.kinds.filter((k) => !FLAT.has(k)), flat = Z.kinds.filter((k) => FLAT.has(k));
  // Room type: about a third are open clearings (no foreground layer, denser props).
  const open = r() < 0.33;
  // back props, spaced out along the room; some rooms get one big landmark
  let X = 8 + r() * 24;
  const land = r() < 0.45 ? Math.floor(r() * 4) : -1;
  for (let i = 0; X < ROOM_W - 8; i++) {
    const kind = tall[Math.floor(r() * tall.length)], k = i === land ? 2.4 : 1.1 + r() * 0.7;
    PROP[kind](x, Math.round(X), GROUND_Y + 5 + Math.round(r() * 4), Z, r, k);
    X += (open ? 22 : 36) + r() * (open ? 36 : 60) + (i === land ? 34 : 0);
  }
  // floor decals scattered on the walkable band
  for (let i = 0, n = 3 + Math.floor(r() * 4); i < n; i++) { const kind = flat.length && r() < 0.7 ? flat[Math.floor(r() * flat.length)] : 'pages'; if (PROP[kind]) PROP[kind](x, 20 + r() * (ROOM_W - 40), TOP + 8 + r() * (BOT - TOP - 10), Z, r, 1); }
  // a few floor tint patches so the ground isn't uniform
  x.globalAlpha = 0.18; for (let i = 0; i < 6; i++) { const px = r() * ROOM_W, py = TOP + r() * (BOT - TOP); R(x, i % 2 ? Z.f : '#000000', px, py, 14 + r() * 30, 2 + r() * 3); } x.globalAlpha = 1;
  const washes = [null, null, '#ffd08a', '#8ab4ff', '#c08aff', '#8affc8'];
  const art = { canvas: c, far: Math.floor(r() * TW), mid: Math.floor(r() * TW), flip: r() < 0.5, open, wash: washes[Math.floor(r() * washes.length)] };
  roomArt.set(key, art); return art;
}
const SPEED = 42;
const ELCOL = { fire: '#ff6a2b', water: '#3a8dff', nature: '#5fcf3a', electric: '#ffe14a', earth: '#b07a45', wind: '#aef2ec', light: '#ffe39a', dark: '#a66bff' };

export class AdventureScene {
  constructor(game, zone, layout, hooks) {
    this.g = game; this.zone = zone; this.L = layout; this.hooks = hooks; this.parts = new Particles();
    this.col = ELCOL[zone.el] || '#ffffff';
    this.p = { x: 60, y: (TOP + BOT) / 2 + 4, dir: 1 };
    this.cam = 0; this.keys = {}; this.target = null; this.fade = 0; this.bigMap = false;
    this.anim = 'idle'; this.t0 = 0; this.near = null;
    // adventure together: friend = where my friend's partner is; remote = enemies are moved by the host's game
    this.friend = null; this.remote = !!hooks.remote;
    this.enterRoom(layout.start, null);
  }
  get formId() { return homeForm(this.g.s); }
  get room() { return this.L.rooms.get(this.key); }
  nb(dc, dr) { const r = this.room; return this.L.rooms.get(roomKey(r.c + dc, r.r + dr)); }
  stopY(s) { return TOP + 4 + s.y * (BOT - TOP - 6); }
  portalX(room, dr) { return 120 + ((room.seed >> (dr > 0 ? 2 : 5)) % 160); } // where the up/down portals sit

  enterRoom(key, from) {
    this.key = key; this.L.rooms.get(key).seen = true;
    for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const n = this.nb(dc, dr); if (n) n.known = true; }
    const p = this.p;
    if (from === 'e') p.x = ROOM_W - 12; else if (from === 'w') p.x = 12; // walked left: arrive at the right edge; walked right: at the left edge
    else if (from === 'n') { p.x = this.portalX(this.room, 1) + 18; p.y = BOT - 10; } // went up: arrive beside this room's front portal (so it stays visible)
    else if (from === 's') { p.x = this.portalX(this.room, -1); p.y = TOP + 6; } // went down: arrive at its back portal
    this.target = null; this.fade = 1; this.near = null;
    for (const f of this.room.foes) { this.initFoe(f); f.tx = f.x; f.ty = f.y; f.wait = 1 + Math.random() * 2; f.cool = Math.max(f.cool || 0, 1.2); if (this.remote) f.jump = true; }
    this.hooks.onRoom?.(this.room, key === this.L.boss);
  }
  initFoe(f) {
    if (f.init) return; f.init = true;
    f.y = typeof f.y === 'number' && f.y <= 1 ? this.stopY(f) : f.y; f.tx = f.x; f.ty = f.y; f.wait = 1 + Math.random() * 2;
    f.t0 ||= performance.now() - Math.random() * 1000;
  }
  // my friend's partner, as their game reports it
  setFriend(d) {
    const f = this.friend;
    if (!f || f.k !== d.k) this.friend = { ...d, tx: d.x, ty: d.y, t0: performance.now() };
    else { if (d.anim !== f.anim) f.t0 = performance.now(); Object.assign(f, d, { x: f.x, y: f.y, tx: d.x, ty: d.y }); }
  }
  // the host's game reports where the enemies in my room are
  setFoes(k, list) {
    const room = this.L.rooms.get(k); if (!room) return;
    for (const [id, x, y, dir, cool] of list) {
      const f = room.foes.find((o) => o.id === id); if (!f) continue;
      this.initFoe(f);
      if (f.jump || k !== this.key) { f.x = x; f.y = y; f.jump = false; }
      f.nx = x; f.ny = y; f.dir = dir; f.cool = cool;
    }
  }
  findFoe(id) { for (const r of this.L.rooms.values()) { const f = r.foes.find((o) => o.id === id); if (f) return { f, room: r }; } return null; }
  dropFoe(id) { const hit = this.findFoe(id); if (!hit) return; hit.room.foes = hit.room.foes.filter((o) => o !== hit.f); for (const o of hit.room.foes) o.cool = Math.max(o.cool || 0, 2); if (hit.room === this.room) this.parts.burst('spark', hit.f.x - this.cam, hit.f.y - 10, 18, { col: '#00f0ff', speed: 45, size: 2 }); }
  // move the enemies (solo, or on the host's game for both players); true if one caught someone
  simFoes(dt, meActive) {
    const fr = this.friend && !this.friend.busy && this.L.rooms.has(this.friend.k) ? this.friend : null;
    const keys = fr && fr.k !== this.key ? [this.key, fr.k] : [this.key];
    for (const k of keys) {
      const room = this.L.rooms.get(k), targets = [];
      if (k === this.key && meActive) targets.push({ who: 'me', x: this.p.x, y: this.p.y });
      if (fr && fr.k === k) targets.push({ who: 'friend', x: fr.x, y: fr.y });
      for (const f of room.foes) {
        this.initFoe(f);
        f.cool = Math.max(0, (f.cool || 0) - dt);
        let t = null, d = Infinity;
        for (const c of targets) { const cd = Math.hypot(c.x - f.x, c.y - f.y); if (cd < d) { d = cd; t = c; } }
        let tx = f.tx, ty = f.ty, sp = 12;
        if (t && d < 56 && f.cool <= 0) { tx = t.x; ty = t.y; sp = 19; f.wait = 0; }
        else if (f.wait > 0) { f.wait -= dt; tx = f.x; ty = f.y; }
        const ex = tx - f.x, ey = ty - f.y, ed = Math.hypot(ex, ey);
        if (ed > 1) { f.x += (ex / ed) * sp * dt; f.y += (ey / ed) * sp * dt * 0.75; if (Math.abs(ex) > 1) f.dir = Math.sign(ex); }
        else if (f.wait <= 0) { f.tx = Math.max(30, Math.min(ROOM_W - 30, f.x + (Math.random() - 0.5) * 140)); f.ty = TOP + 4 + Math.random() * (BOT - TOP - 8); f.wait = 0.8 + Math.random() * 2.2; }
        f.y = Math.max(TOP, Math.min(BOT, f.y));
        if (t && Math.abs(t.x - f.x) < 13 && Math.abs(t.y - f.y) < 8 && f.cool <= 0) {
          if (t.who === 'me') { this.paused = true; this.keys = {}; this.target = null; this.drag = false; }
          this.hooks.onEncounter?.(f, t.who, room); return true;
        }
      }
    }
    return false;
  }
  headY() { return this.p.y - spriteHeight(this.formId) - 8; }
  say(t, ms) { bubble(t, this.p.x - this.cam, this.headY(), ms); }
  setAnim(a) { if (this.anim !== a) { this.anim = a; this.t0 = performance.now(); } }

  // input: hold or drag on the screen to walk toward the finger
  enter() {
    const cv = document.getElementById('view');
    const at = (e) => { const r = cv.getBoundingClientRect(); return { x: ((e.clientX - r.left) / r.width) * W + this.cam, y: ((e.clientY - r.top) / r.height) * H }; };
    this._down = (e) => { if (this.bigMap) { this.bigMap = false; return; } this.drag = true; this.target = at(e); };
    this._move = (e) => { if (this.drag) this.target = at(e); };
    this._up = () => { this.drag = false; };
    this._kd = (e) => { const k = { ArrowLeft: 'l', ArrowRight: 'r', ArrowUp: 'u', ArrowDown: 'd' }[e.key]; if (k) { this.keys[k] = true; e.preventDefault(); } };
    this._ku = (e) => { const k = { ArrowLeft: 'l', ArrowRight: 'r', ArrowUp: 'u', ArrowDown: 'd' }[e.key]; if (k) this.keys[k] = false; };
    cv.addEventListener('pointerdown', this._down); window.addEventListener('pointermove', this._move); window.addEventListener('pointerup', this._up); window.addEventListener('pointercancel', this._up);
    window.addEventListener('keydown', this._kd); window.addEventListener('keyup', this._ku);
    this.cv = cv;
  }
  leave() {
    this.cv?.removeEventListener('pointerdown', this._down); window.removeEventListener('pointermove', this._move); window.removeEventListener('pointerup', this._up); window.removeEventListener('pointercancel', this._up);
    window.removeEventListener('keydown', this._kd); window.removeEventListener('keyup', this._ku);
  }

  update(dt) {
    this.parts.update(dt);
    this.fade = Math.max(0, this.fade - dt * 3);
    const fr = this.friend;
    if (fr) { const k = Math.min(1, dt * 10); fr.x += (fr.tx - fr.x) * k; fr.y += (fr.ty - fr.y) * k; }
    if (this.remote) for (const f of this.room.foes) if (f.nx != null) { const k = Math.min(1, dt * 10); f.x += (f.nx - f.x) * k; f.y += (f.ny - f.y) * k; }
    if (this.paused) { this.setAnim('idle'); if (!this.remote && fr) this.simFoes(dt, false); return; }
    const p = this.p, k = this.keys;
    let vx = (k.r ? 1 : 0) - (k.l ? 1 : 0), vy = (k.d ? 1 : 0) - (k.u ? 1 : 0);
    if (vx || vy) this.target = null;
    else if (this.target) {
      const dx = this.target.x - p.x, dy = Math.max(TOP, Math.min(BOT, this.target.y)) - p.y, d = Math.hypot(dx, dy);
      if (d < 2) { if (!this.drag) this.target = null; } else { vx = dx / d; vy = dy / d; }
    }
    const m = Math.hypot(vx, vy);
    if (m > 0) {
      const sp = (this.g.s.p.energy < 15 ? 0.65 : 1) * SPEED;
      p.x += (vx / m) * sp * dt; p.y += (vy / m) * sp * dt * 0.75;
      if (Math.abs(vx) > 0.2) p.dir = Math.sign(vx);
      this.setAnim('walk');
    } else this.setAnim(this.g.s.p.energy < 15 ? 'tired' : 'idle');
    p.y = Math.max(TOP, Math.min(BOT, p.y));
    // room exits
    if (p.x < 4) { if (this.nb(-1, 0)) return this.enterRoom(this.nb(-1, 0).key, 'e'); p.x = 4; }
    if (p.x > ROOM_W - 4) { if (this.nb(1, 0)) return this.enterRoom(this.nb(1, 0).key, 'w'); p.x = ROOM_W - 4; }
    const up = this.nb(0, -1), dn = this.nb(0, 1), tg = this.target;
    // a tap stops a couple of pixels short of the target, so a tap on a portal counts as heading into it
    if (up && p.y <= TOP + 3 && Math.abs(p.x - this.portalX(this.room, -1)) < 10 && (vy < 0 || (tg && tg.y <= TOP + 2))) return this.enterRoom(up.key, 'n');
    if (dn && p.y >= BOT - 3 && Math.abs(p.x - this.portalX(this.room, 1)) < 12 && (vy > 0 || (tg && tg.y >= BOT - 2))) return this.enterRoom(dn.key, 's');
    this.cam = Math.max(0, Math.min(ROOM_W - W, p.x - W / 2));
    // roaming corrupted data: wander, chase when close, fight on contact
    if (!this.remote && this.simFoes(dt, true)) return;
    // points of interest
    let near = null;
    for (const s of this.room.stops) if (Math.abs(s.x - p.x) < 10 && Math.abs(this.stopY(s) - p.y) < 8) near = s;
    if (this.key === this.L.boss && Math.abs(p.x - (ROOM_W - 60)) < 18 && p.y < TOP + 16) near = 'gate';
    if (near !== this.near) { this.near = near; if (near && near !== 'gate' && !near.done) { near.done = true; this.hooks.onStop(near); } else this.hooks.onNear?.(near); }
  }

  draw(x, now) {
    const room = this.room, cam = this.cam;
    drawZone(x, this.zone.id, cam, now, roomDeco(this.zone.id, room));
    // edges: arrows where a neighbour exists, a faded wall where it doesn't
    for (const [side, n] of [[-1, this.nb(-1, 0)], [1, this.nb(1, 0)]]) {
      const ex = side < 0 ? 0 - cam : ROOM_W - cam; if (ex < -10 || ex > W + 10) continue;
      if (n) { const bx = side < 0 ? ex + 4 : ex - 10; for (let k = 0; k < 3; k++) chevron(x, bx + (side < 0 ? 0 : 0), TOP + 6 + k * 12, side, this.col, now + k * 200); }
      else { x.fillStyle = '#00000055'; x.fillRect(side < 0 ? ex : ex - 6, TOP - 6, 6, BOT - TOP + 12); }
    }
    const up = this.nb(0, -1), dn = this.nb(0, 1);
    const items = [];
    if (up) items.push({ y: TOP - 1, draw: () => portal(x, this.portalX(room, -1) - cam, TOP, this.col, now, -1) });
    if (dn) items.push({ y: BOT + 3, draw: () => portal(x, this.portalX(room, 1) - cam, BOT + 2, this.col, now, 1) });
    if (this.key === this.L.boss) items.push({ y: TOP + 2, draw: () => drawGate(x, ROOM_W - 60 - cam, TOP + 4, this.col, now) });
    for (const s of room.stops) items.push({ y: this.stopY(s), draw: () => marker(x, s, s.x - cam, this.stopY(s), now) });
    for (const f of room.foes) items.push({ y: f.y, draw: () => { const a = f.cool > 0 && Math.floor(now / 120) % 2 ? 0.45 : 1; drawSprite(x, f.gid, 'walk', now - f.t0, f.x - cam, f.y, { dir: f.dir, alpha: a }); if (f.wild) { const sy = f.y - spriteHeight(f.gid) - 6 + Math.sin(now / 200) * 1.5, sx = f.x - cam; x.fillStyle = '#ffd23f'; x.fillRect(sx - 1, sy - 3, 2, 6); x.fillRect(sx - 3, sy - 1, 6, 2); } } });
    items.push({ y: this.p.y, draw: () => drawSprite(x, this.formId, this.anim, now - this.t0, this.p.x - cam, this.p.y, { dir: this.p.dir }) });
    const fr = this.friend;
    if (fr && fr.k === this.key) items.push({ y: fr.y, draw: () => {
      drawSprite(x, fr.formId, fr.anim || 'idle', now - fr.t0, fr.x - cam, fr.y, { dir: fr.dir || 1, alpha: fr.busy ? 0.55 : 1 });
    } });
    if (fr && fr.k === this.key && !this.bigMap) nameTag(fr.name || '', fr.x - cam, fr.y - spriteHeight(fr.formId) - 3); else nameTag('', null);
    items.sort((a, b) => a.y - b.y).forEach((it) => it.draw());
    if (this.target && !this.drag) { x.globalAlpha = 0.6; ring(x, this.target.x - cam, Math.max(TOP, Math.min(BOT, this.target.y)), 3, '#ffffff', 6, 1); x.globalAlpha = 1; }
    this.parts.draw(x);
    moveBubble(this.p.x - cam, this.headY());
    this.drawMap(x, now, this.bigMap);
    if (this.fade > 0) { x.globalAlpha = this.fade; x.fillStyle = '#000'; x.fillRect(0, 0, W, H); x.globalAlpha = 1; }
  }
  drawMap(x, now, big) {
    const cw = big ? 26 : 7, ch = big ? 18 : 5, g = big ? 4 : 1;
    const mw = COLS * (cw + g) - g, mh = ROWS * (ch + g) - g;
    const ox = big ? Math.round((W - mw) / 2) : W - mw - 5, oy = big ? Math.round((H - mh) / 2) : 5;
    if (big) { x.fillStyle = '#000000cc'; x.fillRect(0, 0, W, H); }
    else { x.fillStyle = '#00000088'; x.fillRect(ox - 2, oy - 2, mw + 4, mh + 4); }
    for (const r of this.L.rooms.values()) {
      if (!r.seen && !r.known) continue;
      const rx = ox + r.c * (cw + g), ry = oy + r.r * (ch + g);
      if (r.seen) { x.fillStyle = this.col; x.globalAlpha = 0.8; x.fillRect(rx, ry, cw, ch); x.globalAlpha = 1; }
      else { x.fillStyle = '#ffffff55'; x.fillRect(rx, ry, cw, 1); x.fillRect(rx, ry + ch - 1, cw, 1); x.fillRect(rx, ry, 1, ch); x.fillRect(rx + cw - 1, ry, 1, ch); }
      if (r.key === this.L.boss && (r.seen || r.known)) { x.fillStyle = '#ff3a3a'; const s = big ? 4 : 2; x.fillRect(rx + cw - s - (big ? 2 : 0), ry + (big ? 2 : 0), s, s); }
      if (big && r.seen) for (const f of r.foes) { x.fillStyle = f.wild ? '#ffd23f' : '#ff3a5a'; x.fillRect(rx + 2 + (f.x / ROOM_W) * (cw - 6), ry + 3 + ((f.y - TOP) / (BOT - TOP)) * (ch - 8), 2, 2); }
      if (big && r.seen) for (const s of r.stops) if (!s.done) { x.fillStyle = STOPS[s.kind].col; x.fillRect(rx + 2 + (s.x / ROOM_W) * (cw - 6), ry + 3 + s.y * (ch - 8), 2, 2); }
      const fr = this.friend;
      if (fr && r.key === fr.k && Math.floor(now / 300) % 2 === 1) { x.fillStyle = '#ff9be0'; if (big) { const px = rx + (fr.x / ROOM_W) * (cw - 3), py = ry + ((fr.y - TOP) / (BOT - TOP)) * (ch - 3); x.fillRect(px, py, 3, 3); } else x.fillRect(rx + 2, ry + 1, cw - 4, ch - 2); }
      if (r.key === this.key && Math.floor(now / 300) % 2 === 0) { x.fillStyle = '#ffffff'; if (big) { const px = rx + (this.p.x / ROOM_W) * (cw - 3), py = ry + ((this.p.y - TOP) / (BOT - TOP)) * (ch - 3); x.fillRect(px, py, 3, 3); } else x.fillRect(rx + 2, ry + 1, cw - 4, ch - 2); }
    }
  }
}
function chevron(x, cx, cy, dir, col, t) {
  x.globalAlpha = 0.5 + 0.4 * Math.sin(t / 200); x.fillStyle = col;
  for (let k = 0; k < 4; k++) { x.fillRect(Math.round(cx + (dir > 0 ? k : 3 - k)), cy + k, 2, 1); x.fillRect(Math.round(cx + (dir > 0 ? k : 3 - k)), cy + 6 - k, 2, 1); }
  x.globalAlpha = 1;
}
function portal(x, px, py, col, t, dir) { // dir -1: back (up) portal standing at the rear; 1: front (down) pad
  if (dir < 0) {
    R(x, '#1a1a24', px - 9, py - 24, 3, 24); R(x, '#1a1a24', px + 6, py - 24, 3, 24); R(x, '#1a1a24', px - 10, py - 27, 20, 4);
    x.globalAlpha = 0.45 + 0.2 * Math.sin(t / 220); R(x, col, px - 6, py - 23, 12, 23); x.globalAlpha = 1;
    R(x, col, px - 9, py - 26, 18, 1);
    x.fillStyle = '#ffffff'; for (let k = 0; k < 3; k++) x.fillRect(px - k, py - 19 + k, 1 + 2 * k, 1); x.fillRect(px, py - 16, 1, 5);
  } else {
    // floor pad leading down: dark rim, glowing centre and a bobbing down-arrow so it reads as a way out
    x.fillStyle = '#1a1a24'; x.beginPath(); x.ellipse(px, py - 2, 14, 4.5, 0, 0, Math.PI * 2); x.fill();
    x.globalAlpha = 0.6 + 0.3 * Math.sin(t / 220); x.fillStyle = col; x.beginPath(); x.ellipse(px, py - 2, 12, 3.4, 0, 0, Math.PI * 2); x.fill(); x.globalAlpha = 1;
    const ay = py - 16 + Math.round(Math.sin(t / 180) * 2);
    R(x, '#1a1a24', px - 5, ay - 1, 11, 7); x.fillStyle = '#ffffff'; x.fillRect(px - 1, ay, 3, 2); for (let k = 0; k < 4; k++) x.fillRect(px - 4 + k, ay + 2 + k, 9 - 2 * k, 1);
  }
}
function marker(x, s, sx, sy, now) {
  if (sx < -20 || sx > W + 20) return;
  const k = STOPS[s.kind];
  x.globalAlpha = s.done ? 0.3 : 1;
  x.fillStyle = k.col + '66'; x.beginPath(); x.ellipse(sx, sy, 8, 2.5, 0, 0, Math.PI * 2); x.fill();
  const by = sy - 20 + Math.round(Math.sin(now / 300 + s.x) * 1.5);
  R(x, '#000000aa', sx - 7, by - 1, 14, 12); R(x, k.col, sx - 6, by, 12, 10); R(x, '#ffffff55', sx - 6, by, 12, 2);
  text(x, k.glyph, sx - textW(k.glyph) / 2, by + 3, '#101018');
  R(x, k.col, sx - 1, by + 10, 2, 8);
  x.globalAlpha = 1;
}
function drawGate(x, gx, gy, col, now) {
  R(x, '#1a1a24', gx - 22, gy - 52, 8, 54); R(x, '#1a1a24', gx + 14, gy - 52, 8, 54); R(x, '#1a1a24', gx - 26, gy - 60, 52, 10);
  R(x, col, gx - 24, gy - 58, 48, 2); R(x, col, gx - 20, gy - 48, 2, 48); R(x, col, gx + 18, gy - 48, 2, 48);
  x.globalAlpha = 0.35 + 0.15 * Math.sin(now / 250); R(x, col, gx - 14, gy - 48, 28, 48); x.globalAlpha = 1;
  text(x, 'X', gx - 1.5, gy - 57, '#101018');
}

// Remove a defeated foe, or knock the partner back after running away.
AdventureScene.prototype.resolveFoe = function (foe, outcome) {
  const room = this.room;
  if (outcome === 'win') { room.foes = room.foes.filter((f) => f !== foe); for (const f of room.foes) f.cool = Math.max(f.cool || 0, 2); this.parts.burst('spark', foe.x - this.cam, foe.y - 10, 18, { col: '#00f0ff', speed: 45, size: 2 }); }
  else { foe.cool = 3; this.p.x = Math.max(8, Math.min(ROOM_W - 8, this.p.x + (this.p.x < foe.x ? -26 : 26))); }
  this.paused = false;
};
