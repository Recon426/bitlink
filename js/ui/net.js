// The Net: zone map sheet and the controls shown while exploring a zone.
import { ZONES, STOPS, makeLayout, rollLoot } from '../data/zones.js';
import { zoneFoes, glitchSpec, getGlitch, glitchForm, randomEl } from '../data/glitches.js';
import { ensureGlitchArt } from '../sprites/glitch.js';
import { ITEMS } from '../data/items.js';
import * as Music from '../core/music.js';
import { ELEMENTS } from '../data/types.js';
import { AdventureScene, zoneThumb } from '../scenes/net.js';
import { setScene, banner } from '../scenes/engine.js';
import { openSheet, closeSheet, toast, esc } from './dom.js';
import { elIcon } from './icons.js';
import { sfx } from '../core/audio.js';
import { save } from '../core/store.js';
import { SPECIES } from '../data/species.js';
import { portrait } from '../sprites/provider.js';
import { LORE } from '../data/lore.js';
import { enemyPerm } from '../systems/encounters.js';
import { owns, addPartner } from '../systems/team.js';
import { discover } from '../data/creatures.js';
import { playCry } from '../core/cry.js';

// Wild Bitlinks: only the creator's own families, and none already on the team. (PLACEHOLDER odds.)
export const WILD = { room: 0.15, max: 2, join: 0.5 };
function addWilds(s, zone, layout) {
  const pool = SPECIES.filter((sp) => LORE[sp.id] && !owns(s, sp.id));
  let n = 0;
  for (const room of layout.rooms.values()) {
    if (!pool.length || n >= WILD.max || room.key === layout.start || room.key === layout.boss || Math.random() >= WILD.room) continue;
    const sp = pool.splice(Math.floor(Math.random() * pool.length), 1)[0];
    room.foes.push({ gid: sp.id, wild: true, x: 80 + Math.random() * 240, y: Math.random(), dir: -1, level: Math.max(1, zone.unlock + 1 + Math.floor(Math.random() * 3)) });
    n++;
  }
}

const $ = (id) => document.getElementById(id);
const netState = (s) => { s.net ||= { cleared: {} }; s.net.bosses ||= {}; return s.net; };

export function netSheet(game) {
  const s = game.s, lv = s.p.level, st = netState(s);
  openSheet('The Net', `
    <p style="margin:0 0 10px">Guide your partner through different corners of the internet. Each zone has a home element.</p>
    <div class="zones">${ZONES.map((z) => {
      const open = lv >= z.unlock, el = ELEMENTS[z.el], n = st.cleared[z.id] || 0;
      return `<button class="zone${open ? '' : ' locked'}" data-z="${z.id}" ${open ? '' : 'disabled'} style="--zc:${el.color}">
        <img alt="" src="${zoneThumb(z.id)}">
        <div class="zi"><b><i class="hud-el">${elIcon(z.el)}</i>${esc(z.name)}</b><span>${esc(z.site)}</span>
        <em>${open ? (n ? `Cleared ×${n} · boss defeated` : `Unexplored · enemies Lv ${z.unlock + 1}–${z.unlock + 4}, any element`) : `Unlocks at Lv ${z.unlock}`}</em></div></button>`;
    }).join('')}</div>
    <p style="margin-top:10px;opacity:.75">Corrupted data roams every zone. Touch one to battle it. Open data caches ($), check events (?), rest at rest points (+) and beat the boss behind the gate. Battles inside a zone heal fully, but losing one sends you home.</p>`,
  (b) => {
    b.onclick = (e) => { const t = e.target.closest('[data-z]'); if (!t || t.disabled) return; sfx.tap(); startRun(game, ZONES.find((z) => z.id === t.dataset.z)); };
    // show the selected zone's blurb on long cards
    b.querySelectorAll('[data-z]').forEach((el) => { el.title = ZONES.find((z) => z.id === el.dataset.z).blurb; });
  });
}

let scene = null;
const ARROW = { u: 'M12 5 L20 17 L4 17 Z', d: 'M12 19 L4 7 L20 7 Z', l: 'M5 12 L17 4 L17 20 Z', r: 'M19 12 L7 4 L7 20 Z' };
const arrow = (k) => `<svg viewBox="0 0 24 24" width="26" height="26"><path d="${ARROW[k]}" fill="currentColor"/></svg>`;
const pick = (a) => a[Math.floor(Math.random() * a.length)];
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

