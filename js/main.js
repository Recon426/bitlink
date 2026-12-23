// Bitlink — game controller. Wires state, scenes and UI together.
import { load, save, saveSoon, newSave, maxSave, TEST_MODE } from './core/store.js';
import { HABITATS } from './data/items.js';
import { unlockAudio, sfx, setSound } from './core/audio.js';
import * as Music from './core/music.js';
import { getSpecies, getFormEntry, STAGE_NAMES } from './data/species.js';
import { ITEMS, SHELLS, ACHIEVEMENTS, setStageLookup } from './data/items.js';
import { tick, feed, train, play, pet, toggleSleep, xpToNext, TRAIN_COST, clamp, gradeFor, DIFFS } from './systems/care.js';
import { checkUnlocks } from './systems/evolution.js';
import { startBattle, resolveTurn, playerEvoOptions } from './systems/battle.js';
import { wildEncounter, arenaOpponent, settleBattle, ARENA } from './systems/encounters.js';
import { initEngine, setScene, floatText } from './scenes/engine.js';
import { HabitatScene } from './scenes/habitat.js';
import { BattleScene, POS } from './scenes/battle.js';
import { Companion } from './companion/index.js';
import { openTalk } from './companion/chat.js';
import { discover } from './data/creatures.js';
import { switchPartner, neighbour, teamSize } from './systems/team.js';
import { playCry } from './core/cry.js';
import { homeForm, syncName } from './systems/care.js';
import { addFact } from './companion/memory.js';
import { initPacks, initBuiltin, packName } from './sprites/provider.js';
import { icon, elIcon } from './ui/icons.js';
import { openSheet, closeSheet, toast, el, esc } from './ui/dom.js';
import * as Sheets from './ui/sheets.js';
import { netSheet } from './ui/net.js';
import { talkInClaudeSheet } from './ui/claudelink.js';
import { MINIGAMES, runTraining } from './training/index.js';
import { runSelect } from './ui/select.js';
import { initFramepad, applyFrame } from './ui/framepad.js';
import { initFold } from './ui/fold.js';
import { getMove, kindTag, moveKind } from './data/moves.js';
import { ELEMENTS, STATUS, effectiveness } from './data/types.js';

setStageLookup((id) => getFormEntry(id)?.form.stage || 1);

const $ = (id) => document.getElementById(id);
const game = {
  s: null, companion: null, habitat: null, locked: false, mode: 'home',
  formName(id) { return packName(id) || getFormEntry(id)?.form.name || id; },
  onPet, refresh, persist, swapPartner, startBattle: beginBattle, applyShell, applyFrame: () => applyFrame(game.s?.frame), checkAchievements, rebuildMeters: () => buildMeters(),
};
window.__bitlink = game; // handy for debugging / tests

function persist() { saveSoon(game.s); refresh(); }

// ---- HUD -----------------------------------------------------------------
const METERS = [
  ['energy', 'Energy', 'bolt', '--en', (p) => [p.energy, p.maxEnergy]],
  ['hunger', 'Fullness', 'food', '--hun', (p) => [p.hunger, 100]],
  ['happy', 'Happy', 'smile', '--hap', (p) => [p.happy, 100]],
  ['bond', 'Bond', 'heart', '--bond', (p) => [p.bond, 1000]],
  ['link', 'Link', 'link', '--link', (p) => [p.link, 100]],
  ['hp', 'Health', 'guard', '--hp', (p) => [p.stats.hp, p.stats.hp]],
];
function buildMeters() {
  $('meters').innerHTML = METERS.map(([k, n, ic, col]) => `<div class="meter" data-k="${k}">${icon(ic, `var(${col})`)}<b>${n}<em data-v></em></b><div class="bar"><i style="background:var(${col})"></i></div></div>`).join('');
  $('meters').querySelector('[data-k=hp] b').firstChild.textContent = 'Level';
}
function refresh() {
  const s = game.s; if (!s) return;
  syncName(s, game.formName);
  const p = s.p;
  $('pname').textContent = p.name;
  $('plv').textContent = `Lv ${p.level}${TEST_MODE ? ' · TEST' : ''}`;
  $('bits').textContent = s.bits;
  $('xpbar').style.width = (p.xp / xpToNext(p.level)) * 100 + '%';
  for (const [k, , , , f] of METERS) {
    const m = $('meters').querySelector(`[data-k=${k}]`); if (!m) continue;
    let [v, max] = f(p);
    if (k === 'hp') { m.querySelector('[data-v]').textContent = p.level; m.querySelector('i').style.width = (p.xp / xpToNext(p.level)) * 100 + '%'; continue; }
    m.querySelector('[data-v]').textContent = Math.floor(v);
    m.querySelector('i').style.width = clamp((v / max) * 100, 0, 100) + '%';
  }
  if (game.mode === 'home') updateDockState();
}
function applyShell() {
  const sh = SHELLS[game.s?.shell] || SHELLS.tangerine, r = document.documentElement.style;
  r.setProperty('--shell', sh.main); r.setProperty('--shell-d', sh.dark); r.setProperty('--acc', sh.accent);
  document.querySelector('meta[name=theme-color]').content = sh.main;
  applyFrame(game.s?.frame);
}

