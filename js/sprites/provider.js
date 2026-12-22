// Single source of animation frames for the game.
// Priority: user-imported sprite pack for that form -> procedurally generated frames.
import { renderFrame, ANIMS, formHeight } from './generator.js';
import { loadPackFrames } from './importer.js';

const packs = new Map();    // user packs: formId -> { name, flip, res, anims: {anim: [canvas]} }
const builtin = new Map();  // bundled partner art (assets/partners), used when no user pack
const moveAnims = new Map(); // `${formId}:${moveId}` -> { frames: [{c, ax, ay}], res, impact }

// Signature attack animations (assets/partners/moves.json). Frames face right, anchored at the feet.
async function initMoveAnims() {
  const man = await (await fetch('assets/partners/moves.json')).json();
  const imgs = {};
  for (const [moveId, m] of Object.entries(man)) {
    const img = imgs[m.src] ||= await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = m.src; });
    const frames = m.frames.map(([x, y, w, h, ax, ay]) => { const c = document.createElement('canvas'); c.width = w; c.height = h; c.getContext('2d').drawImage(img, x, y, w, h, 0, 0, w, h); return { c, ax, ay }; });
    moveAnims.set(`${m.form}:${moveId}`, { frames, res: m.res, impact: m.impact });
  }
}
export const moveAnim = (formId, moveId) => (packs.has(formId) ? null : moveAnims.get(`${formId}:${moveId}`) || null);

// Load bundled sprite atlases (the player's own Bitlink lines).
export async function initBuiltin() {
  if (builtin.size) return;
  try {
    const man = await (await fetch('assets/partners/partners.json')).json();
    await Promise.all(Object.entries(man).map(async ([formId, m]) => {
      const img = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = m.src; });
      const cut = ([x, y, w, h]) => { const c = document.createElement('canvas'); c.width = w; c.height = h; c.getContext('2d').drawImage(img, x, y, w, h, 0, 0, w, h); return c; };
      const raw = Object.fromEntries(Object.entries(m.anims).map(([a, list]) => [a, list.map(cut)]));
      // one canvas size per form, feet bottom-centred, so switching anims never jumps
      const all = Object.values(raw).flat();
      const W = Math.max(...all.map((f) => f.width)), H = Math.max(...all.map((f) => f.height));
      const norm = (f) => { const c = document.createElement('canvas'); c.width = W; c.height = H; c.getContext('2d').drawImage(f, Math.floor((W - f.width) / 2), H - f.height); return c; };
      const anims = Object.fromEntries(Object.entries(raw).map(([a, l]) => [a, l.map(norm)]));
      builtin.set(formId, { flip: m.flip, res: m.res, anims, h: Math.max(...anims.idle.map((f) => trimH(f))) / m.res,
        sw: Math.max(...raw.idle.map((f) => f.width)) / m.res, sh: Math.max(...raw.idle.map((f) => f.height)) / m.res });
    }));
  } catch (e) { console.warn('builtin sprites unavailable, using generated art', e); }
  try { await initMoveAnims(); } catch (e) { console.warn('attack animations unavailable', e); }
}
// Register frames drawn at runtime (adventure enemies). anims: {anim: [canvas]}, all the same size.
export function registerSprite(formId, anims, res = 1) {
  builtin.set(formId, { flip: false, res, anims, h: Math.max(...anims.idle.map((f) => trimH(f))) / res,
    sw: anims.idle[0].width / res * 0.8, sh: anims.idle[0].height / res * 0.8 });
}
function trimH(c) {
  const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
  for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) if (d[(y * c.width + x) * 4 + 3]) return c.height - y;
  return c.height;
}

export async function initPacks(state) {
  packs.clear(); boxCache.clear();
  for (const formId of Object.keys(state.packs || {})) {
    try { const p = await loadPackFrames(formId, state.packs[formId]); if (p) packs.set(formId, p); } catch (e) { console.warn('pack load', formId, e); }
  }
}
export function setPack(formId, pack) { if (pack) packs.set(formId, pack); else packs.delete(formId); boxCache.clear(); }
export function hasPack(formId) { return packs.has(formId); }
export function hasArt(formId) { return packs.has(formId) || builtin.has(formId); }
export function packName(formId) { return packs.get(formId)?.name || null; }

const FALLBACK = { run: 'walk', walk: 'idle', attack: 'idle', hurt: 'idle', sleep: 'idle', happy: 'idle', eat: 'idle', tired: 'sleep', guard: 'idle' };