// Add bits/items to the save and describe them.
function give(game, { bits = 0, item = null, n = 1 }) {
  const s = game.s, parts = [];
  if (bits) { s.bits += bits; parts.push(`+${bits} bits`); }
  if (item) { s.inventory[item] = (s.inventory[item] || 0) + n; parts.push(`${ITEMS[item].n}${n > 1 ? ' ×' + n : ''}`); }
  save(s); game.refresh?.();
  return parts.join(', ');
}

// Choice events (PLACEHOLDER content). run() returns { msg, loot?, fight? }.
const EVENTS = [
  { text: 'A pop-up window flashes: CONGRATULATIONS, CLAIM YOUR PRIZE!', opts: [['open', 'Claim it'], ['close', 'Close it']],
    run: (id) => id === 'close' ? { msg: 'Smart. The pop-up fizzles away and leaves a few bits behind.', loot: { bits: 6 } }
      : Math.random() < 0.5 ? { msg: 'It was a real prize, somehow!', loot: { rare: true } } : { msg: 'It was a trap! Corrupted data bursts out of the window!', fight: true } },
  { text: 'A lost data packet is stuck in a loop, bumping into the same wall.', opts: [['help', 'Help it'], ['leave', 'Leave it']],
    run: (id, game) => { if (id === 'leave') return { msg: 'You leave it to its loop.' }; game.s.p.bond = clamp(game.s.p.bond + 6, 0, 1000); game.s.p.happy = clamp(game.s.p.happy + 6, 0, 100); return { msg: 'Your partner nudges it free. It leaves a thank-you snack. (+Bond, +Happy)', loot: { item: 'cookie' } }; } },
  { text: 'A mysterious download sits here: FREE_POWER.exe', opts: [['run', 'Run it'], ['delete', 'Delete it']],
    run: (id) => id === 'delete' ? { msg: 'Deleted. Probably for the best.' } : Math.random() < 0.55 ? { msg: 'Surprisingly, it was real power!', loot: { item: 'overclock' } } : { msg: 'Malware! It assembles into an enemy!', fight: true } },
  { text: 'A corrupted save file glitches on the ground. It might be repairable.', opts: [['fix', 'Repair it (10 energy)'], ['leave', 'Leave it']],
    run: (id, game) => { if (id === 'leave') return { msg: 'You walk on.' }; if (game.s.p.energy < 10) return { msg: 'Your partner is too tired to repair it.' }; game.s.p.energy -= 10; return { msg: 'Your partner patches it up. Something useful was saved inside!', loot: { rare: true } }; } },
  { text: 'A broken link hangs in the air, sparking. Something shiny is caught in it.', opts: [['grab', 'Reach for it'], ['leave', 'Leave it']],
    run: (id) => id === 'leave' ? { msg: 'You leave the sparking link alone.' } : Math.random() < 0.65 ? { msg: 'Got it!', loot: { common: true } } : { msg: 'Zap! The link was guarded!', fight: true } },
];