// ---- Home dock -----------------------------------------------------------
function homeDock() {
  game.mode = 'home';
  const d = $('dock');
  const B = [['feed', 'Feed', 'feed'], ['train', 'Train', 'train'], ['play', 'Play', 'play'], ['rest', 'Rest', 'rest'], ['talk', 'Talk', 'talk'], ['battle', 'Battle', 'battle'], ['net', 'Adventure', 'net'], ['more', 'Menu', 'more']];
  d.className = 'dock' + (B.length === 7 ? ' seven' : '');
  d.innerHTML = B.map(([id, n, ic]) => `<button class="btn${id === 'battle' || id === 'net' ? ' hot' : ''}" data-a="${id}">${icon(ic)}<span>${n}</span></button>`).join('');
  d.onclick = (e) => { const b = e.target.closest('[data-a]'); if (b && !b.disabled) { sfx.tap(); HOME[b.dataset.a](); } };
  updateDockState();
}
function updateDockState() {
  const p = game.s.p, d = $('dock');
  const rest = d.querySelector('[data-a=rest] span'); if (rest) rest.textContent = p.sleeping ? 'Wake' : 'Rest';
  d.querySelectorAll('[data-a]').forEach((b) => { if (b.dataset.a !== 'rest' && b.dataset.a !== 'more' && b.dataset.a !== 'talk') b.disabled = p.sleeping || game.locked; });
}

