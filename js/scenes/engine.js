// Canvas loop, sprite drawing, overlay text and particles shared by all scenes.
import { drawPart } from './movefx.js';
import { W, H } from './world.js';
export const SCALE = 3; // backing pixels per world pixel
import { frameAt } from '../sprites/provider.js';

let ctx, canvas, overlay, scene = null, last = 0;
const tmp = document.createElement('canvas');
const tctx = tmp.getContext('2d');

let swipe0 = null;
export function initEngine(cv, ov) {
  canvas = cv; overlay = ov; canvas.width = W * SCALE; canvas.height = H * SCALE; ctx = canvas.getContext('2d');
  const loop = (now) => {
    const dt = Math.min(0.05, (now - last) / 1000 || 0); last = now;
    if (scene) { try { scene.update?.(dt, now); ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0); ctx.imageSmoothingEnabled = false; ctx.clearRect(0, 0, W, H); scene.draw(ctx, now); } catch (e) { console.error(e); } }
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
  canvas.addEventListener('pointerdown', (e) => {
    const r = canvas.getBoundingClientRect();
    scene?.tap?.(((e.clientX - r.left) / r.width) * W, ((e.clientY - r.top) / r.height) * H);
    swipe0 = { x: e.clientX, y: e.clientY, t: performance.now(), w: r.width };
  });
  // Horizontal swipe across the screen (home: visit another team member's habitat).
  const endSwipe = (e) => {
    const s0 = swipe0; swipe0 = null; if (!s0) return;
    const dx = e.clientX - s0.x, dy = e.clientY - s0.y;
    if (Math.abs(dx) > s0.w * 0.18 && Math.abs(dx) > Math.abs(dy) * 1.5 && performance.now() - s0.t < 700) scene?.swipe?.(dx < 0 ? 1 : -1);
  };
  canvas.addEventListener('pointerup', endSwipe);
  canvas.addEventListener('pointercancel', () => (swipe0 = null));
}
export function setScene(s) { scene?.leave?.(); scene = s; overlay.innerHTML = ''; s?.enter?.(); }
export const getScene = () => scene;
export const getOverlay = () => overlay;

// Draw a creature with its feet at (x, y). dir: 1 faces right, -1 faces left.
export function drawSprite(x, formId, anim, t, px, py, o = {}) {
  const { frame, flip, res = 1, still, sw: bw, sh: bh } = frameAt(formId, anim, t);
  const sc = (o.scale || 1) / res;
  if (still && (anim === 'idle' || anim === 'tired')) py -= Math.round((Math.sin(t / 380) + 1) * 0.6); // breathe
  const fw = frame.width * sc, fh = frame.height * sc;
  let facing = (o.dir || 1) * (flip ? -1 : 1);
  if (o.shadow !== false) {
    x.fillStyle = 'rgba(0,0,0,.22)';
    const sw = Math.max(10, (bw ? Math.min(bw, bh * 1.2) * (o.scale || 1) : Math.min(fw, fh * 1.2)) * 0.32);
    x.beginPath(); x.ellipse(Math.round(px), Math.round(py), sw, Math.max(2, sw * 0.22), 0, 0, Math.PI * 2); x.fill();
  }
  let src = frame;
  if (o.tint) {
    tmp.width = frame.width; tmp.height = frame.height;
    tctx.clearRect(0, 0, tmp.width, tmp.height); tctx.globalCompositeOperation = 'source-over'; tctx.drawImage(frame, 0, 0);
    tctx.globalCompositeOperation = 'source-atop'; tctx.globalAlpha = o.tintAmt ?? 1; tctx.fillStyle = o.tint; tctx.fillRect(0, 0, tmp.width, tmp.height);
    tctx.globalAlpha = 1; tctx.globalCompositeOperation = 'source-over'; src = tmp;
  }
  x.save();
  x.globalAlpha = o.alpha ?? 1;
  x.translate(Math.round(px), Math.round(py));
  if (facing < 0) x.scale(-1, 1);
  // Generated frames have ~3px empty space under the feet; custom frames are cropped tight.
  const foot = frame.width === 64 && frame.height === 64 ? 2 * sc : 0;
  x.imageSmoothingEnabled = false;
  x.drawImage(src, Math.round((-fw / 2) * SCALE) / SCALE, Math.round((-fh + foot) * SCALE) / SCALE, fw, fh);
  x.restore();
  return { w: fw, h: fh };
}

// One frame of a signature attack. Frames face right; dir -1 mirrors them.
export function drawMoveFrame(x, fr, res, px, py, dir = 1, o = {}) {
  const sc = 1 / res, w = fr.c.width * sc, h = fr.c.height * sc;
  if (o.shadow !== false) {
    x.fillStyle = 'rgba(0,0,0,.22)'; const sw = Math.max(10, Math.min(w, h * 1.2) * 0.3);
    x.beginPath(); x.ellipse(Math.round(px), Math.round(py), sw, Math.max(2, sw * 0.22), 0, 0, Math.PI * 2); x.fill();
  }
  x.save(); x.globalAlpha = o.alpha ?? 1;
  x.translate(Math.round(px), Math.round(py)); if (dir < 0) x.scale(-1, 1);
  x.imageSmoothingEnabled = res < 1;
  x.drawImage(fr.c, Math.round(-fr.ax * sc * SCALE) / SCALE, Math.round(-fr.ay * sc * SCALE) / SCALE, w, h);
  x.restore();
}

