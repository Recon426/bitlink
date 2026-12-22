// Link Evolution cutscene: a full-screen pixel-art sequence that works with any
// form's sprite (built-in atlas, imported pack or generated art).
// Stages: data storm -> light rings -> shatter into pixels -> vortex -> rebuild -> reveal.
import { croppedFrame } from '../sprites/provider.js';
import { getFormEntry, STAGE_NAMES } from '../data/species.js';
import { ELEMENTS } from '../data/types.js';
import { sfx } from '../core/audio.js';
import { playCry } from '../core/cry.js';

const T = { intro: 700, charge: 1900, shatter: 2700, vortex: 3600, rebuild: 4500, flash: 4800, end: 6800 };
const ease = (t) => t * t * (3 - 2 * t);
const clamp01 = (v) => Math.max(0, Math.min(1, v));
const seg = (t, a, b) => clamp01((t - a) / (b - a));

export function playEvoCutscene(game, { from, to, warp = false, name }) {
  return new Promise((resolve) => {
    const toEntry = getFormEntry(to), fromEntry = getFormEntry(from);
    const el = ELEMENTS[toEntry?.species.el]?.color || '#4fd6ff';
    const root = document.createElement('div');
    root.className = 'evoscene';
    root.innerHTML = `<canvas></canvas>
      <div class="evo-title"><small>${warp ? 'WARP UPDATE' : 'LINK UPDATE'}</small><b></b></div>
      <div class="evo-name"><b></b><em>update complete!</em><span></span></div>
      <button class="evo-skip" aria-label="Skip evolution scene">Skip ›</button>
      <div class="evo-tap">Tap to continue</div>`;
    root.style.setProperty('--evo', el);
    document.body.appendChild(root);
    const nameEl = root.querySelector('.evo-name');
    root.querySelector('.evo-title b').textContent = `${fromEntry?.form.name || game.s?.p?.name || ''} updating...`;
    nameEl.querySelector('b').textContent = name || toEntry?.form.name || to;
    nameEl.querySelector('span').textContent = `${STAGE_NAMES[toEntry?.form.stage || 1] || ''} · ${ELEMENTS[toEntry?.species.el]?.name || ''}`;

    const cv = root.querySelector('canvas'), x = cv.getContext('2d');
    const dpr = Math.min(3, window.devicePixelRatio || 1);
    let W = 0, H = 0, U = 4, cx = 0, cy = 0, spriteH = 0;
    let A = null, B = null; // sprite images + particle lists for from/to
    const resize = () => {
      W = cv.width = Math.round(innerWidth * dpr); H = cv.height = Math.round(innerHeight * dpr);
      U = Math.max(3, Math.round(Math.min(W, H) / 110)); // one "pixel" of the effect
      cx = W / 2; cy = H * 0.47; spriteH = Math.min(H * 0.34, W * 0.62);
      A = prep(from, fromEntry); B = prep(to, toEntry);
    };
    // Render a form's idle frame to a canvas at display size and sample it into pixel particles.
    function prep(formId, entry) {
      const { frame, flip } = croppedFrame(formId, 'idle', 0);
      // larger stages appear bigger, so the growth is felt
      const st = entry?.form.stage || 1, h = spriteH * (0.62 + st * 0.095);
      const s = Math.min(h / frame.height, (W * 0.8) / frame.width);
      const w = Math.max(1, Math.round(frame.width * s)), hh = Math.max(1, Math.round(frame.height * s));
      const c = document.createElement('canvas'); c.width = w; c.height = hh;
      const g = c.getContext('2d'); g.imageSmoothingEnabled = false;
      if (flip) { g.translate(w, 0); g.scale(-1, 1); }
      g.drawImage(frame, 0, 0, w, hh);
      // white silhouette copy
      const wc = document.createElement('canvas'); wc.width = w; wc.height = hh;
      const wg = wc.getContext('2d'); wg.drawImage(c, 0, 0); wg.globalCompositeOperation = 'source-in'; wg.fillStyle = '#fff'; wg.fillRect(0, 0, w, hh);
      const data = g.getImageData(0, 0, w, hh).data, parts = [], step = U * 1.6;
      const ox = cx - w / 2, oy = cy + spriteH * 0.5 - hh;
      for (let yy = 0; yy < hh; yy += step) for (let xx = 0; xx < w; xx += step) {
        const i = (Math.floor(yy) * w + Math.floor(xx)) * 4;
        if (data[i + 3] > 100) {
          const a = Math.random() * Math.PI * 2;
          parts.push({ hx: ox + xx, hy: oy + yy, col: `rgb(${data[i]},${data[i + 1]},${data[i + 2]})`, a, r: 0.3 + Math.random() * 0.7, d: Math.random() * 0.35, sp: 0.6 + Math.random() * 0.8 });
        }
      }
      return { c, wc, w, h: hh, ox, oy, parts };
    }
    resize(); window.addEventListener('resize', resize);

    // background data streams
    const streams = Array.from({ length: 26 }, () => ({ x: Math.random(), y: Math.random(), v: 0.15 + Math.random() * 0.5, n: 4 + Math.floor(Math.random() * 10) }));
    const rays = Array.from({ length: 14 }, (_, i) => i / 14 * Math.PI * 2);

    let t0 = performance.now(), raf = 0, done = false, revealed = false;
    sfx.evolve();
    const finish = () => {
      if (done) return; done = true; cancelAnimationFrame(raf);
      window.removeEventListener('resize', resize);
      root.classList.add('out'); setTimeout(() => root.remove(), 260); resolve();
    };
    root.querySelector('.evo-skip').addEventListener('click', (e) => { e.stopPropagation(); sfx.tap(); finish(); });
    root.addEventListener('click', () => { if (revealed) finish(); });

    function frame(now) {
      const t = now - t0;
      x.setTransform(1, 0, 0, 1, 0, 0); x.imageSmoothingEnabled = false;
      // backdrop: deep gradient tinted by the element
      const bg = x.createRadialGradient(cx, cy, 0, cx, cy, Math.max(W, H) * 0.75);
      bg.addColorStop(0, mix(el, '#0a0f24', 0.72)); bg.addColorStop(1, '#03050d');
      x.fillStyle = bg; x.fillRect(0, 0, W, H);
      // scrolling pixel grid
      const gs = U * 8, off = (t * 0.05 * dpr) % gs;
      x.fillStyle = hexA(el, 0.08);
      for (let gx = (W / 2) % gs; gx < W; gx += gs) x.fillRect(Math.round(gx), 0, Math.max(1, U / 3), H);
      for (let gy = off; gy < H; gy += gs) x.fillRect(0, Math.round(gy), W, Math.max(1, U / 3));
      // falling data streams (speed up through the sequence)
      const boost = 1 + 3 * seg(t, T.charge, T.vortex) - 2.5 * seg(t, T.rebuild, T.end);
      for (const s of streams) {
        s.y = (s.y + s.v * 0.004 * boost) % 1.3;
        const sx = Math.round(s.x * W / U) * U;
        for (let k = 0; k < s.n; k++) { x.fillStyle = hexA(k === 0 ? '#ffffff' : el, (1 - k / s.n) * 0.55); x.fillRect(sx, Math.round(((s.y - k * 0.022) * H) / U) * U, U, U); }
      }

      const pA = A, pB = B;
      // 1) intro + charge: sprite glows and turns white, light rings rise
      if (t < T.shatter) {
        const glow = seg(t, T.intro, T.charge);
        drawGlow(cx, cy, spriteH * (0.5 + glow * 0.4), el, 0.25 + glow * 0.5);
        const bob = Math.round(Math.sin(t / 160) * U * 0.5);
        x.globalAlpha = seg(t, 0, 300);
        x.drawImage(pA.c, Math.round(pA.ox), Math.round(pA.oy + bob));
        x.globalAlpha = ease(glow) * (0.6 + 0.4 * Math.sin(t / 60) ** 2);
        x.drawImage(pA.wc, Math.round(pA.ox), Math.round(pA.oy + bob));
        x.globalAlpha = 1;
        rings(t, T.intro, T.shatter, pA);
      }
      // 2) shatter: pixels peel away and spiral upward
      if (t >= T.shatter - 120 && t < T.vortex + 400) {
        const k = seg(t, T.shatter - 120, T.vortex);
        for (const p of pA.parts) {
          const kk = ease(clamp01((k - p.d) / (1 - p.d)));
          const ang = p.a + kk * 6 * p.sp, rad = kk * spriteH * 0.55 * p.r;
          const px = p.hx + (cx - p.hx) * kk + Math.cos(ang) * rad;
          const py = p.hy - kk * spriteH * 0.6 * p.sp + Math.sin(ang) * rad * 0.35;
          x.fillStyle = kk > 0.3 ? (Math.random() < 0.5 ? '#ffffff' : el) : '#ffffff';
          x.globalAlpha = 1 - seg(k, 0.85, 1);
          x.fillRect(Math.round(px), Math.round(py), U, U);
        }
        x.globalAlpha = 1;
      }
      // 3) vortex column of light
      const vIn = seg(t, T.shatter, T.vortex), vOut = 1 - seg(t, T.rebuild, T.flash);
      const v = Math.min(vIn, vOut);
      if (v > 0) {
        const cw = spriteH * 0.32 * v;
        const g = x.createLinearGradient(cx - cw, 0, cx + cw, 0);
        g.addColorStop(0, hexA(el, 0)); g.addColorStop(0.5, `rgba(255,255,255,${0.85 * v})`); g.addColorStop(1, hexA(el, 0));
        x.fillStyle = g; x.fillRect(cx - cw, 0, cw * 2, H);
        for (let i = 0; i < 18; i++) {
          const ang = t / 90 + i * 0.7, yy = ((t * 0.4 + i * 97) % H);
          const rr = cw * (1.2 + 0.4 * Math.sin(i));
          x.fillStyle = i % 3 ? hexA(el, 0.9 * v) : `rgba(255,255,255,${v})`;
          x.fillRect(Math.round(cx + Math.cos(ang) * rr), Math.round(H - yy), U * 1.5, U * 1.5);
        }
      }
      // 4) rebuild: pixels converge into the new form's silhouette
      if (t >= T.vortex && t < T.flash + 200) {
        const k = seg(t, T.vortex, T.rebuild);
        for (const p of pB.parts) {
          const kk = ease(clamp01((k - p.d * 0.6) / (1 - p.d * 0.6)));
          const ang = p.a - (1 - kk) * 7 * p.sp, rad = (1 - kk) * spriteH * 0.7 * p.r;
          const px = cx + (p.hx - cx) * kk + Math.cos(ang) * rad;
          const py = p.hy + (1 - kk) * -spriteH * 0.7 + Math.sin(ang) * rad * 0.35;
          x.fillStyle = kk > 0.92 ? '#ffffff' : (Math.random() < 0.6 ? el : '#ffffff');
          x.fillRect(Math.round(px), Math.round(py), U, U);
        }
        if (k >= 1) x.drawImage(pB.wc, Math.round(pB.ox), Math.round(pB.oy));
      }
      // 5) flash and reveal
      if (t >= T.flash) {
        const r = seg(t, T.flash, T.flash + 900);
        // rotating light rays
        x.save(); x.translate(cx, cy); x.rotate(t / 2400);
        for (const a of rays) { x.fillStyle = hexA(el, 0.16 * r); x.beginPath(); x.moveTo(0, 0); x.arc(0, 0, Math.max(W, H), a, a + 0.12); x.fill(); }
        x.restore();
        drawGlow(cx, cy, spriteH * 0.8, el, 0.6 * r);
        const bob = Math.round(Math.sin(t / 220) * U * 0.6);
        x.drawImage(pB.c, Math.round(pB.ox), Math.round(pB.oy + bob));
        x.globalAlpha = 1 - ease(r); x.drawImage(pB.wc, Math.round(pB.ox), Math.round(pB.oy + bob)); x.globalAlpha = 1;
        // sparkles
        for (let i = 0; i < 10; i++) {
          const ph = (t / 900 + i / 10) % 1, ang = i * 2.4;
          x.fillStyle = `rgba(255,255,255,${(1 - ph) * r})`;
          const s = U * (1 + (i % 2));
          x.fillRect(Math.round(cx + Math.cos(ang) * spriteH * (0.35 + ph * 0.4)), Math.round(cy + Math.sin(ang) * spriteH * (0.3 + ph * 0.3) - ph * spriteH * 0.2), s, s);
        }
        const fl = 1 - seg(t, T.flash, T.flash + 380);
        if (fl > 0) { x.fillStyle = `rgba(255,255,255,${fl})`; x.fillRect(0, 0, W, H); }
        if (!revealed && t > T.flash + 250) { revealed = true; root.classList.add('reveal'); sfx.win?.(); playCry(to, { delay: 0.5 }); }
      }
      root.classList.toggle('titled', t > 150 && t < T.flash);
      if (t > T.end + 2500) return finish(); // auto-continue if not tapped
      raf = requestAnimationFrame(frame);
    }

    function rings(t, a, b, p) {
      const k = seg(t, a, b);
      for (let i = 0; i < 4; i++) {
        const ph = ((t / 700) + i / 4) % 1;
        const yy = p.oy + p.h + U - ph * (p.h + U * 4);
        const rw = (p.w * 0.55 + U * 3) * (1 - ph * 0.25), rh = rw * 0.22;
        x.strokeStyle = hexA(i % 2 ? el : '#ffffff', (1 - ph) * k);
        x.lineWidth = U;
        x.beginPath(); x.ellipse(cx, yy, rw, rh, 0, 0, Math.PI * 2); x.stroke();
      }
    }
    function drawGlow(gx, gy, r, col, a) {
      const g = x.createRadialGradient(gx, gy, 0, gx, gy, r);
      g.addColorStop(0, hexA('#ffffff', a)); g.addColorStop(0.35, hexA(col, a * 0.7)); g.addColorStop(1, hexA(col, 0));
      x.fillStyle = g; x.fillRect(gx - r, gy - r, r * 2, r * 2);
    }
    raf = requestAnimationFrame(frame);
  });
}

function hexA(hex, a) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${Math.max(0, Math.min(1, a))})`;
}
function mix(a, b, k) {
  const p = parseInt(a.slice(1), 16), q = parseInt(b.slice(1), 16);
  const ch = (s) => Math.round(((p >> s) & 255) * (1 - k) + ((q >> s) & 255) * k);
  return `rgb(${ch(16)},${ch(8)},${ch(0)})`;
}
