// Defense — Guard Drill: hold GUARD to raise a barrier against incoming rocks and energy shots.
import { sky, W, H } from './runner.js';

const PX = 46, PY = 170, HIT_X = PX + 24;

export default {
  id: 'defense', title: 'Guard Drill', duration: 25,
  hint: 'HOLD guard just before each hit lands',
  controls: [{ id: 'a', label: 'HOLD TO GUARD', wide: true }],
  setup(api) {
    const d = api.diff;
    return { guard: false, guardAt: -9, gauge: 100, drain: [26, 32, 38][d], regen: [30, 26, 22][d], perfectWin: [0.3, 0.22, 0.16][d],
      spd0: [62, 78, 96][d], gap0: [1.5, 1.2, 1.0][d], next: 0.8, shots: [], blocked: 0, perfect: 0, missed: 0, total: 0,
      anim: 'idle', animT: 0, flash: 0, broke: 0, combo: 0, mult: 1 };
  },
  update(st, dt, api) {
    const t = api.time;
    if (api.playing) {
      if (st.guard && st.gauge > 0) { st.gauge = Math.max(0, st.gauge - st.drain * dt); if (st.gauge <= 0) { st.guard = false; st.broke = 0.6; api.sfx.no(); api.float('Barrier down!', PX, PY - 60, '#ff8a8a', 8); } }
      else st.gauge = Math.min(100, st.gauge + st.regen * dt);
      st.next -= dt;
      if (st.next <= 0) {
        const spd = st.spd0 * (1 + t * 0.035), kind = Math.random() < 0.45 ? 'rock' : 'orb';
        st.shots.push({ x: W + 8, y: PY - (kind === 'rock' ? 12 : api.rnd(16, 32)), v: spd * api.rnd(0.9, 1.15), kind, spin: 0 });
        st.total++;
        st.next = Math.max(0.42, st.gap0 * (1 - t * 0.022)) * api.rnd(0.75, 1.25);
      }
    }
    for (const s of st.shots) { s.x -= s.v * dt; s.spin += dt * 8; }
    for (const s of st.shots) if (!s.done && s.x <= HIT_X) {
      s.done = true;
      if (st.guard && st.gauge > 0) {
        const early = api.t - st.guardAt;
        if (early <= st.perfectWin) { st.perfect++; st.gauge = Math.min(100, st.gauge + 6); api.add(120 * st.mult); api.float('PERFECT GUARD', PX + 10, PY - 58, '#7cf0ff', 9); st.flash = 1; api.sfx.crit(); api.vibrate(20); }
        else { st.gauge = Math.max(0, st.gauge - 10); api.add(50 * st.mult); api.float('Blocked', PX + 10, PY - 54, '#cfd8ea', 8); api.sfx.hit(); }
        st.blocked++; st.combo++; st.mult = 1 + Math.min(8, Math.floor(st.combo / 3)) * 0.25;
        api.burst(HIT_X, s.y, 10, s.kind === 'rock' ? '#9aa3ad' : '#c99bff', 60);
      } else {
        st.missed++; st.combo = 0; st.mult = 1; st.anim = 'hurt'; st.animT = 0.45; api.shake = 4; api.sfx.miss(); api.vibrate(60);
        api.float('Ouch!', PX, PY - 50, '#ff8a8a', 9); api.burst(PX, s.y, 8, '#ff8a8a', 40);
      }
    }
    st.shots = st.shots.filter((s) => !s.done && s.x > -20);
    st.animT -= dt; st.flash = Math.max(0, st.flash - dt * 4); st.broke = Math.max(0, st.broke - dt);
    if (st.animT <= 0) st.anim = !api.playing && api.time > 0 ? 'happy' : st.guard ? 'guard' : 'idle';
  },
  press(st, id, api) { if (st.gauge > 5) { st.guard = true; st.guardAt = api.t; api.sfx.tap(); } },
  release(st) { st.guard = false; },
  draw(st, g, api) {
    sky(g, '#0d1a33', '#1d2f4f');
    // arena
    api.rect(0, PY, W, H - PY, '#2c3a55'); for (let x = 0; x < W; x += 12) api.rect(x, PY, 1, H - PY, '#24304a');
    api.rect(0, PY - 1, W, 2, '#4f6a9a');
    for (let i = 0; i < 3; i++) api.rect(W - 18, PY - 60 + i * 18, 14, 12, '#3a4a6a'); // launcher
    // incoming
    for (const s of st.shots) {
      if (s.kind === 'rock') { g.save(); g.translate(s.x, s.y); g.rotate(s.spin); api.rect(-5, -5, 10, 10, '#8a7a66'); api.rect(-3, -4, 4, 3, '#b8a68e'); g.restore(); }
      else { api.rect(s.x - 4, s.y - 4, 8, 8, '#a66bff'); api.rect(s.x - 2, s.y - 2, 4, 4, '#fff'); api.rect(s.x + 4, s.y - 1, 8, 2, 'rgba(166,107,255,.5)'); }
    }
    // partner + barrier
    api.pet(st.anim, PX, PY, { h: 40 });
    if (st.guard && st.gauge > 0) {
      const a = 0.35 + 0.15 * Math.sin(api.t * 20) + st.flash * 0.4;
      g.strokeStyle = `rgba(120,210,255,${Math.min(1, a + 0.3)})`; g.lineWidth = 2;
      g.beginPath(); g.arc(PX + 4, PY - 20, 26, -1.2, 1.2); g.stroke();
      g.fillStyle = `rgba(80,180,255,${a * 0.35})`; g.beginPath(); g.arc(PX + 4, PY - 20, 26, -1.2, 1.2); g.lineTo(PX + 4, PY - 20); g.fill();
    }
    if (st.broke > 0) api.burst(PX + 20, PY - 20, 1, '#7fd8ff', 30, 0.3, 1);
    // gauge
    api.text('BARRIER', 10, 196, '#cfd8ea', 7, 'left');
    api.rect(10, 202, W - 20, 8, '#0b0f1c'); api.rect(11, 203, (W - 22) * st.gauge / 100, 6, st.gauge > 30 ? '#4fd6ff' : '#ff6a6a');
    api.text(`Blocked ${st.blocked}  ·  Perfect ${st.perfect}  ·  Hits taken ${st.missed}`, W / 2, 222, '#9aa6bd', 6);
  },
  end(st) { st.guard = false; st.anim = 'happy'; st.animT = 9; st.shots = []; },
  result(st, api) {
    const n = Math.max(1, st.blocked + st.missed);
    const perf = 0.55 * (st.blocked / n) + 0.3 * (st.blocked ? st.perfect / st.blocked : 0) + 0.15 * (st.gauge / 100);
    return { perf: st.blocked + st.missed < 3 ? perf * 0.5 : perf, lines: [['Attacks blocked', `${st.blocked} / ${st.blocked + st.missed}`], ['Perfect guards', st.perfect], ['Hits taken', st.missed], ['Barrier left', Math.round(st.gauge) + '%']] };
  },
};