// ---- interactive training ---------------------------------------------------
const pendingUnlocks = [];
// Extra for winning a training match against a friend (approved: +6 bond, +6 happy).
const VERSUS = { winBond: 6, winHappy: 6 };
async function startTraining(kind, diff = 0, vs = null) {
  closeSheet();
  const s = game.s, p = s.p;
  if (p.sleeping) { toast('Your partner is asleep — wake them to train.'); sfx.no(); return; }
  if (p.energy < TRAIN_COST) { toast('Not enough energy — rest or wait a bit.'); sfx.no(); vs?.quit(); return; }
  if (game.locked) { vs?.quit(); return; }
  game.locked = true; updateDockState();
  Music.stop();
  let res = null;
  try { res = await runTraining(game, MINIGAMES[kind], diff, vs); } finally { game.locked = false; updateDockState(); if (game.mode === 'home') Music.play('home'); }
  if (!res) { if (vs) { vs.quit(); toast(`You left the match — ${vs.name} wins this round. No energy used.`); } else toast('Training exited — no energy used.'); return refresh(); }
  vs?.sendEnd(res.score);
  const perf = Math.max(0, Math.min(1, res.perf || 0));
  const grade = gradeFor(perf), d = DIFFS[diff];
  const r = train(s, kind, perf, { mult: grade.mult * (1 + d.bonus) });
  if (!r) return refresh();
  // personal bests + difficulty unlocks (by performance, never by level)
  s.training ||= { best: {}, level: {} };
  const bests = (s.training.best[kind] ||= {});
  const prev = bests[d.id] || 0, newBest = res.score > prev;
  if (newBest) bests[d.id] = res.score;
  let unlocked = 0;
  const lv = s.training.level[kind] || 0;
  if (perf >= 0.68 && diff === lv && lv < DIFFS.length - 1) { s.training.level[kind] = lv + 1; unlocked = lv + 1; }
  save(s); // saved immediately: rewards are applied exactly once
  const h = game.habitat; let i = 0;
  for (const k in r.gain) if (r.gain[k] > 0) setTimeout(() => floatText(`+${r.gain[k]} ${k.toUpperCase()}`, h.pet.x, h.headY() - 4, k === 'hp' ? '#5ef08a' : '#ffd23f'), i++ * 350);
  if (perf >= 0.82) { h.celebrate(); game.companion.say('trainGreat').then((t) => h.say(t)); } else { h.act('happy', 800); game.companion.say('train').then((t) => h.say(t)); }
  game.companion.remember('trained', kind);
  let versus = null;
  if (vs) { // wait for my friend's final score, then crown the winner
    if (vs.state === 'playing') openSheet('Training match', `<p style="text-align:center">Waiting for ${esc(vs.name)} to finish…</p><p style="text-align:center;font:700 28px 'Pixelify Sans',monospace">${res.score}</p>`);
    const f = await vs.final();
    const outcome = f.left || f.timeout ? 'left' : res.score > f.score ? 'win' : res.score < f.score ? 'lose' : 'tie';
    versus = { name: vs.name, me: res.score, them: f.score ?? null, outcome, rematch: vs.rematch };
    if (outcome === 'win' || outcome === 'left') { p.bond = clamp(p.bond + VERSUS.winBond, 0, 1000); p.happy = clamp(p.happy + VERSUS.winHappy, 0, 100); }
    s.stats.trainMatches = (s.stats.trainMatches || 0) + 1; if (outcome === 'win' || outcome === 'left') s.stats.trainWins = (s.stats.trainWins || 0) + 1;
    save(s); vs.done();
  }
  pendingUnlocks.push(...checkUnlocks(s)); checkAchievements(); persist();
  const flush = () => setTimeout(() => { if (!game.locked && pendingUnlocks.length) announceUnlocks(pendingUnlocks.splice(0)); }, 300);
  Sheets.trainResultSheet(game, { ...r, ...res, kind, diff, grade, best: Math.max(prev, res.score), newBest, unlocked, versus }, {
    onAgain: () => (versus ? versus.rematch(kind, diff) : startTraining(kind, diff)),
    onHome: () => closeSheet(),
    onOther: () => { if (pendingUnlocks.length) return closeSheet(); Sheets.trainSheet(game, startTraining); },
    onClose: flush,
  });
  handleLevelUps(r.ups);
}

const HOME = {
  feed() {
    Sheets.feedSheet(game, (id) => {
      if (game.s.p.hunger >= 98 && id === 'meat') { game.companion.say('full').then((t) => game.habitat.say(t)); closeSheet(); return; }
      const r = feed(game.s, id); if (!r) return;
      closeSheet(); sfx.eat(); game.habitat.feed(id);
      if (r.ups?.length) setTimeout(() => handleLevelUps(r.ups), 1200);
      else if (ITEMS[id].fx.xpBoost) toast(`Turbo Patch: double experience for the next ${game.s.p.xpBoost.n} battles!`);
      game.companion.remember('fed', ITEMS[id].n);
      setTimeout(() => game.companion.say('fed').then((t) => game.habitat.say(t)), 1500);
      afterAction();
    });
  },
  train() { Sheets.trainSheet(game, startTraining); },
  talk() {
    if (game.locked) return;
    if (!game.aiOK) { sfx.open(); return talkInClaudeSheet(game); }
    game.locked = true; Music.stop();
    openTalk(game, { onClose: () => { game.locked = false; refresh(); if (game.mode === 'home') Music.play('home'); } });
  },
  play() {
    const r = play(game.s); if (!r) { toast('Too tired to play right now.'); sfx.no(); return; }
    game.habitat.play(); sfx.ok();
    setTimeout(() => game.companion.say('play').then((t) => game.habitat.say(t)), 1200);
    handleLevelUps(r.ups); afterAction();
  },
  rest() {
    const z = toggleSleep(game.s); sfx.tap();
    game.companion.say(z ? 'sleep' : 'wake').then((t) => game.habitat.say(t));
    if (z) toast('Resting: energy recovers 4× faster.');
    persist();
  },
  battle() { Sheets.battleSheet(game, ARENA.length); },
  net() { netSheet(game); },
  more() { sfx.open(); Sheets.menuSheet(game); },
};

