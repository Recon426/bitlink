// Element visual effects for attacks: small pixel-scale shots and impacts that show the move's element.
// Look only: nothing here reads or changes damage, stats or any game state.

// Colours and particle per element (light -> dark)
export const KIT = {
  fire:     { p: 'ember',  c: ['#fff3a0', '#ffb02b', '#ff5a1f', '#c8261a'] },
  water:    { p: 'drop',   c: ['#e6f6ff', '#7cc4ff', '#3a8dff', '#1d4fc0'] },
  nature:   { p: 'leaf',   c: ['#d8ff9a', '#8be04a', '#4fb52c', '#2a7a22'] },
  electric: { p: 'zap',    c: ['#ffffff', '#fff27a', '#ffd21f', '#7fe9ff'] },
  earth:    { p: 'rock',   c: ['#e8c08a', '#b07a45', '#7d5230', '#4a3020'] },
  wind:     { p: 'streak', c: ['#ffffff', '#d8fffb', '#aef2ec', '#62c9c3'] },
  light:    { p: 'star',   c: ['#ffffff', '#fff6c8', '#ffe39a', '#ffc23f'] },
  dark:     { p: 'mote',   c: ['#f0dcff', '#c08cff', '#8a4dff', '#3b1678'] },
  neutral:  { p: 'spark',  c: ['#ffffff', '#e4e8ee', '#c9ced6', '#9aa6bd'] },
};

