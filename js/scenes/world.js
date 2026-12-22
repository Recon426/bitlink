// Pixel-art environments drawn procedurally at the screen's native resolution.
export const W = 200, H = 170, GROUND_Y = 118;

const THEMES = {
  meadow:  { sky: [['#7fd4ff', '#bfeaff'], ['#ff9a6a', '#ffd29a'], ['#1a1f4a', '#3a3f7a']], hill: '#5cbf6a', hill2: '#3e9a56', ground: '#8fd85a', ground2: '#74c24a', detail: '#5aa83c', path: '#e6d39a', grid: '#ffffff22', prop: 'tree' },
  shore:   { sky: [['#6fd0ff', '#d6f6ff'], ['#ff8a7a', '#ffd6a0'], ['#102040', '#2a4a7a']], hill: '#2aa7d8', hill2: '#1a86c0', ground: '#f2dba0', ground2: '#e6c886', detail: '#d4b06a', path: '#ffffff', grid: '#ffffff22', prop: 'palm', water: true },
  circuit: { sky: [['#2a2f5a', '#5a4a9a'], ['#3a2a6a', '#b05aa0'], ['#0a0c1e', '#1e1a40']], hill: '#2a3a6a', hill2: '#1e2a50', ground: '#2c3550', ground2: '#262e46', detail: '#4fd6ff', path: '#ff4fb0', grid: '#4fd6ff33', prop: 'tower', neon: true },
  tundra:  { sky: [['#9ad0ff', '#e6f4ff'], ['#c8a0ff', '#ffd6e6'], ['#0c1830', '#1c3050']], hill: '#dfeeff', hill2: '#b8d0ea', ground: '#f4f8ff', ground2: '#e2ecf8', detail: '#b0c8e0', path: '#c8e6ff', grid: '#ffffff33', prop: 'crystal', snow: true },
  arena:   { sky: [['#3a1a4a', '#a04a6a'], ['#3a1a4a', '#a04a6a'], ['#120a1e', '#3a1a3a']], hill: '#4a2a5a', hill2: '#36203f', ground: '#6a5a7a', ground2: '#5a4a6a', detail: '#ffd23f', path: '#ffd23f', grid: '#ffd23f22', prop: 'pillar' },
};

export function timeOfDay(d = new Date()) {
  const h = d.getHours() + d.getMinutes() / 60;
  if (h >= 7 && h < 17.5) return 0; // day
  if ((h >= 17.5 && h < 19.5) || (h >= 5.5 && h < 7)) return 1; // dusk/dawn
  return 2; // night
}

function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