function onPet() {
  const r = pet(game.s); sfx.tap();
  if (!game.s.p.sleeping && !r?.small) playCry(homeForm(game.s), { delay: 0.1 });
  if (game.s.p.sleeping) { game.habitat.say('Zzz... *smiles*'); return persist(); }
  game.habitat.hearts();
  if (!r.small) { game.habitat.act('happy', 800); game.companion.say('pet').then((t) => game.habitat.say(t)); }
  afterAction();
}

function handleLevelUps(ups) {
  if (!ups?.length) return;
  setTimeout(() => {
    sfx.level(); toast(`Level up! ${game.s.p.name} reached Lv ${ups[ups.length - 1]}.`);
    game.habitat?.celebrate(); game.companion.remember('levelup', String(ups[ups.length - 1]));
  }, 900);
}
function afterAction() {
  const fresh = checkUnlocks(game.s);
  if (fresh.length) setTimeout(() => announceUnlocks(fresh), 1600);
  checkAchievements(); persist();
}
function announceUnlocks(ids) {
  sfx.evolve();
  for (const id of ids) { game.companion.remember('unlocked', id); discover(game.s, id, 'unlocked'); addFact(game.s, 'milestone', `Unlocked the ${game.formName(id)} form together`, 'game'); }
  Sheets.unlockSheet(game, ids);
}
function checkAchievements() {
  for (const a of ACHIEVEMENTS) {
    if (game.s.achievements.includes(a.id)) continue;
    if (a.test(game.s)) {
      game.s.achievements.push(a.id); game.s.bits += a.reward;
      if (a.id === 'arena_champ' && !game.s.shells.includes('gold')) game.s.shells.push('gold');
      setTimeout(() => toast(`Achievement: ${a.n} (+${a.reward} bits)`), 400);
    }
  }
}

// ---- Battle --------------------------------------------------------------
let B = null, scene = null, busy = false;
Object.defineProperty(game, 'battle', { get: () => B }); // for tests/debugging
let battleOpts = {};
function beginBattle(kind, foeSpec = null, opts = {}) {
  const s = game.s;
  if (s.p.sleeping) { toast('Your partner is asleep.'); return; }
  const foe = opts.pvp ? { formId: opts.pvp.B.e.formId, glitch: !!opts.pvp.glitch, boss: opts.pvp.B.boss } : foeSpec || (kind === 'arena' ? arenaOpponent(s.arena) : wildEncounter(s));
  if (!foe) { toast('You have cleared every arena rank!'); return; }
  closeSheet();
  battleOpts = opts;
  syncName(s, game.formName);
  B = opts.pvp ? opts.pvp.B : startBattle(s, foe, kind); Music.play('battle'); pvpPending = null;
  playCry(foe.formId, { delay: 0.5 }); playCry(B.p.formId, { delay: 1.6 });
  s.seen[foe.formId] = true; if (!foe.glitch) discover(s, foe.formId, 'battle');
  scene = new BattleScene(game, B, opts.theme || (kind === 'arena' ? 'arena' : s.habitat));
  setScene(scene);
  game.mode = 'battle'; document.body.classList.add('in-battle');
  buildHud(); battleDock('main');
  hud.msg(opts.intro || (kind === 'arena' ? `Arena rank ${foe.rank}: ${game.formName(foe.formId)} appears!` : `A wild ${game.formName(foe.formId)} appeared!`));
  if (foe.boss) setTimeout(() => hud.msg(foe.glitch ? 'A corrupted boss! There is no escape.' : 'A powerful Apex foe! Use everything you have.'), 1400);
}

