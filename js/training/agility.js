// Agility — Dash Circuit: three-lane digital track, swipe or tap arrows to change lanes.
import { W, H } from './runner.js';

const LANES = [54, 90, 126], PY = 196;

export default {
  id: 'agility', title: 'Dash Circuit', duration: 25,
  hint: 'Swipe or use ◀ ▶ to switch lanes · hit glowing pads',
  controls: [{ id: 'left', label: '◀' }, { id: 'right', label: '▶' }],
  swipe: true,
  setup(api) {
    const d = api.diff;
    return { lane: 1, x: LANES[1], speed: [92, 112, 132][d], boost: 0, next: 0.9, gap: [1.0, 0.82, 0.66][d], dbl: [0.15, 0.3, 0.45][d],
      items: [], scroll: 0, dodges: 0, hitsN: 0, pads: 0, padsAll: 0, obsAll: 0, combo: 0, mult: 1, stun: 0, trail: [] };
  },
  update(st, dt, api) {
    const spd = (st.speed + api.time * 2.2) * (st.boost > 0 ? 1.45 : 1) * (st.stun > 0 ? 0.6 : 1);
    if (api.playing) {
      st.scroll += spd * dt; st.next -= dt;
      if (st.next <= 0) {
        const free = [0, 1, 2].sort(() => Math.random() - 0.5);
        const nObs = Math.random() < st.dbl + api.time * 0.012 ? 2 : 1;
        for (let i = 0; i < nObs; i++) { st.items.push({ kind: Math.random() < 0.5 ? 'wall' : 'spike', lane: free[i], y: -12 }); st.obsAll++; }
        if (Math.random() < 0.45) { st.items.push({ kind: 'pad', lane: free[2], y: -30 }); st.padsAll++; }
        st.next = Math.max(0.42, st.gap * (1 - api.time * 0.015)) * api.rnd(0.85, 1.2);
      }
      for (const it of st.items) it.y += spd * dt;
    }
    st.x += (LANES[st.lane] - st.x) * Math.min(1, dt * 18);
    st.boost = Math.max(0, st.boost - dt); st.stun = Math.max(0, st.stun - dt);
    st.trail.push({ x: st.x, y: PY - 14, life: 0.25 }); for (const t of st.trail) t.life -= dt; st.trail = st.trail.filter((t) => t.life > 0);
    for (const it of st.items) {
      if (it.done) continue;
      const near = Math.abs(it.y - (PY - 10)) < 10;
      if (near && it.lane === st.lane) {
        it.done = true;
        if (it.kind === 'pad') { st.pads++; st.boost = 1.2; api.add(80 * st.mult); api.sfx.ok(); api.float('BOOST!', st.x, PY - 50, '#7cf0ff', 9); api.burst(st.x, PY - 10, 12, '#7cf0ff', 60); }
        else { st.hitsN++; st.combo = 0; st.mult = 1; st.stun = 0.6; api.shake = 4; api.vibrate(60); api.sfx.miss(); api.float('Crash!', st.x, PY - 50, '#ff8a8a', 9); api.burst(st.x, PY - 14, 10, '#ff8a8a', 50); }
      } else if (it.y > PY + 6 && it.kind !== 'pad') {
        it.done = true; st.dodges++; st.combo++; st.mult = 1 + Math.min(8, Math.floor(st.combo / 3)) * 0.25; api.add(40 * st.mult);
      } else if (it.y > PY + 6) it.done = true;
    }
    st.items = st.items.filter((i) => i.y < H + 20 && !(i.done && i.kind === 'pad'));
  },
  press(st, id, api) {
    if (id === 'left' && st.lane > 0) { st.lane--; api.sfx.tap(); }
    if (id === 'right' && st.lane < 2) { st.lane++; api.sfx.tap(); }
  },
  draw(st, g, api) {
    api.rect(0, 0, W, H, '#070b1c');
    // perspective-free neon track
    api.rect(34, 0, 112, H, '#0f1733');
    for (let y = -(24 - (st.scroll % 24)); y < H; y += 24) { api.rect(34, y, 112, 1, '#1f2c5a'); }
    for (const x of [34, 72, 108, 145]) api.rect(x, 0, 1, H, x === 34 || x === 145 ? '#4fd6ff' : '#2a3a7a');
    for (let y = -(40 - (st.scroll * 1.5 % 40)); y < H; y += 40) { api.rect(8, y, 2, 14, '#1f6aa0'); api.rect(170, y, 2, 14, '#1f6aa0'); }
    for (const it of st.items) {
      const x = LANES[it.lane];
      if (it.kind === 'wall') { api.rect(x - 15, it.y - 6, 30, 10, '#ff4f8b'); api.rect(x - 15, it.y - 6, 30, 2, '#ffb0cc'); }
      else if (it.kind === 'spike') { g.fillStyle = '#ffd23f'; for (let i = 0; i < 3; i++) { g.beginPath(); g.moveTo(x - 13 + i * 9, it.y + 4); g.lineTo(x - 9 + i * 9, it.y - 8); g.lineTo(x - 5 + i * 9, it.y + 4); g.fill(); } }
      else { const a = 0.5 + 0.4 * Math.sin(api.t * 12); api.rect(x - 14, it.y - 7, 28, 14, `rgba(79,214,255,${a})`); api.text('»', x, it.y, '#ffffff', 9); }
    }
    for (const t of st.trail) { g.globalAlpha = t.life * (st.boost > 0 ? 2.4 : 1); api.rect(t.x - 6, t.y + (0.25 - t.life) * 60, 12, 3, st.boost > 0 ? '#7cf0ff' : '#4f6aa0'); }
    g.globalAlpha = 1;
    const anim = !api.playing && api.time > 0 ? 'happy' : st.stun > 0 ? 'hurt' : 'run';
    api.pet(anim, st.x, PY, { h: 32, dir: 1, t: api.t * 1000 * 2 });
    // progress bar
    const p = Math.min(1, api.time / 25);
    api.rect(176, 20, 3, 200, '#1f2c5a'); api.rect(176, 220 - 200 * p, 3, 200 * p, '#7cf0ff');
    api.text(`Dodges ${st.dodges}`, 6, 12, '#cfd8ea', 7, 'left');
    if (st.boost > 0) api.text('BOOST', W / 2, 30, '#7cf0ff', 9);
  },
  end(st) { st.items = []; },
  result(st, api) {
    const n = Math.max(1, st.dodges + st.hitsN);
    const perf = 0.5 * (st.dodges / n) + 0.25 * (st.padsAll ? st.pads / st.padsAll : 0) + 0.25 * Math.max(0, 1 - st.hitsN / 6);
    return { perf, lines: [['Successful dodges', st.dodges], ['Boost pads', `${st.pads} / ${st.padsAll}`], ['Collisions', st.hitsN]] };
  },
};
