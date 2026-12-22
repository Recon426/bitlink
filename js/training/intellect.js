// Intelligence — Code Sync: drag through chains of matching element symbols on a data grid.
import { W, H, ELEMENT_COLS } from './runner.js';

const ALL = ['fire', 'water', 'light', 'dark', 'wind', 'nature', 'earth', 'electric']; // the eight BITLINK elements
const COLS = 6, ROWS = 6, CELL = 26, GX = (W - COLS * CELL) / 2, GY = 62;

export default {
  id: 'intellect', title: 'Code Sync', duration: 30,
  hint: 'Drag across 3+ matching symbols in a row',
  controls: [],
  setup(api) {
    const d = api.diff, types = ALL.slice(0, [4, 6, 8][d]);
    const st = { types, grid: [], chain: [], wrong: null, correct: 0, incorrect: 0, cleared: 0, chains: [], puzzles: 0, need: [24, 30, 36][d],
      combo: 0, mult: 1, anim: 'idle', animT: 0, glow: 0, fall: [] };
    for (let i = 0; i < COLS * ROWS; i++) st.grid.push(this.rand(st));
    return st;
  },
  rand(st) { return { t: st.types[Math.floor(Math.random() * st.types.length)], y: 0 }; },
  cellAt(x, y) { const c = Math.floor((x - GX) / CELL), r = Math.floor((y - GY) / CELL); return c >= 0 && c < COLS && r >= 0 && r < ROWS ? r * COLS + c : -1; },
  update(st, dt, api) {
    st.animT -= dt; st.glow = Math.max(0, st.glow - dt * 2);
    if (st.animT <= 0) st.anim = !api.playing && api.time > 0 ? 'happy' : 'idle';
    for (const c of st.grid) c.y = Math.max(0, c.y - dt * 160);
    if (st.wrong) { st.wrong.t -= dt; if (st.wrong.t <= 0) st.wrong = null; }
  },
  pointer(st, type, x, y, api) {
    const i = this.cellAt(x, y);
    if (type === 'down') { st.chain = i >= 0 ? [i] : []; if (i >= 0) api.sfx.tap(); return; }
    if (type === 'move') {
      if (!st.chain.length || i < 0 || st.chain.includes(i)) { if (st.chain.length > 1 && i === st.chain[st.chain.length - 2]) st.chain.pop(); return; }
      const last = st.chain[st.chain.length - 1], dr = Math.abs(Math.floor(i / COLS) - Math.floor(last / COLS)), dc = Math.abs((i % COLS) - (last % COLS));
      if (dr > 1 || dc > 1) return; // must be a neighbour (diagonals allowed)
      if (st.grid[i].t !== st.grid[st.chain[0]].t) { this.fail(st, api, i); return; }
      st.chain.push(i); api.sfx.tap();
      return;
    }
    if (type === 'up') {
      const ch = st.chain; st.chain = [];
      if (ch.length >= 3) this.clear(st, api, ch);
      else if (ch.length === 2) this.fail(st, api, ch[1]);
    }
  },
  fail(st, api, i) {
    st.incorrect++; st.combo = 0; st.mult = 1; st.chain = []; st.wrong = { i, t: 0.35 };
    st.anim = 'hurt'; st.animT = 0.4; api.sfx.no(); api.vibrate(40);
  },
  clear(st, api, ch) {
    st.correct++; st.combo++; st.mult = 1 + Math.min(8, st.combo - 1) * 0.25; st.chains.push(ch.length);
    const pts = ch.length * ch.length * 10 * st.mult; api.add(pts);
    const t = st.grid[ch[0]].t, col = ELEMENT_COLS[t];
    for (const i of ch) api.burst(GX + (i % COLS) * CELL + CELL / 2, GY + Math.floor(i / COLS) * CELL + CELL / 2, 4, col, 40, 0.4);
    const last = ch[ch.length - 1];
    api.float(`+${Math.round(pts)}`, GX + (last % COLS) * CELL + CELL / 2, GY + Math.floor(last / COLS) * CELL, col, 9);
    if (ch.length >= 5) { api.float('DATA SURGE!', W / 2, GY - 10, '#ffd23f', 10); st.glow = 1; api.sfx.crit(); api.shake = 3; } else api.sfx.ok();
    st.anim = 'happy'; st.animT = 0.6;
    // gravity: remove and drop columns, refill from the top
    for (let c = 0; c < COLS; c++) {
      const kept = []; for (let r = ROWS - 1; r >= 0; r--) { const i = r * COLS + c; if (!ch.includes(i)) kept.push({ cell: st.grid[i], r }); }
      const drop = ROWS - kept.length;
      for (let k = 0, r = ROWS - 1; r >= 0; r--, k++) {
        const i = r * COLS + c;
        if (k < kept.length) { const { cell, r: r0 } = kept[k]; cell.y += (r - r0) * CELL; st.grid[i] = cell; }
        else st.grid[i] = { ...this.rand(st), y: drop * CELL };
      }
    }
    st.cleared += ch.length;
    if (st.cleared >= st.need * (st.puzzles + 1)) { st.puzzles++; api.add(300); api.float('PUZZLE COMPLETE +300', W / 2, GY - 22, '#7dff8a', 9); api.sfx.level(); }
  },
  draw(st, g, api) {
    api.rect(0, 0, W, H, '#0a1024');
    g.fillStyle = '#12204a'; for (let x = 0; x < W; x += 10) g.fillRect(x, 0, 1, H);
    for (let i = 0; i < 14; i++) api.text(((i * 37 + Math.floor(api.t * 6)) % 2) ? '1' : '0', (i * 53) % W, ((i * 71 + api.t * 30) % H), 'rgba(79,214,255,.25)', 7);
    // partner thinking at the top
    api.pet(st.anim, 30, 52, { h: 30 });
    if (st.anim === 'idle') { const a = (api.t * 4) % 6.28; api.rect(30 + Math.cos(a) * 14, 18 + Math.sin(a) * 4, 2, 2, '#7cf0ff'); }
    api.text(`Puzzle ${st.puzzles + 1}`, W - 8, 20, '#cfd8ea', 7, 'right');
    const prog = (st.cleared - st.need * st.puzzles) / st.need;
    api.rect(W - 70, 28, 62, 4, '#1f2c5a'); api.rect(W - 70, 28, 62 * Math.min(1, prog), 4, '#7dff8a');
    // grid
    api.rect(GX - 3, GY - 3, COLS * CELL + 6, ROWS * CELL + 6, st.glow > 0 ? `rgba(255,210,63,${0.3 + st.glow * 0.5})` : '#1f2c5a');
    g.save(); g.beginPath(); g.rect(GX, GY, COLS * CELL, ROWS * CELL); g.clip();
    for (let i = 0; i < COLS * ROWS; i++) {
      const c = st.grid[i], x = GX + (i % COLS) * CELL, y = GY + Math.floor(i / COLS) * CELL - c.y;
      const sel = st.chain.includes(i), bad = st.wrong?.i === i;
      api.rect(x + 1, y + 1, CELL - 2, CELL - 2, bad ? '#5a1020' : sel ? '#2a3a6a' : '#121a36');
      glyph(g, api, c.t, x + CELL / 2, y + CELL / 2, sel ? 1.15 : 1, api.t);
    }
    g.restore();
    if (st.chain.length > 1) {
      g.strokeStyle = ELEMENT_COLS[st.grid[st.chain[0]].t]; g.lineWidth = 2.5; g.beginPath();
      st.chain.forEach((i, k) => { const x = GX + (i % COLS) * CELL + CELL / 2, y = GY + Math.floor(i / COLS) * CELL + CELL / 2; k ? g.lineTo(x, y) : g.moveTo(x, y); });
      g.stroke();
    }
    api.text(`Chains ${st.correct}  ·  Breaks ${st.incorrect}`, W / 2, GY + ROWS * CELL + 14, '#9aa6bd', 7);
  },
  end(st) { st.chain = []; },
  result(st, api) {
    const n = st.correct + st.incorrect;
    const acc = n ? st.correct / n : 0, avg = st.chains.length ? st.chains.reduce((a, b) => a + b, 0) / st.chains.length : 0;
    const perf = 0.4 * acc + 0.4 * Math.min(1, st.cleared / (st.need * 2.2)) + 0.2 * Math.min(1, (avg - 2) / 3);
    return { perf: n < 3 ? perf * 0.5 : perf, lines: [['Correct chains', st.correct], ['Broken chains', st.incorrect], ['Accuracy', Math.round(acc * 100) + '%'], ['Average chain', avg.toFixed(1)], ['Puzzles completed', st.puzzles]] };
  },
};