const hud = {
  el: null,
  msg(t) { const m = $('dock').querySelector('.msg'); if (m) m.textContent = t; },
  view: null,
  update() {
    for (const side of B.a ? ['e', 'p', 'a'] : ['e', 'p']) {
      const f = hud.view?.[side] || B[side], h = document.querySelector('.hud.' + side); if (!h) continue;
      const st = f.status ? `<span class="st" style="background:${STATUS[f.status.id].color}">${STATUS[f.status.id].name}</span>` : '';
      h.querySelector('.nm').innerHTML = `<b><i class="hud-el" title="${ELEMENTS[B[side].el]?.name || ''}">${elIcon(B[side].el)}</i>${esc(side !== 'e' || B.pvp ? f.name : game.formName(f.formId))}${st}</b><span>${side === 'p' && f.name !== game.formName(f.formId) ? esc(game.formName(f.formId)) + ' · ' : ''}Lv ${f.level}</span>`;
      const hpPct = (f.hp / f.maxHp) * 100;
      h.querySelector('.hp i').style.width = hpPct + '%';
      h.querySelector('.hp i').style.background = hpPct > 50 ? 'var(--hp)' : hpPct > 20 ? 'var(--en)' : '#ff5a5a';
      h.querySelector('.hpn').textContent = `${f.hp}/${f.maxHp}`;
      if (side === 'p') { h.querySelector('.sp i').style.width = (f.sp / f.maxSp) * 100 + '%'; h.querySelector('.ln i').style.width = f.link + '%'; h.querySelector('.lnn').textContent = `Link ${Math.floor(f.link)}`; h.querySelector('.spn').textContent = `SP ${f.sp}`; }
    }
  },
};
function buildHud() {
  const ov = document.getElementById('overlay');
  ov.insertAdjacentHTML('beforeend', `
    <div class="hud e"><div class="nm"></div><div class="bar hp"><i></i></div><span class="hpn" style="font-size:10px;color:var(--mut)"></span></div>
    <div class="hud p"><div class="nm"></div><div class="bar hp"><i></i></div>
      <div class="sub"><span class="hpn" style="font-size:10px"></span><span></span></div>
      <div class="sub"><div><div class="bar sp"><i style="background:var(--sp)"></i></div><span class="spn" style="font-size:10px;color:var(--sp)"></span></div>
      <div><div class="bar ln"><i style="background:var(--link)"></i></div><span class="lnn" style="font-size:10px;color:var(--link)"></span></div></div></div>
    ${B.a ? '<div class="hud a"><div class="nm"></div><div class="bar hp"><i></i></div><span class="hpn" style="font-size:10px;color:var(--mut)"></span></div>' : ''}`);
  hud.update();
}