// Overlay helpers (DOM over canvas, positioned in screen %)
export function pos(el, x, y) { el.style.left = (x / W) * 100 + '%'; el.style.top = (y / H) * 100 + '%'; }
export function floatText(text, x, y, color = '#fff', size) {
  const el = document.createElement('div'); el.className = 'float'; el.textContent = text; el.style.color = color;
  if (size) el.style.fontSize = size + 'px';
  pos(el, x, y); overlay.appendChild(el); setTimeout(() => el.remove(), 1150);
}
let bubbleEl = null, bubbleT = 0;
export function bubble(text, x, y, ms = 2400) {
  bubbleEl?.remove(); clearTimeout(bubbleT);
  if (!text) return;
  const el = document.createElement('div'); el.className = 'bubble'; el.textContent = text; pos(el, Math.max(30, Math.min(W - 30, x)), Math.max(18, y));
  overlay.appendChild(el); bubbleEl = el; bubbleT = setTimeout(() => el.remove(), ms);
}
// a small name tag that follows a sprite (adventure together); hidden when x is null
let tagEl = null;
export function nameTag(name, x, y) {
  if (x == null) { tagEl?.remove(); tagEl = null; return; }
  if (!tagEl?.isConnected) { tagEl = document.createElement('div'); tagEl.className = 'nametag'; overlay.appendChild(tagEl); }
  if (tagEl.textContent !== name) tagEl.textContent = name;
  pos(tagEl, x, Math.max(10, y));
}
export function moveBubble(x, y) { if (bubbleEl?.isConnected) pos(bubbleEl, Math.max(30, Math.min(W - 30, x)), Math.max(18, y)); }
export function banner(title, sub = '') {
  const el = document.createElement('div'); el.className = 'banner';
  el.innerHTML = (sub ? `<small></small>` : '') + '<span></span>';
  if (sub) el.querySelector('small').textContent = sub;
  el.querySelector('span').textContent = title;
  overlay.appendChild(el); setTimeout(() => el.remove(), 1700);
}
export function flash() { const el = document.createElement('div'); el.className = 'flash'; overlay.appendChild(el); setTimeout(() => el.remove(), 520); }

// Particles ---------------------------------------------------------------
export class Particles {
  constructor() { this.list = []; }
  add(kind, x, y, o = {}) { this.list.push({ kind, x, y, k: o.k, dark: o.dark, vx: o.vx ?? (Math.random() - 0.5) * 20, vy: o.vy ?? -20 - Math.random() * 20, life: o.life ?? 1.2, max: o.life ?? 1.2, col: o.col, g: o.g ?? 0, size: o.size ?? 1 }); }
  burst(kind, x, y, n, o = {}) { for (let i = 0; i < n; i++) { const a = Math.random() * Math.PI * 2, sp = (o.speed ?? 40) * (0.4 + Math.random() * 0.8); this.add(kind, x, y, { ...o, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp }); } }
  update(dt) { for (const p of this.list) { p.x += p.vx * dt; p.y += p.vy * dt; p.vy += p.g * dt; p.life -= dt; } this.list = this.list.filter((p) => p.life > 0); }
  draw(x) {
    for (const p of this.list) {
      x.globalAlpha = Math.min(1, p.life / p.max * 1.5);
      const X = Math.round(p.x), Y = Math.round(p.y);
      if (p.kind === 'heart') { x.fillStyle = p.col || '#ff5a8a'; x.fillRect(X - 2, Y - 1, 2, 2); x.fillRect(X + 1, Y - 1, 2, 2); x.fillRect(X - 2, Y, 5, 2); x.fillRect(X - 1, Y + 2, 3, 1); x.fillRect(X, Y + 3, 1, 1); }
      else if (p.kind === 'z') { x.fillStyle = '#ffffff'; x.fillRect(X, Y, 4, 1); x.fillRect(X + 2, Y + 1, 1, 1); x.fillRect(X + 1, Y + 2, 1, 1); x.fillRect(X, Y + 3, 4, 1); }
      else if (p.kind === 'note') { x.fillStyle = p.col || '#ffd23f'; x.fillRect(X + 2, Y - 4, 1, 5); x.fillRect(X, Y, 3, 2); x.fillRect(X + 3, Y - 4, 2, 1); }
      else if (p.kind === 'fx') drawPart(x, p, X, Y, performance.now());
      else if (p.kind === 'sweat') { x.fillStyle = '#9ad8ff'; x.fillRect(X, Y, 1, 2); x.fillRect(X - 1, Y + 1, 3, 2); }
      else { const s = p.size; x.fillStyle = p.col || '#ffffff'; x.fillRect(X, Y, s, s); if (s > 1) { x.fillRect(X - 1, Y + s / 2 - 0.5, s + 2, 1); } }
    }
    x.globalAlpha = 1;
  }
}
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