// Per-move look: shot = how it travels, hit = how it lands, p = particle override.
// shot: orb | beam | bolt | wave | volley | dash   hit: burst | ring | pillar | rain | implode | slash | quake | cross | geyser | bloom
const M = {
  // Light / wind / fire birds
  glow_ray:          { shot: 'beam', hit: 'cross' },
  gloria_wing:       { shot: 'dash', hit: 'slash', p: 'feather' },
  vortex_breaker:    { shot: 'wave', hit: 'implode' },
  divine_talon:      { shot: 'dash', hit: 'slash', n: 3 },
  judgment_talon:    { shot: 'dash', hit: 'cross', n: 2 },
  heaven_gale:       { shot: 'wave', hit: 'rain', p: 'feather' },
  aeternum_break:    { shot: 'dash', hit: 'ring', n: 2 },
  heavens_ascension: { shot: 'none', hit: 'rain' },
  spear_of_sanctis:  { shot: 'beam', hit: 'pillar' },
  solar_roar:        { shot: 'beam', hit: 'ring' },
  // Earth
  boulder_kick:        { shot: 'dash', hit: 'burst' },
  rock_volley:         { shot: 'volley', hit: 'burst' },
  cannon_kick:         { shot: 'orb', hit: 'ring', size: 4 },
  seismic_tackle:      { shot: 'dash', hit: 'quake' },
  meteor_volley:       { shot: 'none', hit: 'rain' },
  faultline_drive:     { shot: 'dash', hit: 'quake', n: 2 },
  continental_breaker: { shot: 'dash', hit: 'geyser' },
  titan_bicycle:       { shot: 'orb', hit: 'cross', size: 4 },
  final_whistle:       { shot: 'wave', hit: 'ring', n: 3 },
  // Fire
  ember_fist:      { shot: 'dash', hit: 'burst' },
  forge_hammer:    { shot: 'dash', hit: 'quake', p: 'ember' },
  furnace_blast:   { shot: 'beam', hit: 'burst' },
  molten_anvil:    { shot: 'none', hit: 'geyser', p: 'magma' },
  crucible_burst:  { shot: 'orb', hit: 'ring', size: 4 },
  genesis_hammer:  { shot: 'dash', hit: 'pillar' },
  eternal_furnace: { shot: 'beam', hit: 'geyser' },
  worldforge:      { shot: 'none', hit: 'rain', p: 'magma' },
  // Electric
  spark_shot:      { shot: 'orb', hit: 'burst', size: 2 },
  volt_punch:      { shot: 'dash', hit: 'cross' },
  circuit_dash:    { shot: 'dash', hit: 'slash', n: 3 },
  rail_pulse:      { shot: 'beam', hit: 'burst' },
  thunder_drive:   { shot: 'dash', hit: 'pillar', p: 'zap' },
  omega_railgun:   { shot: 'beam', hit: 'ring', n: 2 },
  maximum_voltage: { shot: 'bolt', hit: 'pillar', n: 3 },
  emp_dominion:    { shot: 'none', hit: 'ring', n: 3 },
  // Water
  bubble_burst:    { shot: 'volley', hit: 'burst', p: 'bubble' },
  aqua_jet:        { shot: 'beam', hit: 'burst' },
  hydro_claw:      { shot: 'dash', hit: 'slash', n: 3 },
  pressure_crush:  { shot: 'dash', hit: 'implode' },
  riptide_cannon:  { shot: 'beam', hit: 'ring' },
  abyssal_cannon:  { shot: 'orb', hit: 'geyser', size: 5 },
  abyssal_crusher: { shot: 'dash', hit: 'quake', p: 'drop' },
  depth_dominion:  { shot: 'none', hit: 'geyser', n: 2 },
  // Wind
  gust_shot:       { shot: 'wave', hit: 'burst' },
  cyclone_burst:   { shot: 'wave', hit: 'implode' },
  gale_impact:     { shot: 'orb', hit: 'ring', size: 4 },
  jetstream_rush:  { shot: 'dash', hit: 'slash', n: 2 },
  tempest_burst:   { shot: 'wave', hit: 'rain', n: 2 },
  skybreaker:      { shot: 'dash', hit: 'pillar' },
  // Dark
  dark_spark:           { shot: 'orb', hit: 'burst', size: 2 },
  void_coil:            { shot: 'wave', hit: 'implode' },
  gravity_pulse:        { shot: 'orb', hit: 'ring', size: 4 },
  gravity_crush:        { shot: 'none', hit: 'implode', n: 2 },
  dark_matter:          { shot: 'orb', hit: 'implode', size: 5 },
  spacetime_rupture:    { shot: 'none', hit: 'cross', n: 2 },
  singularity_collapse: { shot: 'orb', hit: 'implode', size: 6, n: 3 },
  // Nature
  pollen_shot:     { shot: 'volley', hit: 'burst', p: 'pollen' },
  petal_storm:     { shot: 'volley', hit: 'rain', p: 'petal' },
  thorn_lash:      { shot: 'dash', hit: 'slash', n: 2, p: 'leaf' },
  blossom_blade:   { shot: 'dash', hit: 'slash', n: 3, p: 'petal' },
  toxic_pollen:    { shot: 'wave', hit: 'bloom', p: 'spore' },
  orchid_requiem:  { shot: 'none', hit: 'bloom', p: 'petal', n: 2 },
  thousand_petals: { shot: 'volley', hit: 'rain', p: 'petal', n: 2 },
};

// Every other technique still gets a look of its own, picked from its name so it never changes.
const SHOTS_S = ['orb', 'beam', 'wave', 'volley', 'bolt'], HITS = ['burst', 'ring', 'implode', 'cross', 'geyser', 'rain', 'pillar'];
function hash(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; }
export function moveLook(id, mv) {
  const el = KIT[mv?.el] ? mv.el : 'neutral', kit = KIT[el];
  const base = M[id] || (() => {
    const h = hash(id || ''), phys = mv?.k === 'p';
    if (el === 'neutral') return { shot: phys ? 'dash' : 'orb', hit: phys ? 'burst' : 'ring' };
    return { shot: phys ? 'dash' : SHOTS_S[h % SHOTS_S.length], hit: phys ? ['slash', 'burst', 'quake', 'cross'][(h >> 4) % 4] : HITS[(h >> 4) % HITS.length] };
  })();
  const shot = base.shot === 'bolt' && el !== 'electric' ? 'beam' : base.shot;
  return { el, c: kit.c, p: base.p || kit.p, shot, hit: base.hit, n: base.n || 1, size: base.size || 3 };
}