function battleDock(view) {
  const d = $('dock'); d.className = 'dock battle';
  const msg = d.querySelector('.msg')?.textContent || '';
  const p = B.p, transformed = p.formId !== p.baseForm;
  let html = `<div class="msg"></div>`;
  if (view === 'main') {
    const evo = playerEvoOptions(B, game.s);
    html += `<button class="btn hot" data-a="fight">${icon('battle')}<span>Fight</span></button>
      <button class="btn" data-a="guard">${icon('guard')}<span>Guard</span><small>+SP +Link</small></button>
      ${transformed ? `<button class="btn alt" data-a="revert">${icon('evo')}<span>Revert</span></button>`
        : `<button class="btn${evo.some((o) => o.affordable) ? ' hot' : ''}" data-a="evolve" ${evo.length ? '' : 'disabled'}>${icon('evo')}<span>Evolve</span><small>${evo.length ? 'Link ' + Math.min(...evo.map((o) => o.cost)) : 'Locked'}</small></button>`}
      <button class="btn" data-a="items" ${B.pvp ? 'disabled' : ''}>${icon('bag')}<span>Items</span>${B.pvp ? '<small>Off vs friends</small>' : ''}</button>
      ${transformed && evo.length ? `<button class="btn hot" data-a="evolve">${icon('evo')}<span>Evolve</span><small>Link ${Math.min(...evo.map((o) => o.cost))}</small></button>` : ''}
      <button class="btn" data-a="run">${icon('run')}<span>${B.kind === 'wild' ? 'Run' : 'Forfeit'}</span></button>`;
  } else if (view === 'fight') {
    html += p.moves.map((id) => { const m = getMove(id); const can = p.sp >= m.c; const ef = m.k === 'x' ? 'neutral' : effectiveness(m.el, B.e.el);
      return `<button class="btn" data-m="${id}" ${can ? '' : 'disabled'} aria-label="${esc(m.n)}, ${moveKind(m).n}, ${ELEMENTS[m.el].name}${ef === 'super' ? ', super effective' : ef === 'resist' ? ', not very effective' : ''}" style="border-bottom:3px solid ${ELEMENTS[m.el].color}"><i class="mv-el">${elIcon(m.el)}</i>${ef === 'super' ? '<em class="mv-eff super">SUPER</em>' : ef === 'resist' ? '<em class="mv-eff resist">WEAK</em>' : ''}<span${m.n.length > 17 ? ' class="long xl"' : m.n.length > 13 ? ' class="long"' : ''}>${esc(m.n)}</span><small>${kindTag(m, true)}${m.k === 'x' ? '' : ' ' + m.p} · ${m.c ? m.c + ' SP' : 'Free'}</small></button>`; }).join('')
      + `<button class="btn alt" data-a="back"><span>Back</span></button>`;
  } else if (view === 'evolve') {
    html += playerEvoOptions(B, game.s).map((o) => `<button class="btn ${o.affordable ? 'hot' : ''}" data-e="${o.id}" ${o.affordable ? '' : 'disabled'}><span>${esc(game.formName(o.id))}</span><small>${o.warp ? 'Warp · ' : ''}Link ${o.cost}</small></button>`).join('')
      + `<button class="btn alt" data-a="back"><span>Back</span></button>`;
  } else if (view === 'items') {
    const inv = Object.keys(ITEMS).filter((k) => ITEMS[k].use !== 'care' && game.s.inventory[k] > 0);
    html += (inv.length ? inv.map((k) => `<button class="btn" data-i="${k}"><span>${ITEMS[k].n}</span><small>×${game.s.inventory[k]}</small></button>`).join('') : `<button class="btn" disabled><span>No items</span></button>`)
      + `<button class="btn alt" data-a="back"><span>Back</span></button>`;
  }
  d.innerHTML = html; d.querySelector('.msg').textContent = msg;
  d.onclick = (e) => {
    if (busy) { if (e.target.closest('[data-a=pvpquit]') && battleOpts.pvp) { sfx.tap(); battleOpts.pvp.forfeit(); battleOpts.pvp.quit(); } return; }
    const b = e.target.closest('button'); if (!b || b.disabled) return; sfx.tap();
    if (b.dataset.m) return turn({ type: 'move', id: b.dataset.m });
    if (b.dataset.e) return turn({ type: 'evolve', to: b.dataset.e });
    if (b.dataset.i) return turn({ type: 'item', id: b.dataset.i });
    const a = b.dataset.a;
    if (a === 'fight' || a === 'evolve' || a === 'items') return battleDock(a);
    if (a === 'back') return battleDock('main');
    if (a === 'guard') return turn({ type: 'guard' });
    if (a === 'revert') return turn({ type: 'revert' });
    if (a === 'run') { if (B.kind === 'wild') return turn({ type: 'run' }); if (battleOpts.pvp) battleOpts.pvp.forfeit(); B.over = true; B.winner = 'e'; return endBattle(); }
  };
}

async function turn(act) {
  busy = true;
  $('dock').querySelectorAll('button').forEach((b) => (b.disabled = true));
  let ev;
  if (battleOpts.pvp) {
    hud.msg(B.p.hp <= 0 ? `${B.p.name} is out! Cheering on ${battleOpts.pvp.friendName}…` : `Waiting for ${battleOpts.pvp.friendName}…`);
    $('dock').insertAdjacentHTML('beforeend', `<button class="btn alt" data-a="pvpquit">${icon('run')}<span>${B.coop ? 'Leave battle' : 'Forfeit'}</span></button>`);
    ev = await battleOpts.pvp.turn(act);
    $('dock').querySelector('[data-a=pvpquit]')?.remove();
    if (!Array.isArray(ev)) { busy = false; return finishPvp(ev.lost ? 'lost' : ev.quit ? 'quit' : 'forfeit'); }
    hud.msg('');
  } else ev = resolveTurn(B, game.s, act);
  await scene.play(ev, hud);
  hud.view = null; hud.update();
  busy = false;
  if (pvpPending) return finishPvp(pvpPending);
  if (B.over) return endBattle();
  if (B.coop && B.p.hp <= 0) { battleDock('main'); return turn({ type: 'none' }); } // knocked out: the friend fights on
  battleDock('main');
}

