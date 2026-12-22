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
  packs.clear();
  for (const formId of Object.keys(state.packs || {})) {
    try { const p = await loadPackFrames(formId, state.packs[formId]); if (p) packs.set(formId, p); } catch (e) { console.warn('pack load', formId, e); }
  }
}
export function setPack(formId, pack) { if (pack) packs.set(formId, pack); else packs.delete(formId); }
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

// Static portrait canvas (for menus)
export function portrait(formId, size = 64) {
  const { frame, flip, res } = frameAt(formId, 'idle', 0);
  const c = document.createElement('canvas'); c.width = size * 2; c.height = size * 2; c.style.width = c.style.height = size + 'px'; size *= 2;
  const x = c.getContext('2d'); x.imageSmoothingEnabled = res > 1;
  const s = Math.min(size / frame.width, size / frame.height);
  const w = frame.width * s, h = frame.height * s;
  x.save(); if (flip) { x.translate(size, 0); x.scale(-1, 1); }
  x.drawImage(frame, (size - w) / 2, size - h, w, h); x.restore();
  return c;
}