const cache = new Map();
export function background(theme, tod) {
  const key = theme + tod;
  if (cache.has(key)) return cache.get(key);
  const T = THEMES[theme] || THEMES.meadow;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const x = c.getContext('2d'); const R = rng(theme.length * 999 + 7);
  const [top, bot] = T.sky[tod];
  // dithered sky bands
  const bands = 8;
  for (let i = 0; i < bands; i++) {
    const t = i / (bands - 1);
    x.fillStyle = mixHex(top, bot, t);
    x.fillRect(0, Math.floor((i * GROUND_Y) / bands), W, Math.ceil(GROUND_Y / bands) + 1);
  }
  for (let y = 0; y < GROUND_Y; y += 2) for (let xx = (y / 2) % 2; xx < W; xx += 2) if (R() < 0.04) { x.fillStyle = '#ffffff10'; x.fillRect(xx, y, 1, 1); }
  // sun / moon
  if (tod === 2) {
    for (let i = 0; i < 40; i++) { x.fillStyle = R() < 0.3 ? '#fff6c0' : '#ffffff'; x.fillRect(Math.floor(R() * W), Math.floor(R() * (GROUND_Y - 40)), 1, 1); }
    disc(x, 160, 24, 9, '#fff6d8'); disc(x, 164, 21, 8, mixHex(top, bot, 0.2));
  } else disc(x, 158, tod === 1 ? 70 : 26, tod === 1 ? 12 : 10, tod === 1 ? '#ffb06a' : '#fff6b0');
  // far hills / skyline
  if (T.neon) {
    for (let i = 0; i < 14; i++) { const bw = 8 + R() * 12, bh = 20 + R() * 45, bx = i * 15 - 4; x.fillStyle = T.hill2; x.fillRect(bx, GROUND_Y - 14 - bh, bw, bh + 14); for (let wy = GROUND_Y - 10 - bh; wy < GROUND_Y - 16; wy += 5) for (let wx = bx + 2; wx < bx + bw - 2; wx += 4) if (R() < 0.45) { x.fillStyle = R() < 0.5 ? '#4fd6ff' : '#ff4fb0'; x.fillRect(Math.floor(wx), Math.floor(wy), 2, 2); } }
  } else {
    ridge(x, R, GROUND_Y - 34, 22, T.hill2, 0.05);
    ridge(x, R, GROUND_Y - 18, 14, T.hill, 0.09);
  }
  if (T.water) { x.fillStyle = '#2aa7d8'; x.fillRect(0, GROUND_Y - 14, W, 14); x.fillStyle = '#6fd6ff'; for (let i = 0; i < 30; i++) x.fillRect(Math.floor(R() * W), GROUND_Y - 13 + Math.floor(R() * 12), 3, 1); }
  if (T.snow) { x.fillStyle = '#ffffff'; for (let i = 0; i < 8; i++) { const px = R() * W; x.fillRect(px, GROUND_Y - 32 + R() * 6, 6, 2); } }
  // ground with perspective grid
  x.fillStyle = T.ground; x.fillRect(0, GROUND_Y, W, H - GROUND_Y);
  for (let y = GROUND_Y; y < H; y += 1) { if ((y - GROUND_Y) % 2 === 0 && y > GROUND_Y + 2) { x.fillStyle = T.ground2; for (let xx = 0; xx < W; xx += 4) if (((xx + y) / 4) % 2 < 1) x.fillRect(xx, y, 2, 1); } }
  x.strokeStyle = T.grid; x.lineWidth = 1;
  for (let i = -10; i <= 10; i++) { x.beginPath(); x.moveTo(W / 2 + i * 6, GROUND_Y); x.lineTo(W / 2 + i * 30, H); x.stroke(); }
  for (let k = 1; k < 7; k++) { const y = GROUND_Y + Math.pow(k / 6, 1.8) * (H - GROUND_Y); x.beginPath(); x.moveTo(0, Math.floor(y) + 0.5); x.lineTo(W, Math.floor(y) + 0.5); x.stroke(); }
  x.fillStyle = T.ground2; x.fillRect(0, GROUND_Y, W, 2);
  for (let i = 0; i < 60; i++) { x.fillStyle = T.detail; const gx = Math.floor(R() * W), gy = GROUND_Y + 4 + Math.floor(R() * (H - GROUND_Y - 6)); x.fillRect(gx, gy, 1, 2); x.fillRect(gx + 2, gy + 1, 1, 1); }
  props(x, R, T);
  if (tod === 2) { x.fillStyle = '#0a1030'; x.globalAlpha = theme === 'circuit' ? 0.15 : 0.32; x.fillRect(0, 0, W, H); x.globalAlpha = 1; }
  if (tod === 1) { x.fillStyle = '#ff7a3a'; x.globalAlpha = 0.1; x.fillRect(0, 0, W, H); x.globalAlpha = 1; }
  cache.set(key, c);
  return c;
}

function props(x, R, T) {
  const at = [[16, GROUND_Y + 2], [182, GROUND_Y + 6]];
  for (const [px, py] of at) {
    if (T.prop === 'tree') {
      x.fillStyle = '#7a4a2a'; x.fillRect(px - 2, py - 22, 4, 24); x.fillStyle = '#5a3418'; x.fillRect(px + 1, py - 22, 1, 24);
      blob(x, px, py - 30, 12, '#3e9a56'); blob(x, px - 2, py - 33, 9, '#5cbf6a'); blob(x, px - 4, py - 35, 4, '#8fe07a');
      x.fillStyle = '#4fd6ff'; x.fillRect(px - 6, py - 28, 2, 2); x.fillRect(px + 5, py - 34, 2, 2);
    } else if (T.prop === 'palm') {
      x.fillStyle = '#a0703a'; for (let i = 0; i < 28; i++) x.fillRect(px - 2 + Math.round(Math.sin(i / 8) * 3), py - i, 4, 1);
      x.fillStyle = '#2f9a4a'; for (let a = 0; a < 5; a++) { const ang = -2.6 + a * 0.55; for (let r = 0; r < 14; r++) x.fillRect(px + Math.cos(ang) * r, py - 28 + Math.sin(ang) * r + r * r * 0.03, 2, 2); }
    } else if (T.prop === 'tower') {
      x.fillStyle = '#1e2a50'; x.fillRect(px - 5, py - 40, 10, 42); x.fillStyle = '#4fd6ff'; for (let y = py - 36; y < py; y += 6) x.fillRect(px - 3, y, 6, 2); x.fillStyle = '#ff4fb0'; x.fillRect(px - 1, py - 46, 2, 6);
    } else if (T.prop === 'crystal') {
      x.fillStyle = '#9ad8ff'; x.beginPath(); x.moveTo(px, py - 30); x.lineTo(px + 7, py - 8); x.lineTo(px, py); x.lineTo(px - 7, py - 8); x.fill();
      x.fillStyle = '#dff4ff'; x.fillRect(px - 2, py - 22, 2, 10);
    } else if (T.prop === 'pillar') {
      x.fillStyle = '#8a6a9a'; x.fillRect(px - 5, py - 38, 10, 40); x.fillStyle = '#ffd23f'; x.fillRect(px - 7, py - 40, 14, 3); x.fillRect(px - 7, py - 2, 14, 3);
    }
  }
}