// ---- particles -------------------------------------------------------------
const pick = (a) => a[(Math.random() * a.length) | 0];
// gravity / drag per particle kind
const PHYS = { ember: { g: -40 }, magma: { g: 90 }, drop: { g: 160 }, rock: { g: 200 }, leaf: { g: 18 }, petal: { g: 14 }, feather: { g: 10 }, pollen: { g: -6 }, spore: { g: -10 }, bubble: { g: -30 } };
export function part(parts, look, x, y, o = {}) {
  const kind = o.kind || look.p, ph = PHYS[kind] || {};
  parts.add('fx', x, y, { g: ph.g || 0, life: 0.6, ...o, k: kind, col: o.col || pick(look.c.slice(0, 3)), dark: look.c[3] });
}
export function drawPart(x, p, X, Y, now) {
  const c = p.col;
  switch (p.k) {
    case 'ember': { const t = 1 - p.life / p.max; x.fillStyle = t < 0.3 ? '#fff3a0' : t < 0.6 ? '#ffb02b' : '#ff5a1f'; x.fillRect(X, Y, 2, 2); break; }
    case 'magma': x.fillStyle = p.dark; x.fillRect(X - 1, Y - 1, 4, 4); x.fillStyle = c; x.fillRect(X, Y, 2, 2); break;
    case 'drop': x.fillStyle = c; x.fillRect(X, Y, 1, 3); x.fillRect(X - 1, Y + 1, 3, 2); break;
    case 'bubble': x.fillStyle = c; x.fillRect(X - 1, Y - 2, 3, 1); x.fillRect(X - 1, Y + 2, 3, 1); x.fillRect(X - 2, Y - 1, 1, 3); x.fillRect(X + 2, Y - 1, 1, 3); x.fillStyle = '#ffffff'; x.fillRect(X, Y - 1, 1, 1); break;
    case 'leaf': { const f = ((now / 90 + p.x) | 0) % 2; x.fillStyle = c; x.fillRect(X, Y, f ? 3 : 1, f ? 1 : 3); x.fillStyle = p.dark; x.fillRect(X + (f ? 1 : 0), Y + (f ? 0 : 1), 1, 1); break; }
    case 'petal': { const f = ((now / 110 + p.y) | 0) % 2; x.fillStyle = f ? '#ff8fc8' : '#ffc8e4'; x.fillRect(X, Y, 2, 2); x.fillRect(X + (f ? 2 : -1), Y + 1, 1, 1); break; }
    case 'feather': x.fillStyle = c; x.fillRect(X, Y, 3, 1); x.fillRect(X + 1, Y + 1, 2, 1); break;
    case 'pollen': x.fillStyle = '#ffe866'; x.fillRect(X, Y, 1, 1); x.fillStyle = '#fff8c0'; x.fillRect(X + 1, Y, 1, 1); break;
    case 'spore': x.fillStyle = (p.x | 0) % 2 ? '#b57bff' : '#9be04a'; x.fillRect(X, Y, 2, 2); break;
    case 'rock': x.fillStyle = p.dark; x.fillRect(X - 1, Y - 1, 4, 3); x.fillStyle = c; x.fillRect(X, Y - 1, 2, 2); break;
    case 'streak': { const l = Math.min(6, Math.hypot(p.vx, p.vy) / 18), ux = p.vx / (Math.hypot(p.vx, p.vy) || 1), uy = p.vy / (Math.hypot(p.vx, p.vy) || 1); x.fillStyle = c; for (let i = 0; i < l; i++) x.fillRect(Math.round(X - ux * i), Math.round(Y - uy * i), 1, 1); break; }
    case 'star': x.fillStyle = c; x.fillRect(X, Y - 1, 1, 3); x.fillRect(X - 1, Y, 3, 1); if (p.life / p.max > 0.5) { x.fillStyle = '#ffffff'; x.fillRect(X, Y, 1, 1); } break;
    case 'zap': { x.fillStyle = c; const s = ((now / 40) | 0) % 2; x.fillRect(X, Y, 1, 2); x.fillRect(X + (s ? 1 : -1), Y + 2, 1, 2); break; }
    case 'mote': x.fillStyle = p.dark; x.fillRect(X - 1, Y - 1, 3, 3); x.fillStyle = c; x.fillRect(X, Y, 1, 1); break;
    default: x.fillStyle = c; x.fillRect(X, Y, 2, 2);
  }
}