function startRun(game, zone) {
  if (game.s.p.sleeping) { toast('Your partner is asleep — wake them first.'); sfx.no(); return; }
  closeSheet();
  game.mode = 'net';
  const foes = zoneFoes(zone);
  const bossEl = randomEl();
  ensureGlitchArt(glitchForm(foes.boss, bossEl));
  const layout = makeLayout(foes.normal.map((g) => g.id));
  for (const room of layout.rooms.values()) for (const f of room.foes) { f.el = randomEl(); f.gid = ensureGlitchArt(glitchForm(getGlitch(f.gid), f.el)); }
  addWilds(game.s, zone, layout);
  const msgDefault = `Exploring ${zone.name}. Hold the screen or use the arrows to walk.`;
  let gateNear = false;
  scene = new AdventureScene(game, zone, layout, {
    onRoom(room, boss) { setMsg(boss ? 'You sense something powerful in this area…' : msgDefault); },
    onStop: (stop) => handleStop(stop),
    onNear(n) { gateNear = n === 'gate'; setAction(gateNear); if (gateNear) setMsg(`The boss gate. ${foes.boss.name} (${ELEMENTS[bossEl].name}) waits inside.`); },
    onEncounter: (foe) => fight(foe, false),
  });
  setScene(scene);
  banner(zone.name, zone.site);
  setTimeout(() => scene?.say(zone.blurb, 3200), 1800);
  padDock();

  function handleStop(stop) {
    sfx.tap();
    if (stop.kind === 'cache') { const got = give(game, rollLoot(zone)); sfx.ok?.(); setMsg(`Data cache opened: ${got}.`); toast(`Found: ${got}`); return; }
    if (stop.kind === 'rest') { const p = game.s.p; p.energy = clamp(p.energy + 30, 0, p.maxEnergy); p.happy = clamp(p.happy + 5, 0, 100); save(game.s); game.refresh?.(); sfx.heal?.(); setMsg('Your partner takes a breather. +30 energy.'); return; }
    if (stop.kind === 'event') {
      const ev = pick(EVENTS);
      scene.paused = true;
      choiceDock(ev.text, ev.opts, (id) => {
        const r = ev.run(id, game);
        let got = '';
        if (r.loot) { const l = r.loot.rare ? { bits: 10, item: pick(['firewall', 'overclock', 'link_chip', 'restore_point', 'turbo_patch', 'exp_shard']) } : r.loot.common ? rollLoot(zone, Math.random, 0) : r.loot; got = give(game, l); }
        save(game.s); game.refresh?.();
        if (r.fight) { setMsg(r.msg); setTimeout(() => { const el = randomEl(); fight({ gid: ensureGlitchArt(glitchForm(pick(foes.normal), el)), el, ambush: true }, false); }, 900); return; }
        scene.paused = false; padDock(); setMsg(r.msg + (got ? ` Got: ${got}.` : ''));
      });
    }
  }

  function fight(foe, boss) {
    if (foe?.wild) {
      const spec = { formId: foe.gid, level: foe.level, perm: enemyPerm(foe.gid, foe.level, 1.05), ai: 0.55 };
      game.startBattle('wild', spec, { theme: 'net:' + zone.id, intro: `A wild ${game.formName(foe.gid)} appeared in ${zone.name}!`, onEnd: (res, b) => afterWild(b, foe) });
      return;
    }
    const g = boss ? foes.boss : getGlitch(foe.gid);
    const el = boss ? bossEl : foe.el, spec = glitchSpec(g, zone, el);
    ensureGlitchArt(spec.formId);
    game.startBattle('wild', spec, { theme: 'net:' + zone.id, intro: boss ? `${g.name} (${ELEMENTS[el].name}) emerges from the gate!` : `Corrupted data! A ${ELEMENTS[el].name} ${g.name} attacks!`,
      onEnd: (res, b) => afterBattle(res, b, foe, boss, g) });
  }
  function afterBattle(res, b, foe, boss, g) {
    if (b.winner === 'e') { leave(game); setTimeout(() => toast(`${game.s.p.name} was knocked out of ${zone.name}. Rest up and try again!`), 300); return; }
    game.mode = 'net'; setScene(scene); padDock(); Music.play('home');
    if (b.winner === 'run') { if (!foe.ambush) scene.resolveFoe(foe, 'run'); else scene.paused = false; setMsg('You got away!'); return; }
    if (boss) return bossCleared(g);
    if (!foe.ambush) scene.resolveFoe(foe, 'win'); else scene.paused = false;
    if (Math.random() < 0.35) { const l = rollLoot(zone, Math.random, 0.12); const got = give(game, { item: l.item || 'cookie' }); setMsg(`The ${g.name} dropped something: ${got}!`); }
    else setMsg(`The ${g.name} was deleted.`);
  }
  function afterWild(b, foe) {
    if (b.winner === 'e') { leave(game); setTimeout(() => toast(`${game.s.p.name} was knocked out of ${zone.name}. Rest up and try again!`), 300); return; }
    game.mode = 'net'; setScene(scene); padDock(); Music.play('home');
    if (b.winner === 'run') { scene.resolveFoe(foe, 'run'); setMsg('You got away!'); return; }
    scene.resolveFoe(foe, 'win');
    const name = game.formName(foe.gid);
    if (owns(game.s, foe.gid) || Math.random() >= WILD.join) { setMsg(`The wild ${name} ran off into the data stream.`); return; }
    addPartner(game.s, foe.gid, name, foe.level); discover(game.s, foe.gid, 'partner'); save(game.s); sfx.ok?.(); playCry(foe.gid, { delay: 0.4 });
    scene.paused = true;
    openSheet(`${name} joined you!`, `<div style="text-align:center"><span data-portrait="${foe.gid}" data-size="160"></span>
      <p>After the battle, the wild ${esc(name)} decided to follow ${esc(game.s.p.name)} home. It has its own habitat now: <b>swipe left or right on the home screen</b> to visit and raise it.</p>
      <button class="cta" data-a="ok">Keep exploring</button></div>`,
      (body) => { body.querySelectorAll('[data-portrait]').forEach((n) => n.replaceWith(portrait(n.dataset.portrait, +n.dataset.size))); body.querySelector('[data-a=ok]').onclick = () => closeSheet(); },
      () => { scene.paused = false; padDock(); setMsg(`${name} will be waiting at home.`); });
  }
  function bossCleared(g) {
    const st = netState(game.s), first = !st.bosses[zone.id];
    st.cleared[zone.id] = (st.cleared[zone.id] || 0) + 1; st.bosses[zone.id] = true;
    const rewards = [give(game, { bits: 60 + zone.unlock * 8 + (first ? 100 : 0) }), give(game, { item: 'restore_point' }), give(game, { item: pick(['firewall', 'overclock', 'link_chip']) }), give(game, { item: first ? 'turbo_patch' : 'exp_shard' })];
    save(game.s); sfx.ok?.();
    scene.paused = true;
    openSheet(`${zone.name} cleared!`, `<p>${esc(g.name)} was deleted and ${esc(zone.name)} is safe again${first ? ' — first clear bonus!' : '.'}</p>
      <div class="section">Rewards</div><p>${rewards.map(esc).join('<br>')}</p><button class="cta" data-a="ok">Head home</button>`,
      (body) => { body.querySelector('[data-a=ok]').onclick = () => closeSheet(); }, () => leave(game));
  }

  function padDock() {
    const d = $('dock'); d.className = 'dock pad';
    d.innerHTML = `<div class="msg"></div>
      <button class="btn alt" data-a="leave"><span>Leave</span></button>
      <button class="btn" data-k="u" aria-label="Up">${arrow('u')}</button>
      <button class="btn" data-a="map"><span>Map</span></button>
      <button class="btn" data-k="l" aria-label="Left">${arrow('l')}</button>
      <button class="btn" data-k="d" aria-label="Down">${arrow('d')}</button>
      <button class="btn" data-k="r" aria-label="Right">${arrow('r')}</button>`;
    setMsg(msgDefault); if (gateNear) setAction(true);
    const release = () => { if (scene) scene.keys = {}; d.querySelectorAll('[data-k]').forEach((b) => b.classList.remove('down')); };
    d.onpointerdown = (e) => { const b = e.target.closest('[data-k]'); if (!b || !scene) return; e.preventDefault(); scene.keys[b.dataset.k] = true; b.classList.add('down'); };
    d.onpointerup = d.onpointercancel = d.onpointerleave = release;
    d.oncontextmenu = (e) => e.preventDefault();
    d.onclick = (e) => {
      const b = e.target.closest('[data-a]'); if (!b) return; sfx.tap();
      const a = b.dataset.a;
      if (a === 'leave') return leave(game);
      if (a === 'map') { scene.bigMap = !scene.bigMap; return; }
      if (a === 'boss') { scene.paused = true; return fight(null, true); }
    };
  }
  function choiceDock(msg, opts, cb) {
    const d = $('dock'); d.className = 'dock battle'; d.onpointerdown = null;
    d.innerHTML = `<div class="msg"></div>` + opts.map(([id, n], i) => `<button class="btn${i ? '' : ' hot'}" data-c="${id}"><span>${esc(n)}</span></button>`).join('');
    setMsg(msg);
    d.onclick = (e) => { const b = e.target.closest('[data-c]'); if (!b) return; sfx.tap(); cb(b.dataset.c); };
  }
  function setMsg(t) { const m = $('dock').querySelector('.msg'); if (m) m.textContent = t; }
  function setAction(on) {
    const b = $('dock').querySelector('[data-a=map],[data-a=boss]'); if (!b) return;
    b.dataset.a = on ? 'boss' : 'map'; b.classList.toggle('hot', on); b.querySelector('span').textContent = on ? 'Fight boss' : 'Map';
    if (!on) setMsg(msgDefault);
  }
}

function leave(game) {
  const d = $('dock'); d.onpointerdown = d.onpointerup = d.onpointercancel = d.onpointerleave = d.oncontextmenu = null;
  scene = null; game.goHome();
}