function ridge(x, R, base, amp, col, freq) {
  x.fillStyle = col; const ph = R() * 10;
  for (let i = 0; i < W; i++) { const h = Math.round(amp * (0.55 + 0.45 * Math.sin(i * freq + ph) * Math.cos(i * freq * 0.37 + ph))); x.fillRect(i, base - h, 1, GROUND_Y - base + h); }
}
function disc(x, cx, cy, r, col) { x.fillStyle = col; for (let y = -r; y <= r; y++) { const w = Math.round(Math.sqrt(r * r - y * y)); x.fillRect(cx - w, cy + y, w * 2, 1); } }
function blob(x, cx, cy, r, col) { disc(x, cx, cy, r, col); }
export function mixHex(a, b, t) {
  const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
  const ch = (s) => Math.round(((pa >> s) & 255) + (((pb >> s) & 255) - ((pa >> s) & 255)) * t);
  return '#' + ((1 << 24) | (ch(16) << 16) | (ch(8) << 8) | ch(0)).toString(16).slice(1);
}

// Animated foreground layer: clouds, data motes, snow, water sparkle.
export function drawAmbient(x, theme, tod, t) {
  const T = THEMES[theme] || THEMES.meadow;
  if (!T.neon) {
    x.fillStyle = tod === 2 ? '#ffffff22' : '#ffffffcc';
    for (let i = 0; i < 3; i++) { const cx = ((t * 0.004 * (i + 1) + i * 80) % (W + 60)) - 30, cy = 14 + i * 13; cloud(x, Math.floor(cx), cy); }
  }
  // drifting data motes
  for (let i = 0; i < 10; i++) {
    const px = (i * 37 + Math.sin(t / 1400 + i) * 8 + W) % W, py = GROUND_Y - 10 - ((t / 40 + i * 23) % 90);
    x.fillStyle = T.neon ? (i % 2 ? '#4fd6ff' : '#ff4fb0') : tod === 2 ? '#bff4ff' : '#ffffff';
    x.globalAlpha = 0.35 + 0.35 * Math.sin(t / 300 + i);
    x.fillRect(Math.floor(px), Math.floor(py), i % 3 ? 1 : 2, i % 3 ? 1 : 2);
  }
  x.globalAlpha = 1;
  if (T.snow) { x.fillStyle = '#ffffff'; for (let i = 0; i < 30; i++) x.fillRect(Math.floor((i * 29 + Math.sin(t / 900 + i) * 6 + W) % W), Math.floor((t / 30 + i * 41) % H), 1, 1); }
  if (T.water) { x.fillStyle = '#ffffff'; for (let i = 0; i < 6; i++) if (Math.sin(t / 200 + i * 2) > 0.6) x.fillRect((i * 33 + 10) % W, GROUND_Y - 12 + (i * 5) % 10, 2, 1); }
  if (tod === 2 && !T.neon) { for (let i = 0; i < 5; i++) { const a = Math.sin(t / 500 + i * 1.7); if (a > 0.2) { x.fillStyle = '#eaff7a'; x.globalAlpha = a; x.fillRect(Math.floor(30 + i * 34 + Math.sin(t / 900 + i) * 10), Math.floor(GROUND_Y - 8 + Math.cos(t / 700 + i) * 6), 1, 1); } } x.globalAlpha = 1; }
}
function cloud(x, cx, cy) { x.fillRect(cx, cy, 22, 4); x.fillRect(cx + 4, cy - 3, 12, 3); x.fillRect(cx + 8, cy - 5, 6, 2); x.fillRect(cx - 3, cy + 1, 3, 2); }