// Friend battle ended from the other phone: they forfeited, or the connection dropped.
let pvpPending = null;
game.pvpInterrupt = (kind) => { if (!B || !battleOpts.pvp || B.ended) return; if (busy) { pvpPending = kind; return; } finishPvp(kind); };
function finishPvp(kind) {
  if (!B || !battleOpts.pvp || B.ended) return;
  pvpPending = null; B.over = true;
  if (kind === 'lost') { B.winner = 'run'; toast(`Lost the connection to ${battleOpts.pvp.friendName}. The battle was called off.`); }
  else if (B.coop) { B.winner = 'run'; if (kind === 'forfeit') toast(`${battleOpts.pvp.friendName} left the battle.`); }
  else if (kind === 'quit') B.winner = 'e';
  else { B.winner = 'p'; toast(`${battleOpts.pvp.friendName} forfeited!`); }
  endBattle();
}

async function endBattle() {
  const s = game.s, b = B;
  if (b.ended) return; b.ended = true;
  const pv = battleOpts.pvp || null;
  busy = true;
  // anime-style: the partner returns to its base form after the fight
  if (b.p.formId !== b.p.baseForm && b.winner === 'p') {
    const from = b.p.formId; b.formTurns[from] = (b.formTurns[from] || 0);
    await scene.playRevert({ who: 'p', from, to: b.p.baseForm }, hud);
  }
  Music.stop();
  const res = pv ? pv.settle(s, b) : settleBattle(s, b);
  // victory / defeat music plays on the results screen (its opening fanfare replaces the old jingle)
  if (b.winner !== 'run') Music.play(res.win ? 'victory' : 'defeat');
  if (res.win) { if (b.p.hp > 0) scene.setAnim('p', 'happy'); if (b.a?.hp > 0) scene.setAnim('a', 'happy'); } 
  game.companion.remember(res.win ? 'won' : 'lost', b.e.formId);
  checkAchievements(); save(s);
  busy = false;
  const back = battleOpts.onEnd ? () => { B = null; scene = null; document.body.classList.remove('in-battle'); const f = battleOpts.onEnd; battleOpts = {}; f(res, b); } : goHome;
  if (b.winner === 'run') { back(); pv?.done(); return; }
  const line = await game.companion.say(res.win ? 'win' : 'lose');
  Sheets.resultSheet(game, b, res, line, () => {
    back(); pv?.done();
    if (res.ups.length) handleLevelUps(res.ups);
    if (res.unlocked.length) setTimeout(() => announceUnlocks(res.unlocked), 900);
  });
}

// Swipe on the home screen: visit the next team member's habitat (each keeps its own care, forms and habitat).
function swapPartner(dir) {
  const s = game.s;
  if (game.mode !== 'home' || game.locked || teamSize(s) < 2 || document.getElementById('sheet')?.classList.contains('open')) return;
  const to = neighbour(s, dir);
  if (!switchPartner(s, to)) return;
  sfx.tap(); save(s);
  discover(s, s.p.species, 'partner'); playCry(homeForm(s), { delay: 0.25 });
  game.habitat = new HabitatScene(game); game.habitat.slide = { t: performance.now(), dir };
  setScene(game.habitat); homeDock(); refresh(); applyShell();
  setTimeout(() => game.companion.say('greet').then((t) => game.habitat?.say(t, 2600)), 400);
}

function goHome() {
  B = null; scene = null; document.body.classList.remove('in-battle');
  game.habitat = new HabitatScene(game);
  setScene(game.habitat);
  homeDock(); refresh(); Music.play('home');
}

