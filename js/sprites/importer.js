// Import sprite sheets the player already has on their device (PNG/GIF/WebP).
// Everything stays local: frames are sliced in the browser and stored in IndexedDB.
//
// Slicing: detect the background (transparent or the corner colour), find connected
// sprite regions, and return them as individual frames ordered left-to-right, top-to-bottom.

const DB = 'bitlink-packs', STORE = 'frames';
function db() {
  return new Promise((res, rej) => {
    const r = indexedDB.open(DB, 1);
    r.onupgradeneeded = () => r.result.createObjectStore(STORE);
    r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
  });
}
async function put(key, val) { const d = await db(); return new Promise((res, rej) => { const t = d.transaction(STORE, 'readwrite'); t.objectStore(STORE).put(val, key); t.oncomplete = res; t.onerror = () => rej(t.error); }); }
async function get(key) { const d = await db(); return new Promise((res, rej) => { const t = d.transaction(STORE).objectStore(STORE).get(key); t.onsuccess = () => res(t.result); t.onerror = () => rej(t.error); }); }
async function del(key) { const d = await db(); return new Promise((res) => { const t = d.transaction(STORE, 'readwrite'); t.objectStore(STORE).delete(key); t.oncomplete = res; t.onerror = res; }); }

export function fileToImage(file) {
  return new Promise((res, rej) => { const url = URL.createObjectURL(file); const im = new Image(); im.onload = () => res(im); im.onerror = rej; im.src = url; });
}

export function sliceSheet(img, { gap = 1, minSize = 8 } = {}) {
  const w = img.naturalWidth || img.width, h = img.naturalHeight || img.height;
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0);
  const d = x.getImageData(0, 0, w, h).data;
  // background = most common of the 4 corners (or transparent)
  const corner = (px, py) => { const i = (py * w + px) * 4; return [d[i], d[i + 1], d[i + 2], d[i + 3]]; };
  const cs = [corner(0, 0), corner(w - 1, 0), corner(0, h - 1), corner(w - 1, h - 1)];
  const keyOf = (c) => c.join(','); const cnt = {};
  cs.forEach((c) => (cnt[keyOf(c)] = (cnt[keyOf(c)] || 0) + 1));
  const bg = cs.find((c) => cnt[keyOf(c)] === Math.max(...Object.values(cnt)));
  const isBg = (i) => d[i + 3] < 16 || (bg[3] > 16 && Math.abs(d[i] - bg[0]) < 6 && Math.abs(d[i + 1] - bg[1]) < 6 && Math.abs(d[i + 2] - bg[2]) < 6);
  const solid = new Uint8Array(w * h);
  for (let p = 0; p < w * h; p++) solid[p] = isBg(p * 4) ? 0 : 1;
  const seen = new Uint8Array(w * h), boxes = [];
  const stack = [];
  for (let p = 0; p < w * h; p++) {
    if (!solid[p] || seen[p]) continue;
    let x0 = w, y0 = h, x1 = 0, y1 = 0, n = 0;
    stack.push(p); seen[p] = 1;
    while (stack.length) {
      const q = stack.pop(), qx = q % w, qy = (q / w) | 0; n++;
      if (qx < x0) x0 = qx; if (qx > x1) x1 = qx; if (qy < y0) y0 = qy; if (qy > y1) y1 = qy;
      for (let dy = -gap; dy <= gap; dy++) for (let dx = -gap; dx <= gap; dx++) {
        const nx = qx + dx, ny = qy + dy; if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
        const r = ny * w + nx; if (solid[r] && !seen[r]) { seen[r] = 1; stack.push(r); }
      }
    }
    if (x1 - x0 + 1 >= minSize && y1 - y0 + 1 >= minSize && n > minSize * 2) boxes.push({ x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 });
  }
  // reading order: rows by vertical overlap, then x
  boxes.sort((a, b) => a.y - b.y);
  const rows = [];
  for (const b of boxes) {
    const row = rows.find((r) => b.y < r.y + r.h * 0.6 && b.y + b.h > r.y + r.h * 0.4);
    if (row) { row.items.push(b); row.y = Math.min(row.y, b.y); row.h = Math.max(row.y + row.h, b.y + b.h) - row.y; } else rows.push({ y: b.y, h: b.h, items: [b] });
  }
  const ordered = rows.flatMap((r) => r.items.sort((a, b) => a.x - b.x));
  return ordered.slice(0, 200).map((b) => {
    const fc = document.createElement('canvas'); fc.width = b.w; fc.height = b.h;
    const fx = fc.getContext('2d'); fx.drawImage(c, b.x, b.y, b.w, b.h, 0, 0, b.w, b.h);
    if (bg[3] > 16) { // knock out solid background colour
      const id = fx.getImageData(0, 0, b.w, b.h);
      for (let i = 0; i < id.data.length; i += 4) if (Math.abs(id.data[i] - bg[0]) < 6 && Math.abs(id.data[i + 1] - bg[1]) < 6 && Math.abs(id.data[i + 2] - bg[2]) < 6) id.data[i + 3] = 0;
      fx.putImageData(id, 0, 0);
    }
    return fc;
  });
}

// Normalise frames of one anim set onto equal-size canvases aligned at the feet.
function normalise(frames) {
  const W = Math.max(...frames.map((f) => f.width)), H = Math.max(...frames.map((f) => f.height));
  return frames.map((f) => { const c = document.createElement('canvas'); c.width = W; c.height = H; c.getContext('2d').drawImage(f, Math.floor((W - f.width) / 2), H - f.height); return c; });
}

// meta: { name, flip, anims: { idle: [frameIndex...], ... } } ; frames: canvases from sliceSheet
export async function savePack(formId, meta, frames) {
  const anims = {};
  for (const a in meta.anims) if (meta.anims[a].length) anims[a] = meta.anims[a].map((i) => frames[i].toDataURL('image/png'));
  await put(formId, anims);
  return { name: meta.name || '', flip: !!meta.flip, anims: Object.fromEntries(Object.keys(anims).map((a) => [a, anims[a].length])) };
}
export async function deletePack(formId) { await del(formId); }

const urlToCanvas = (u) => new Promise((res, rej) => { const im = new Image(); im.onload = () => { const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; c.getContext('2d').drawImage(im, 0, 0); res(c); }; im.onerror = rej; im.src = u; });

export async function loadPackFrames(formId, meta) {
  const data = await get(formId); if (!data) return null;
  const anims = {};
  const all = [];
  for (const a in data) { anims[a] = await Promise.all(data[a].map(urlToCanvas)); all.push(...anims[a]); }
  // same canvas size for the whole pack, so the sprite doesn't jump between anims
  const norm = normalise(all); let k = 0;
  for (const a in anims) anims[a] = anims[a].map(() => norm[k++]);
  return { name: meta.name, flip: meta.flip, anims };
}
