// Strength — Power Strike: stop the power meter in the green zone to smash training targets.
import { sky, W, H } from './runner.js';

const TARGETS = [
  { n: 'Dummy', hp: 6, col: '#c8a066', dark: '#8a6a3a' },
  { n: 'Rock', hp: 9, col: '#9aa3ad', dark: '#5f6670' },
  { n: 'Boulder', hp: 13, col: '#7d858f', dark: '#454b54' },
  { n: 'Iron block', hp: 18, col: '#8fb4c8', dark: '#4a6474' },
  { n: 'Data crystal', hp: 24, col: '#7cf0ff', dark: '#2a8aa0' },
];

export default {
  id: 'strength', title: 'Power Strike', duration: 20,
  hint: 'Tap STRIKE when the marker is in the green',
  controls: [{ id: 'a', label: 'STRIKE', wide: true }],
  setup(api) {
    const d = api.diff;
    return { pos: 0, dir: 1, speed: [0.9, 1.25, 1.6][d], green: [0.16, 0.11, 0.075][d], yellow: [0.4, 0.32, 0.26][d],
      cool: 0, anim: 'idle', animT: 0, lunge: 0, ti: 0, hp: TARGETS[0].hp, wob: 0, broken: 0, mult: 1, combo: 0, best: 0,
      hits: { perfect: 0, good: 0, weak: 0 }, swings: 0, pieces: [] };
  },
  update(st, dt, api) {
    st.pos += st.dir * dt * st.speed * (1 + api.time * 0.02);
    if (st.pos > 1) { st.pos = 1; st.dir = -1; } if (st.pos < 0) { st.pos = 0; st.dir = 1; }
    st.cool = Math.max(0, st.cool - dt); st.animT -= dt; st.wob = Math.max(0, st.wob - dt * 6);
    if (st.animT <= 0 && st.anim !== 'idle') st.anim = api.playing ? 'idle' : 'happy';
    st.lunge = Math.max(0, st.lunge - dt * 5);
    for (const p of st.pieces) { p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 220 * dt; p.r += p.vr * dt; }
    st.pieces = st.pieces.filter((p) => p.y < H + 20);
  },
  press(st, id, api) {
    if (st.cool > 0) return;
    st.cool = 0.32; st.swings++;
    const off = Math.abs(st.pos - 0.5) * 2; // 0 at centre
    const q = off <= st.green ? 'perfect' : off <= st.yellow ? 'good' : 'weak';
    st.hits[q]++;
    st.anim = 'attack'; st.animT = 0.3; st.lunge = 1;
    if (q === 'perfect') { st.combo++; st.best = Math.max(st.best, st.combo); } else st.combo = 0;
    st.mult = 1 + Math.min(8, st.combo) * 0.25;
    const dmg = q === 'perfect' ? 3 : q === 'good' ? 2 : 0.5;
    st.hp -= dmg; st.wob = 1;
    const pts = (q === 'perfect' ? 100 : q === 'good' ? 50 : 10) * st.mult;
    api.add(pts);
    const T = TARGETS[Math.min(st.ti, TARGETS.length - 1)];
    api.burst(132, 150, q === 'perfect' ? 16 : 8, q === 'weak' ? '#9aa3ad' : '#ffd23f', q === 'perfect' ? 80 : 50);
    api.float(q === 'perfect' ? 'PERFECT!' : q === 'good' ? 'GOOD' : 'WEAK', 132, 112, q === 'perfect' ? '#ffd23f' : q === 'good' ? '#7dff8a' : '#ff8a8a', q === 'perfect' ? 11 : 9);
    if (q === 'perfect') { api.sfx.crit(); api.shake = 3; api.vibrate(25); } else if (q === 'good') api.sfx.hit(); else api.sfx.miss();
    if (st.hp <= 0) {
      st.broken++; api.add(250); api.sfx.ok(); api.shake = 5; api.vibrate([30, 30, 30]);
      for (let i = 0; i < 10; i++) st.pieces.push({ x: 132 + api.rnd(-10, 10), y: 150 + api.rnd(-24, 0), vx: api.rnd(20, 90), vy: api.rnd(-140, -40), r: 0, vr: api.rnd(-8, 8), s: api.rnd(3, 7), col: i % 2 ? T.col : T.dark });
      api.float(`${T.n} destroyed! +250`, W / 2, 70, '#7cf0ff', 9);
      st.ti++; st.hp = TARGETS[Math.min(st.ti, TARGETS.length - 1)].hp + Math.max(0, st.ti - 4) * 6;
    }
  },
  draw(st, g, api) {
    sky(g, '#1a2a4a', '#3a2a4a');
    // dojo floor and back wall
    api.rect(0, 160, W, 80, '#5a3e2a'); for (let x = 0; x < W; x += 16) api.rect(x, 160, 1, 80, '#4a3222');
    api.rect(0, 158, W, 3, '#8a6a4a');
    for (let i = 0; i < 6; i++) api.rect(10 + i * 30, 40, 18, 90, 'rgba(255,255,255,.04)');
    // target
    const T = TARGETS[Math.min(st.ti, TARGETS.length - 1)], max = T.hp + Math.max(0, st.ti - 4) * 6;
    const wob = Math.sin(api.t * 60) * st.wob * 2;
    const tx = 132 + wob, ty = 160;
    if (T.n === 'Dummy') { api.rect(tx - 2, ty - 50, 4, 50, T.dark); api.rect(tx - 12, ty - 46, 24, 28, T.col); api.rect(tx - 7, ty - 56, 14, 12, T.col); }
    else { api.rect(tx - 16, ty - 34, 32, 34, T.dark); api.rect(tx - 14, ty - 36, 28, 32, T.col); api.rect(tx - 10, ty - 33, 8, 4, 'rgba(255,255,255,.35)'); }
    // cracks grow as it takes damage
    const dmg = 1 - Math.max(0, st.hp) / max;
    g.strokeStyle = '#1b1d24'; g.lineWidth = 1.2;
    for (let i = 0; i < Math.floor(dmg * 6); i++) { g.beginPath(); g.moveTo(tx - 8 + i * 3, ty - 30 + (i % 3) * 6); g.lineTo(tx - 2 + i * 2, ty - 18 + (i % 2) * 5); g.lineTo(tx + 4 - i, ty - 10); g.stroke(); }
    api.rect(tx - 16, ty - 62, 32, 3, '#00000066'); api.rect(tx - 16, ty - 62, 32 * Math.max(0, st.hp) / max, 3, '#ff6a6a');
    api.text(T.n, tx, ty - 68, '#cfd8ea', 6);
    for (const p of st.pieces) { g.save(); g.translate(p.x, p.y); g.rotate(p.r); g.fillStyle = p.col; g.fillRect(-p.s / 2, -p.s / 2, p.s, p.s); g.restore(); }
    // partner
    api.pet(st.anim, 70 + st.lunge * 22, 160, { h: 40, t: st.anim === 'attack' ? (0.3 - st.animT) * 1000 : undefined });
    // power meter
    const mx = 20, my = 196, mw = W - 40, mh = 12;
    api.rect(mx - 2, my - 2, mw + 4, mh + 4, '#0b0f1c');
    api.rect(mx, my, mw, mh, '#c8303a');
    const yw = mw * st.yellow, gw = mw * st.green;
    api.rect(mx + mw / 2 - yw / 2, my, yw, mh, '#f0b830');
    api.rect(mx + mw / 2 - gw / 2, my, gw, mh, '#4fd06a');
    api.rect(mx + st.pos * mw - 1.5, my - 4, 3, mh + 8, '#ffffff');
    api.text(`Targets ${st.broken}`, 8, 18, '#cfd8ea', 7, 'left');
    if (st.combo > 1) api.text(`${st.combo} perfect streak!`, W - 8, 18, '#ffd23f', 7, 'right');
  },
  end(st) { st.anim = 'happy'; st.animT = 9; },
  result(st, api) {
    const n = Math.max(1, st.swings);
    const acc = (st.hits.perfect + st.hits.good * 0.55 + st.hits.weak * 0.1) / n;
    const destroyed = Math.min(1, st.broken / [3, 4, 5][api.diff]);
    const perf = st.swings < 4 ? acc * 0.4 : 0.6 * acc + 0.25 * destroyed + 0.15 * Math.min(1, st.best / 6);
    return { perf, lines: [['Perfect strikes', st.hits.perfect], ['Good strikes', st.hits.good], ['Weak strikes', st.hits.weak], ['Targets destroyed', st.broken], ['Best perfect streak', st.best]] };
  },
};