// Returns { frame: canvas, flip: boolean } for the given time.
export function frameAt(formId, anim, tMs) {
  tMs = Math.max(0, tMs || 0);
  const pk = packs.get(formId) || builtin.get(formId);
  if (pk) {
    let a = anim, list = pk.anims[a];
    while ((!list || !list.length) && FALLBACK[a]) { a = FALLBACK[a]; list = pk.anims[a]; }
    if (!list || !list.length) list = Object.values(pk.anims).find((l) => l.length) || [];
    if (list.length) {
      const ms = anim === 'run' ? 110 : ANIMS[anim]?.ms || 300;
      return { frame: list[Math.floor(tMs / ms) % list.length], flip: !!pk.flip, custom: true, res: pk.res || autoRes(list[0]), still: list.length === 1, sw: pk.sw, sh: pk.sh };
    }
  }
  if (!(anim in ANIMS)) anim = FALLBACK[anim] in ANIMS ? FALLBACK[anim] : 'idle';
  const def = ANIMS[anim];
  const i = Math.floor(tMs / def.ms) % def.frames.length;
  return { frame: renderFrame(formId, anim, i), flip: false, custom: false, res: 1 };
}
// user-imported sheets can be large: shrink anything taller than ~64 world px
const autoRes = (f) => Math.max(1, Math.ceil(f.height / 64));

// Visual height in world pixels (for speech bubbles, hit effects, tap areas).
export function spriteHeight(formId) {
  const b = builtin.get(formId);
  if (b && !packs.has(formId)) return b.h;
  const p = packs.get(formId);
  if (p) { const f = (p.anims.idle || Object.values(p.anims)[0])[0]; return f.height / (p.res || autoRes(f)); }
  return formHeight(formId);
}

export function animLength(anim) { const d = ANIMS[anim]; return d ? d.ms * d.frames.length : 400; }

// Bundled frames share one padded canvas per form (sized to its widest pose), so fitting the
// canvas into a box shrinks the creature. These fit the visible pixels instead.
const boxCache = new Map();
export function contentBox(formId, anim = 'idle') {
  const key = `${packs.has(formId) ? 'p' : builtin.has(formId) ? 'b' : 'g'}:${formId}:${anim}`;
  let b = boxCache.get(key); if (b) return b;
  const seen = new Set(); let x0 = Infinity, y0 = Infinity, x1 = -1, y1 = -1, W = 1, H = 1;
  for (let t = 0; t < 4000 && seen.size < 16; t += 40) {
    const f = frameAt(formId, anim, t).frame; if (seen.has(f)) continue; seen.add(f); W = f.width; H = f.height;
    const d = f.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, W, H).data;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (d[(y * W + x) * 4 + 3] > 16) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  }
  b = x1 < 0 ? { x: 0, y: 0, w: W, h: H } : { x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 };
  boxCache.set(key, b); return b;
}
// Draw a form so its visible pixels fit bw x bh, feet centred on (cx, by). The idle pose sets the
// scale (so switching anims doesn't resize it); wider poses shrink only as much as they must to fit.
export function drawFitted(g, formId, anim, tMs, cx, by, bw, bh) {
  const r = frameAt(formId, anim, tMs), f = r.frame, ref = contentBox(formId, 'idle'), b = anim === 'idle' ? ref : contentBox(formId, anim);
  const k = Math.min(bw / ref.w, bh / ref.h, bw / b.w, bh / b.h);
  const bx = r.flip ? f.width - b.x - b.w : b.x, dx = cx - (bx + b.w / 2) * k, dy = by - (b.y + b.h) * k;
  g.save(); if (r.flip) { g.translate(dx + f.width * k, dy); g.scale(-1, 1); g.drawImage(f, 0, 0, f.width * k, f.height * k); } else g.drawImage(f, dx, dy, f.width * k, f.height * k); g.restore();
  return r;
}
// A frame cropped to the form's visible pixels (already mirrored if the art faces left).
export function croppedFrame(formId, anim = 'idle', tMs = 0) {
  const r = frameAt(formId, anim, tMs), b = contentBox(formId, anim), c = document.createElement('canvas'); c.width = b.w; c.height = b.h;
  const g = c.getContext('2d'); g.imageSmoothingEnabled = false;
  if (r.flip) { g.translate(b.w, 0); g.scale(-1, 1); g.drawImage(r.frame, -(r.frame.width - b.x - b.w), -b.y); } else g.drawImage(r.frame, -b.x, -b.y);
  return { frame: c, flip: false, res: r.res };
}

// Static portrait canvas (for menus)
export function portrait(formId, size = 64) {
  const { res } = frameAt(formId, 'idle', 0);
  const c = document.createElement('canvas'); c.width = size * 2; c.height = size * 2; c.style.width = c.style.height = size + 'px'; size *= 2;
  const x = c.getContext('2d'); x.imageSmoothingEnabled = res > 1;
  drawFitted(x, formId, 'idle', 0, size / 2, size * 0.98, size * 0.96, size * 0.96);
  return c;
}