// ---- shots and impacts -----------------------------------------------------
// fx objects live in scene.efx: { t0, dur, draw(x, k, now) } where k goes 0..1
const lerp = (a, b, t) => a + (b - a) * t;
export function shot(scene, look, from, to, dur) {
  const a = scene.center(from), b = scene.center(to), S = look.size, now0 = performance.now();
  const add = (o) => scene.efx.push({ t0: now0, dur, ...o });
  switch (look.shot) {
    case 'orb': add({ draw: (x, k) => {
      const px = lerp(a.x, b.x, k), py = lerp(a.y, b.y, k) - Math.sin(k * Math.PI) * 10;
      x.fillStyle = look.c[3]; x.fillRect(Math.round(px - S - 1), Math.round(py - S - 1), S * 2 + 2, S * 2 + 2);
      x.fillStyle = look.c[2]; x.fillRect(Math.round(px - S), Math.round(py - S), S * 2, S * 2);
      x.fillStyle = look.c[0]; x.fillRect(Math.round(px - S / 2), Math.round(py - S / 2), Math.max(1, S), Math.max(1, S));
      if (Math.random() < 0.8) part(scene.parts, look, px, py, { vx: (Math.random() - 0.5) * 24, vy: (Math.random() - 0.5) * 24, life: 0.35 });
    } }); break;
    case 'beam': add({ draw: (x, k) => {
      const reach = Math.min(1, k * 2.2), fade = k > 0.7 ? (1 - k) / 0.3 : 1, w = Math.max(1, Math.round(S * 0.8 * fade));
      const ex = lerp(a.x, b.x, reach), ey = lerp(a.y, b.y, reach), n = Math.ceil(Math.hypot(ex - a.x, ey - a.y));
      for (let i = 0; i <= n; i += 1) {
        const t = i / Math.max(1, n), X = Math.round(lerp(a.x, ex, t)), Y = Math.round(lerp(a.y, ey, t) + (look.el === 'water' || look.el === 'wind' ? Math.sin(i / 3 + k * 20) : 0));
        x.fillStyle = look.c[2]; x.fillRect(X, Y - w, 1, w * 2 + 1); x.fillStyle = look.c[0]; x.fillRect(X, Y - (w >> 1), 1, (w >> 1) * 2 + 1);
      }
      if (Math.random() < 0.9) part(scene.parts, look, lerp(a.x, ex, Math.random()), lerp(a.y, ey, Math.random()), { vx: (Math.random() - 0.5) * 30, vy: (Math.random() - 0.5) * 30, life: 0.4 });
    } }); break;
    case 'bolt': add({ draw: (x, k) => {
      if (((k * 9) | 0) % 2) return; // flicker
      let X = a.x, Y = a.y; const steps = 9;
      for (let i = 1; i <= steps; i++) {
        const t = i / steps, nx = lerp(a.x, b.x, t), ny = lerp(a.y, b.y, t) + (i < steps ? (Math.random() - 0.5) * 14 : 0);
        line(x, X, Y, nx, ny, look.c[1]); line(x, X, Y + 1, nx, ny + 1, look.c[3]); X = nx; Y = ny;
      }
    } }); break;
    case 'wave': add({ draw: (x, k) => {
      const px = lerp(a.x, b.x, k), py = lerp(a.y, b.y, k), dir = Math.sign(b.x - a.x) || 1, r = 6 + S * 2;
      for (let i = -r; i <= r; i++) { const X = Math.round(px + dir * (Math.sqrt(Math.max(0, r * r - i * i)) * 0.5 - r * 0.25)), Y = Math.round(py + i); x.fillStyle = Math.abs(i) > r - 2 ? look.c[3] : look.c[1]; x.fillRect(X, Y, 2, 1); x.fillStyle = look.c[0]; x.fillRect(X - dir, Y, 1, 1); }
      if (Math.random() < 0.7) part(scene.parts, look, px, py + (Math.random() - 0.5) * r * 2, { vx: -dir * 30, vy: (Math.random() - 0.5) * 10, life: 0.35, kind: look.el === 'wind' ? 'streak' : undefined });
    } }); break;
    case 'volley': for (let j = 0; j < 4; j++) {
      const off = (j - 1.5) * 5;
      scene.efx.push({ t0: now0 + j * 45, dur: dur * 0.8, draw: (x, k) => {
        const px = lerp(a.x, b.x, k), py = lerp(a.y + off, b.y + off * 0.3, k) - Math.sin(k * Math.PI) * (8 + j * 3);
        part(scene.parts, look, px, py, { vx: 0, vy: 0, g: 0, life: 0.12 });
      } });
    } break;
    case 'dash': add({ draw: (x, k) => { // speed lines behind the attacker
      const c = scene.center(from), dir = Math.sign(b.x - a.x) || 1;
      if (Math.random() < 0.9) part(scene.parts, look, c.x - dir * 8, c.y + (Math.random() - 0.5) * 14, { vx: -dir * 50, vy: 0, g: 0, life: 0.25, kind: look.el === 'wind' || look.el === 'electric' ? undefined : 'streak', col: look.c[1] });
    } }); break;
  }
}

