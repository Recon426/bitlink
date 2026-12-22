// Endurance — Stamina Run: side-scrolling run, tap to jump obstacles and gaps, grab energy orbs.
import { sky, W, H } from './runner.js';

const GY = 176, PX = 42;

export default {
  id: 'endurance', title: 'Stamina Run', duration: 30,
  hint: 'Tap to jump · avoid rocks, logs, gaps and glitches',
  controls: [{ id: 'a', label: 'JUMP', wide: true }],
  tapAction: 'a',
  setup(api) {
    const d = api.diff;
    return { y: 0, vy: 0, air: false, hearts: 3, inv: 0, dist: 0, speed: [68, 82, 96][d], accel: [1.4, 1.8, 2.3][d],
      gap: [1.5, 1.25, 1.05][d], next: 1.2, obs: [], orbs: [], orbsGot: 0, orbsAll: 0, scroll: 0, land: 0, mult: 1, cleared: 0, over: false };
  },
  update(st, dt, api) {
    if (api.playing) {
      const spd = st.speed + st.accel * api.time;
      st.dist += spd * dt; st.scroll += spd * dt;
      st.next -= dt;
      if (st.next <= 0) {
        const r = Math.random(), x = W + 10;
        const kind = r < 0.34 ? 'rock' : r < 0.58 ? 'log' : r < 0.78 ? 'gap' : 'glitch';
        const sz = { rock: [12, 10], log: [24, 8], gap: [22, 0], glitch: [8, 18] }[kind];
        st.obs.push({ kind, x, w: sz[0], h: sz[1], hit: false, passed: false });
        if (Math.random() < 0.6) { st.orbs.push({ x: x + api.rnd(30, 60), y: GY - api.rnd(26, 48), got: false }); st.orbsAll++; }
        st.next = Math.max(0.55, st.gap * (1 - api.time * 0.012)) * api.rnd(0.8, 1.35);
      }
      for (const o of st.obs) o.x -= spd * dt;
      for (const o of st.orbs) o.x -= spd * dt;
    }
    // physics
    if (st.air) { st.vy += 560 * dt; st.y += st.vy * dt; if (st.y >= 0) { st.y = 0; st.air = false; st.land = 0.15; st.vy = 0; } }
    st.inv = Math.max(0, st.inv - dt); st.land = Math.max(0, st.land - dt);
    // collisions
    const feetX = PX, top = GY + st.y;
    for (const o of st.obs) {
      if (o.hit || o.passed) continue;
      const overlap = feetX + 8 > o.x && feetX - 8 < o.x + o.w;
      const hit = o.kind === 'gap' ? overlap && !st.air && feetX - 4 > o.x && feetX + 4 < o.x + o.w : overlap && top > GY - o.h;
      if (hit && st.inv <= 0) {
        o.hit = true; st.hearts--; st.inv = 1.2; st.mult = 1; api.shake = 4; api.vibrate(70); api.sfx.miss();
        api.float(o.kind === 'gap' ? 'Stumbled!' : 'Ouch!', PX, GY - 50, '#ff8a8a', 9); api.burst(PX, GY - 10, 10, '#ff8a8a', 50);
        if (o.kind === 'gap') { st.y = 0; }
        if (st.hearts <= 0) st.over = true;
      } else if (o.x + o.w < feetX - 8) { o.passed = true; if (!o.hit) { st.cleared++; st.mult = 1 + Math.min(8, Math.floor(st.cleared / 4)) * 0.25; api.add(30 * st.mult); } }
    }
    for (const b of st.orbs) if (!b.got && Math.abs(b.x - PX) < 10 && Math.abs(b.y - (GY + st.y - 16)) < 16) {
      b.got = true; st.orbsGot++; api.add(50 * st.mult); api.sfx.tap(); api.burst(b.x, b.y, 8, '#7cf0ff', 40); api.float('+' + Math.round(50 * st.mult), b.x, b.y - 8, '#7cf0ff', 7);
    }
    st.obs = st.obs.filter((o) => o.x > -40); st.orbs = st.orbs.filter((o) => o.x > -10 && !o.got);
  },
  press(st, id, api) { if (!st.air) { st.air = true; st.vy = -205; api.sfx.tap(); } },
  draw(st, g, api) {
    sky(g, '#4aa8e8', '#c8ecff');
    // parallax hills + digital trees
    const s1 = st.scroll * 0.2, s2 = st.scroll * 0.5;
    g.fillStyle = '#8fd0a0'; for (let i = -1; i < 5; i++) { const x = i * 60 - (s1 % 60); g.beginPath(); g.ellipse(x + 30, 150, 40, 30, 0, Math.PI, 0); g.fill(); }
    for (let i = -1; i < 8; i++) { const x = i * 34 - (s2 % 34); api.rect(x + 14, 126, 4, 26, '#6a4a2a'); api.rect(x + 6, 112, 20, 16, '#3fa85a'); api.rect(x + 9, 109, 14, 4, '#4fc06a'); }
    // ground with gaps
    api.rect(0, GY, W, H - GY, '#5fb04a'); api.rect(0, GY + 4, W, H - GY, '#8a5a32');
    for (let x = -(st.scroll % 10); x < W; x += 10) api.rect(x, GY + 10, 4, 3, '#6a4426');
    for (const o of st.obs) {
      if (o.kind === 'gap') { api.rect(o.x, GY, o.w, H - GY, '#1a2a4a'); api.rect(o.x, GY, o.w, 2, '#0b0f1c'); }
      if (o.kind === 'rock') { api.rect(o.x, GY - o.h, o.w, o.h, '#7d858f'); api.rect(o.x + 2, GY - o.h + 1, 4, 3, '#b0b8c2'); }
      if (o.kind === 'log') { api.rect(o.x, GY - o.h, o.w, o.h, '#7a4a22'); api.rect(o.x + o.w - 4, GY - o.h, 4, o.h, '#c8935a'); }
      if (o.kind === 'glitch') { for (let i = 0; i < 6; i++) api.rect(o.x + ((i * 3 + Math.floor(api.t * 20)) % 5) - 1, GY - o.h + i * 3, o.w - 2, 3, i % 2 ? '#ff4f8b' : '#4fd6ff'); }
    }
    for (const b of st.orbs) { const bob = Math.sin(api.t * 6 + b.x) * 2; api.rect(b.x - 3, b.y - 3 + bob, 6, 6, '#4fd6ff'); api.rect(b.x - 1, b.y - 1 + bob, 2, 2, '#fff'); }
    // partner
    const blink = st.inv > 0 && Math.floor(api.t * 12) % 2;
    const anim = !api.playing && api.time > 0 ? (st.hearts > 0 ? 'happy' : 'tired') : st.inv > 0.9 ? 'hurt' : 'run';
    api.pet(anim, PX, GY + st.y + (st.land ? 1 : 0), { h: 34, alpha: blink ? 0.35 : 1, t: api.t * 1000 * 1.6, shadowY: -st.y });
    // hud
    for (let i = 0; i < 3; i++) { const c = i < st.hearts ? '#ff4f6a' : '#3a3f4a'; api.rect(8 + i * 12, 10, 8, 6, c); api.rect(9 + i * 12, 16, 6, 2, c); api.rect(10 + i * 12, 18, 4, 1, c); }
    api.text(`${Math.floor(st.dist / 10)} m`, W - 8, 13, '#ffffff', 8, 'right');
    api.text(`Orbs ${st.orbsGot}`, W - 8, 25, '#7cf0ff', 7, 'right');
  },
  end(st) { st.obs = []; st.orbs = []; },
  result(st, api) {
    const expect = (st.speed + st.accel * 15) * 30; // full-run distance
    const d = Math.min(1, st.dist / expect);
    const perf = 0.45 * d + 0.3 * (st.orbsAll ? st.orbsGot / st.orbsAll : 0) + 0.25 * (st.hearts / 3);
    api.add(Math.floor(st.dist / 10) + st.hearts * 200);
    return { perf, lines: [['Distance', Math.floor(st.dist / 10) + ' m'], ['Energy orbs', `${st.orbsGot} / ${st.orbsAll}`], ['Hearts left', `${st.hearts} / 3`], ['Obstacles cleared', st.cleared]] };
  },
};