// Simple pixel glyphs for each element symbol
function glyph(g, api, t, x, y, s, time) {
  const c = ELEMENT_COLS[t], r = (a, b, w, h, col = c) => api.rect(x + a * s, y + b * s, w * s, h * s, col);
  r(-9, -9, 18, 18, 'rgba(255,255,255,.05)');
  switch (t) {
    case 'fire': r(-2, -8, 4, 4); r(-5, -4, 10, 6); r(-6, 1, 12, 6); r(-2, 0, 4, 5, '#ffe46b'); break;
    case 'water': r(-1, -8, 2, 3); r(-3, -5, 6, 4); r(-5, -1, 10, 6); r(-3, 5, 6, 2); r(-3, -1, 2, 3, '#cfe6ff'); break;
    case 'light': r(-2, -8, 4, 16); r(-8, -2, 16, 4); r(-5, -5, 10, 10); r(-2, -2, 4, 4, '#ffffff'); break;
    case 'dark': r(-6, -6, 10, 12); r(-2, -7, 8, 2, '#121a36'); r(-1, -5, 7, 10, '#121a36'); break;
    case 'wind': r(-7, -5, 11, 2); r(3, -7, 2, 3); r(-7, 0, 14, 2); r(-5, 5, 9, 2); r(4, 3, 2, 3); break;
    case 'nature': r(-1, -1, 2, 8, '#4a8a2a'); r(-6, -7, 7, 6); r(0, -5, 7, 5); break;
    case 'earth': r(-1, -7, 2, 2); r(-3, -5, 6, 3); r(-5, -2, 10, 4); r(-7, 2, 14, 5); r(-1, -5, 2, 2, '#e8c48a'); break;
    case 'electric': r(0, -8, 4, 2); r(-2, -6, 4, 4); r(-4, -2, 8, 2); r(0, 0, 4, 3); r(-2, 3, 3, 5); break;
  }
}