export function impact(scene, look, on, crit) {
  const c = scene.center(on), floor = scene.pos[on].y, now0 = performance.now(), P = scene.parts, N = look.n, big = crit ? 1.4 : 1;
  const add = (dur, draw, delay = 0) => scene.efx.push({ t0: now0 + delay, dur, draw });
  const burst = (n, sp, o = {}) => { for (let i = 0; i < n; i++) { const a = Math.random() * Math.PI * 2, s = sp * (0.4 + Math.random() * 0.8); part(P, look, c.x, c.y, { vx: Math.cos(a) * s, vy: Math.sin(a) * s, ...o }); } };
  switch (look.hit) {
    case 'burst': burst(Math.round(16 * big), 60); break;
    case 'ring': for (let j = 0; j < N; j++) add(380, (x, k) => ring(x, c.x, c.y, 4 + k * 26 * big, look.c[k < 0.5 ? 1 : 2], 1 - k), j * 120); burst(10, 40); break;
    case 'cross': for (let j = 0; j < N; j++) add(320, (x, k) => { const r = (1 - Math.abs(k * 2 - 1)) * 18 * big; x.fillStyle = look.c[1]; x.fillRect(Math.round(c.x - r), Math.round(c.y), Math.round(r * 2), 1); x.fillRect(Math.round(c.x), Math.round(c.y - r), 1, Math.round(r * 2)); x.fillStyle = look.c[0]; x.fillRect(Math.round(c.x - r / 2), Math.round(c.y), Math.round(r), 1); x.fillRect(Math.round(c.x), Math.round(c.y - r / 2), 1, Math.round(r)); }, j * 140); burst(8, 35); break;
    case 'slash': for (let j = 0; j < N; j++) add(220, (x, k) => { const o = (j - (N - 1) / 2) * 6, d = 14 * big, t = Math.min(1, k * 2.5), a = 1 - Math.max(0, k - 0.5) * 2; x.globalAlpha = a; for (let i = 0; i < d * 2 * t; i++) { const X = Math.round(c.x - d + i + o), Y = Math.round(c.y - d + i); x.fillStyle = look.c[0]; x.fillRect(X, Y, 1, 1); x.fillStyle = look.c[2]; x.fillRect(X + 1, Y, 1, 1); } x.globalAlpha = 1; }, j * 70); burst(8, 45); break;
    case 'pillar': add(480, (x, k) => { const w = Math.round((1 - Math.abs(k * 2 - 1)) * 4 * big) + 1, top = Math.round(c.y - 44 * Math.min(1, k * 3)); x.globalAlpha = 0.85; x.fillStyle = look.c[2]; x.fillRect(c.x - w, top, w * 2, floor - top); x.fillStyle = look.c[0]; x.fillRect(c.x - (w >> 1), top, Math.max(1, w), floor - top); x.globalAlpha = 1; });
      for (let i = 0; i < 12; i++) part(P, look, c.x + (Math.random() - 0.5) * 12, floor - Math.random() * 40, { vx: (Math.random() - 0.5) * 20, vy: -40 - Math.random() * 40, g: 0, life: 0.6 }); break;
    case 'geyser': for (let i = 0; i < Math.round(22 * big); i++) part(P, look, c.x + (Math.random() - 0.5) * 16, floor, { vx: (Math.random() - 0.5) * 40, vy: -90 - Math.random() * 70, g: 180, life: 0.9 });
      add(300, (x, k) => ring(x, c.x, floor, 6 + k * 18, look.c[1], 1 - k, 0.3)); break;
    case 'rain': for (let i = 0; i < Math.round(14 * N * big); i++) setTimeout(() => part(P, look, c.x + (Math.random() - 0.5) * 34, c.y - 50 - Math.random() * 20, { vx: (Math.random() - 0.5) * 10 - 10, vy: 120 + Math.random() * 40, g: 0, life: 0.45 }), i * 22); break;
    case 'implode': for (let j = 0; j < N; j++) add(420, (x, k) => ring(x, c.x, c.y, (1 - k) * 22 * big + 2, look.c[2], k, 1), j * 120);
      for (let i = 0; i < 18; i++) { const a = Math.random() * Math.PI * 2, r = 18 + Math.random() * 10; part(P, look, c.x + Math.cos(a) * r, c.y + Math.sin(a) * r, { vx: -Math.cos(a) * r * 2.4, vy: -Math.sin(a) * r * 2.4, g: 0, life: 0.4 }); }
      setTimeout(() => burst(10, 50), 400); break;
    case 'quake': add(420, (x, k) => { x.fillStyle = look.c[3]; const w = 40 * Math.min(1, k * 3); for (let i = -w; i < w; i += 2) x.fillRect(Math.round(c.x + i), Math.round(floor + Math.sin(i * 1.7) * 1.5), 2, 1); });
      for (let i = 0; i < Math.round(14 * big); i++) part(P, look, c.x + (Math.random() - 0.5) * 50, floor - 2, { kind: look.el === 'earth' || look.el === 'fire' ? (look.p === 'ember' ? 'rock' : look.p) : look.p, vx: (Math.random() - 0.5) * 30, vy: -60 - Math.random() * 60, g: 220, life: 0.7 });
      scene.shake = Math.max(scene.shake, 5); break;
    case 'bloom': add(500, (x, k) => { for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2 + k * 2, r = 4 + k * 16; x.fillStyle = look.c[i % 2]; x.fillRect(Math.round(c.x + Math.cos(a) * r) - 1, Math.round(c.y + Math.sin(a) * r) - 1, 3, 3); } });
      for (let i = 0; i < 16 * N; i++) setTimeout(() => part(P, look, c.x + (Math.random() - 0.5) * 30, c.y + (Math.random() - 0.5) * 20, { vx: (Math.random() - 0.5) * 16, vy: -10 - Math.random() * 10, life: 0.8 }), i * 25); break;
  }
}

export function drawEfx(scene, x, now) {
  scene.efx = scene.efx.filter((e) => now - e.t0 < e.dur);
  for (const e of scene.efx) { const k = (now - e.t0) / e.dur; if (k >= 0) e.draw(x, k, now); }
}
function line(x, x0, y0, x1, y1, col) { const n = Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))); x.fillStyle = col; for (let i = 0; i <= n; i++) { const t = i / Math.max(1, n); x.fillRect(Math.round(lerp(x0, x1, t)), Math.round(lerp(y0, y1, t)), 1, 1); } }
function ring(x, cx, cy, r, col, a, sy = 1) { x.globalAlpha = Math.max(0, Math.min(1, a)); x.fillStyle = col; const n = Math.max(8, Math.round(r * 3)); for (let i = 0; i < n; i++) { const t = i / n * Math.PI * 2; x.fillRect(Math.round(cx + Math.cos(t) * r), Math.round(cy + Math.sin(t) * r * sy), 1, 1); } x.globalAlpha = 1; }