// ---- Boot ----------------------------------------------------------------
async function boot() {
  initEngine($('view'), $('overlay'));
  document.addEventListener('pointerdown', unlockAudio, { once: false, passive: true });
  buildMeters();
  initFold();
  initFramepad(game, { menu: () => Sheets.menuSheet(game), status: () => Sheets.statusSheet(game) });
  $('who').onclick = () => { if (game.s && game.mode === 'home') { sfx.tap(); Sheets.statusSheet(game); } };
  $('sheet-close').onclick = () => { sfx.close(); closeSheet(); };
  $('sheet').addEventListener('click', (e) => { if (e.target.id === 'sheet') closeSheet(); });

  await initBuiltin();
  let s = load();
  if (!s && TEST_MODE) {
    // "Choose test partner" in Settings wipes the test save and asks here which Bitlink to max out
    const keep = localStorage.getItem('bitlink.test.species'); localStorage.removeItem('bitlink.test.species');
    let pick = { speciesId: getSpecies(keep) ? keep : 'paxmon', name: null };
    if (localStorage.getItem('bitlink.test.pick')) { localStorage.removeItem('bitlink.test.pick'); $('boot').classList.add('gone'); pick = await runSelect(game); }
    const sp = getSpecies(pick.speciesId);
    s = maxSave(sp.id, pick.name || sp.name, sp.base, sp.forms.map((f) => f.id), { items: Object.keys(ITEMS).filter((k) => !ITEMS[k].infinite), habitats: Object.keys(HABITATS), shells: Object.keys(SHELLS), energyMax: sp.energy?.max });
    s.p.nick = !!pick.name && pick.name !== sp.name;
    save(s);
  }
  $('boot').classList.add('gone');
  if (s?.flags?.movedToPebble) { delete s.flags.movedToPebble; save(s); setTimeout(() => toast('Your partner is now Pebble, the new Earth Bitlink. Level and stats were kept.'), 1500); }
  if (!s) {
    const { speciesId, name } = await runSelect(game);
    s = newSave(speciesId, name, getSpecies(speciesId).base);
    s.p.nick = name !== getSpecies(speciesId).name; // kept the species name = no nickname, so it follows its forms
    save(s);
  }
  startGame(s, true);
  setInterval(() => { if (!game.s) return; tick(game.s); refresh(); if (game.mode === 'home') { const f = checkUnlocks(game.s); if (f.length) announceUnlocks(f); } saveSoon(game.s); }, 5000);
  document.addEventListener('visibilitychange', () => { if (document.hidden) { save(game.s); Music.pause(true); } else { Music.pause(false); if (game.s) { tick(game.s); refresh(); } } });
  registerSW();
}

export async function startGame(s, greet) {
  const away = Date.now() - (s.lastSeen || Date.now());
  game.s = s; discover(s, s.p.species, 'partner'); setSound(s.settings.sound !== false); Music.setMusic(s.settings.music !== false); Music.setRetro(s.settings.retro !== false); applyShell(); Music.play('home');
  game.companion = new Companion(s);
  tick(s);
  await initPacks(s);
  game.habitat = new HabitatScene(game);
  setScene(game.habitat); homeDock(); refresh();
  // Shareable copy: Talk appears only when this viewer can reach Claude (their own account).
  if (!game.aiCheck) game.aiCheck = (window.claude?.use ? window.claude.use('sample').catch(() => null) : Promise.resolve(null))
    .then((smp) => { game.aiOK = !!smp; if (game.aiOK && game.mode === 'home' && !game.locked) homeDock(); });
  if (greet) {
    const long = away > 6 * 3600 * 1000;
    if (long) { s.p.bond = clamp(s.p.bond + 5, 0, 1000); s.p.happy = clamp(s.p.happy + 10, 0, 100); }
    setTimeout(() => game.companion.say(long ? 'missed' : 'greet').then((t) => { game.habitat.say(t, 3200); if (long) game.habitat.celebrate(); }), 700);
  }
  save(s);
}
game.startGame = startGame;
game.startTraining = startTraining;
game.goHome = goHome;

function registerSW() {
  if (!('serviceWorker' in navigator) || location.protocol === 'file:') return;
  try { navigator.serviceWorker.register('sw.js').catch(() => {}); } catch {}
}

boot();
