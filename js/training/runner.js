// Training minigame engine. Each game is a module with:
//   { id, title, duration, controls: [{id,label,hold?}], hint,
//     setup(api) -> state, update(st, dt, api), draw(st, g, api),
//     press?(st, id, api), release?(st, id, api), pointer?(st, type, x, y, api),
//     result(st, api) -> { score, perf (0..1), lines: [[label, value]] } }
// The engine owns the full-screen display (it covers any device frame), countdown,
// HUD, pause/exit, keyboard + touch input, sprite drawing and particles.
import { frameAt, spriteHeight, portrait } from '../sprites/provider.js';
import { homeForm } from '../systems/care.js';
import { sfx } from '../core/audio.js';

export const W = 180, H = 240;
const KEYS = { ' ': 'a', Enter: 'a', ArrowUp: 'a', w: 'a', ArrowLeft: 'left', a: 'left', ArrowRight: 'right', d: 'right' };

// vs: train together with a friend — shows their live score next to mine (see ui/friends.js)
export function runTraining(game, mod, diff = 0, vs = null) {
  return new Promise((resolve) => {
    const s = game.s, formId = homeForm(s);
    const root = document.createElement('div');
    root.className = 'tg';
    root.innerHTML = `
      <div class="tg-top"><button class="tg-pause" aria-label="Pause">II</button><b class="tg-title"></b>
        <span class="tg-stat"><small>TIME</small><em data-time>0</em></span><span class="tg-stat"><small>SCORE</small><em data-score>0</em></span><span class="tg-stat tg-combo"><small>COMBO</small><em data-combo>x1</em></span></div>
      ${vs ? `<div class="tg-vs"><span class="me"></span><b class="ms">0</b><div class="vbar"><i></i></div><b class="ts">0</b><span class="them"></span><div class="vst"></div></div>` : ''}
      <div class="tg-stage"><canvas></canvas><div class="tg-msg"></div></div>
      <div class="tg-hint"></div>
      <div class="tg-ctrl"></div>
      <div class="tg-paused"><div><h2>Paused</h2><button class="cta" data-p="resume">Resume</button><button class="cta ghost" data-p="exit">Exit training</button><p>Exiting gives no rewards and costs no energy.${vs ? ' Your friend wins this round.' : ''}</p></div></div>`;
    document.body.appendChild(root);
    root.querySelector('.tg-title').textContent = mod.title;
    root.querySelector('.tg-hint').textContent = mod.hint;
    const ctrl = root.querySelector('.tg-ctrl');
    ctrl.innerHTML = mod.controls.map((c) => `<button class="tg-btn${c.wide ? ' wide' : ''}" data-c="${c.id}">${c.label}</button>`).join('');
    const cv = root.querySelector('canvas'), g = cv.getContext('2d');
    const msg = root.querySelector('.tg-msg');
    const $t = root.querySelector('[data-time]'), $s = root.querySelector('[data-score]'), $c = root.querySelector('[data-combo]');
    const V = vs && { me: root.querySelector('.tg-vs .ms'), them: root.querySelector('.tg-vs .ts'), bar: root.querySelector('.tg-vs .vbar i'), st: root.querySelector('.tg-vs .vst') };
    if (vs) {
      root.querySelector('.tg-vs .me').replaceWith(portrait(formId, 30));
      root.querySelector('.tg-vs .them').replaceWith(portrait(vs.formId, 30));
    }

    let K = 3;
    const fit = () => {
      const box = root.querySelector('.tg-stage'); // client size ignores the intro scale animation
      const sc = Math.min(box.clientWidth / W, box.clientHeight / H);
      cv.style.width = W * sc + 'px'; cv.style.height = H * sc + 'px';
      K = Math.max(2, Math.ceil(sc * Math.min(3, devicePixelRatio || 1)));
      cv.width = W * K; cv.height = H * K;
    };
    fit(); addEventListener('resize', fit);

    // ---- api given to games -------------------------------------------
    const parts = [], floats = [];
    const api = {
      W, H, diff, s, formId, t: 0, time: 0, score: 0, combo: 0, playing: false,
      sfx, rnd: (a, b) => a + Math.random() * (b - a),
      vibrate(ms) { if (s.settings.vibrate !== false) try { navigator.vibrate?.(ms); } catch {} },
      add(n) { api.score += Math.round(n); },
      burst(x, y, n, col, speed = 50, life = 0.5, size = 2) { for (let i = 0; i < n; i++) { const a = Math.random() * 6.28, v = speed * (0.3 + Math.random() * 0.7); parts.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, life, max: life, col, size }); } },
      float(text, x, y, col = '#fff', size = 9) { floats.push({ text, x, y, col, size, life: 0.9 }); },
      shake: 0,
      // Draw the player's Bitlink. h = height in world pixels the sprite should have.
      pet(anim, x, y, o = {}) {
        const { frame, flip, res } = frameAt(formId, anim, o.t ?? api.t * 1000);
        const sh = spriteHeight(formId) || frame.height / (res || 1);
        const sc = (o.h || 34) / sh / (res || 1);
        const w = frame.width * sc, h = frame.height * sc;
        g.save(); g.translate(Math.round(x * K) / K, Math.round(y * K) / K);
        const face = (o.dir || 1) * (flip ? -1 : 1); if (face < 0) g.scale(-1, 1);
        if (o.rot) g.rotate(o.rot);
        g.globalAlpha = o.alpha ?? 1;
        if (o.shadow !== false) { g.fillStyle = 'rgba(0,0,0,.25)'; g.beginPath(); g.ellipse(0, (o.shadowY ?? 0), w * 0.3, 2.5, 0, 0, 6.28); g.fill(); }
        g.imageSmoothingEnabled = false;
        g.drawImage(frame, -w / 2, -h, w, h);
        if (o.tint) { g.globalCompositeOperation = 'source-atop'; }
        g.restore();
        return { w, h };
      },
      text(t, x, y, col = '#fff', size = 8, align = 'center') { g.font = `700 ${size}px "Pixelify Sans", monospace`; g.textAlign = align; g.textBaseline = 'middle'; g.fillStyle = '#000'; g.fillText(t, x + 0.6, y + 0.8); g.fillStyle = col; g.fillText(t, x, y); },
      rect(x, y, w, h, col) { g.fillStyle = col; g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); },
      setMsg(t) { msg.textContent = t || ''; msg.classList.toggle('on', !!t); },
    };

    const st = mod.setup(api);
    root._tg = { st, api, mod }; // used by automated tests
    let last = performance.now(), raf = 0, phase = 'count', countT = 3.6, paused = false, done = false;

    function finish(result) {
      if (done) return; done = true;
      cancelAnimationFrame(raf); removeEventListener('resize', fit); removeEventListener('keydown', kd); removeEventListener('keyup', ku);
      root.classList.add('out'); setTimeout(() => root.remove(), 250);
      resolve(result);
    }
    function loop(now) {
      const dt = Math.min(0.05, (now - last) / 1000); last = now;
      if (!paused) step(dt);
      render();
      if (!done) raf = requestAnimationFrame(loop);
    }
    function step(dt) {
      api.t += dt;
      if (phase === 'count') {
        const before = Math.ceil(countT - 0.6); countT -= dt; const after = Math.ceil(countT - 0.6);
        if (after !== before && after >= 0) after > 0 ? sfx.tap() : sfx.ok();
        if (countT <= 0) { phase = 'play'; api.playing = true; }
        mod.update(st, 0, api);
      } else if (phase === 'play') {
        api.time += dt;
        mod.update(st, dt, api);
        if (api.time >= mod.duration || st.over) { phase = 'end'; api.playing = false; endT = 1.3; mod.end?.(st, api); sfx.win(); api.vibrate(60); }
      } else if (phase === 'end') {
        mod.update(st, dt, api); endT -= dt;
        if (endT <= 0) finish({ ...mod.result(st, api), score: api.score });
      }
      for (const p of parts) { p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 60 * dt; p.life -= dt; }
      for (let i = parts.length - 1; i >= 0; i--) if (parts[i].life <= 0) parts.splice(i, 1);
      for (const f of floats) { f.y -= 18 * dt; f.life -= dt; }
      for (let i = floats.length - 1; i >= 0; i--) if (floats[i].life <= 0) floats.splice(i, 1);
      api.shake = Math.max(0, api.shake - dt * 20);
    }
    let endT = 0;
    function render() {
      g.setTransform(K, 0, 0, K, 0, 0); g.imageSmoothingEnabled = false;
      g.save();
      if (api.shake) g.translate((Math.random() - 0.5) * api.shake, (Math.random() - 0.5) * api.shake);
      mod.draw(st, g, api);
      for (const p of parts) { g.globalAlpha = Math.max(0, p.life / p.max); g.fillStyle = p.col; g.fillRect(p.x - p.size / 2, p.y - p.size / 2, p.size, p.size); }
      g.globalAlpha = 1;
      for (const f of floats) { g.globalAlpha = Math.min(1, f.life * 2); api.text(f.text, f.x, f.y, f.col, f.size); }
      g.globalAlpha = 1;
      g.restore();
      if (phase === 'count') {
        const n = Math.ceil(countT - 0.6);
        g.fillStyle = 'rgba(3,5,13,.45)'; g.fillRect(0, 0, W, H);
        api.text(n > 0 ? String(n) : 'GO!', W / 2, H / 2 - 6, n > 0 ? '#fff' : '#ffd23f', n > 0 ? 34 : 30);
        api.text(mod.hint, W / 2, H / 2 + 24, '#cfd8ea', 7);
      }
      if (phase === 'end') { g.fillStyle = 'rgba(3,5,13,.35)'; g.fillRect(0, 0, W, H); api.text(st.over && api.time < mod.duration ? 'FINISHED' : "TIME'S UP!", W / 2, H / 2, '#ffd23f', 20); }
      if (V) {
        vs.tick?.(api.score);
        const a = Math.max(0, api.score), b = Math.max(0, vs.them || 0), share = a + b > 0 ? a / (a + b) : 0.5;
        V.me.textContent = a; V.them.textContent = b; V.bar.style.width = share * 100 + '%';
        V.st.textContent = vs.state === 'left' ? `${vs.name} left — you win this round` : vs.state === 'done' ? `${vs.name} finished` : a > b ? 'You lead!' : b > a ? `${vs.name} leads` : 'Neck and neck';
      }
      $t.textContent = Math.max(0, Math.ceil(mod.duration - api.time));
      $s.textContent = api.score;
      $c.textContent = 'x' + (st.mult ? st.mult.toFixed(st.mult % 1 ? 2 : 0) : 1);
      root.querySelector('.tg-combo').classList.toggle('hot', (st.mult || 1) > 1);
    }

    // ---- input --------------------------------------------------------------
    const press = (id) => { if (phase !== 'play' || paused) return; mod.press?.(st, id, api); };
    const release = (id) => { if (phase !== 'play' || paused) return; mod.release?.(st, id, api); };
    ctrl.addEventListener('pointerdown', (e) => { const b = e.target.closest('[data-c]'); if (!b) return; e.preventDefault(); b.classList.add('down'); press(b.dataset.c); });
    const up = (e) => { const b = e.target.closest?.('[data-c]'); ctrl.querySelectorAll('.down').forEach((n) => { n.classList.remove('down'); release(n.dataset.c); }); };
    ctrl.addEventListener('pointerup', up); ctrl.addEventListener('pointercancel', up); ctrl.addEventListener('pointerleave', up);
    const toWorld = (e) => { const r = cv.getBoundingClientRect(); return [((e.clientX - r.left) / r.width) * W, ((e.clientY - r.top) / r.height) * H]; };
    let sx = null, sy = null;
    cv.addEventListener('pointerdown', (e) => { e.preventDefault(); cv.setPointerCapture?.(e.pointerId); const [x, y] = toWorld(e); sx = x; sy = y; if (phase === 'play' && !paused) { mod.pointer ? mod.pointer(st, 'down', x, y, api) : press(mod.tapAction || 'a'); } });
    cv.addEventListener('pointermove', (e) => { if (sx === null) return; const [x, y] = toWorld(e); if (phase === 'play' && !paused) mod.pointer?.(st, 'move', x, y, api); });
    cv.addEventListener('pointerup', (e) => {
      if (sx === null) return; const [x, y] = toWorld(e);
      if (phase === 'play' && !paused) {
        if (mod.pointer) mod.pointer(st, 'up', x, y, api);
        else { release(mod.tapAction || 'a'); if (mod.swipe && Math.abs(x - sx) > 14 && Math.abs(x - sx) > Math.abs(y - sy)) press(x < sx ? 'left' : 'right'); }
      }
      sx = sy = null;
    });
    const held = new Set();
    const kd = (e) => { const id = KEYS[e.key]; if (e.key === 'Escape' || e.key === 'p') { togglePause(); return; } if (!id || held.has(e.key)) return; held.add(e.key); e.preventDefault(); press(id); };
    const ku = (e) => { const id = KEYS[e.key]; held.delete(e.key); if (id) release(id); };
    addEventListener('keydown', kd); addEventListener('keyup', ku);
    const togglePause = () => { if (phase === 'end' || done) return; paused = !paused; root.classList.toggle('paused', paused); sfx.tap(); if (!paused) last = performance.now(); };
    root.querySelector('.tg-pause').onclick = togglePause;
    root.querySelector('.tg-paused').addEventListener('click', (e) => {
      const p = e.target.closest('[data-p]')?.dataset.p;
      if (p === 'resume') togglePause();
      if (p === 'exit') { sfx.close?.(); finish(null); }
    });
    document.addEventListener('visibilitychange', function vis() { if (done) return document.removeEventListener('visibilitychange', vis); if (document.hidden && !paused && phase !== 'end') togglePause(); });
    raf = requestAnimationFrame(loop);
  });
}

// Shared pixel-art helpers for training environments
export function sky(g, top, bottom) { const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, top); gr.addColorStop(1, bottom); g.fillStyle = gr; g.fillRect(0, 0, W, H); }
export function grid(g, col, off = 0, size = 12) { g.fillStyle = col; for (let x = 0; x < W; x += size) g.fillRect(x, 0, 1, H); for (let y = off % size; y < H; y += size) g.fillRect(0, y, W, 1); }
export const ELEMENT_COLS = { fire: '#ff6a2b', water: '#3a8dff', light: '#ffe46b', dark: '#a66bff', wind: '#7cf0c0', nature: '#79d64a', earth: '#b07a45', electric: '#ffd12a' };
