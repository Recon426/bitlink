// Bottom-sheet screens.
import { openSheet, closeSheet, toast, esc } from './dom.js';
import { icon, elIcon } from './icons.js';
import { portrait } from '../sprites/provider.js';
import { ITEMS, SHOP, HABITATS, SHELLS, ACHIEVEMENTS } from '../data/items.js';
import { SPECIES, getSpecies, getFormEntry, STAGE_NAMES, formMoves } from '../data/species.js';
import { TRAININGS, TRAIN_COST, DIFFS, homeForm, STAGE_REGEN, bondXpBonus, syncName, lineNames } from '../systems/care.js';
import { playEvoCutscene } from './evoscene.js';
import { playCry } from '../core/cry.js';
import { requirements, masteryLevel, MASTERY_STEPS, STAT_LABEL, evoCost, drainPerTurn } from '../systems/evolution.js';
import { ELEMENTS, ELEMENT_IDS, TYPE_CHART, COMBAT, matchups, effectiveness } from '../data/types.js';
import { getMove, kindTag } from '../data/moves.js';
import { exportCode, importCode, wipe, save, maxPartner } from '../core/store.js';
import { setSound, sfx, testSound } from '../core/audio.js';
import { setMusic, setRetro } from '../core/music.js';
import { ARENA } from '../systems/encounters.js';
import { packsSheet } from './packs.js';
import { FRAMES } from '../data/frames.js';
import { openLinkDex } from './linkdex.js';
import { friendsSheet } from './friends.js';

const ITEM_ICON = { meat: 'feed', berry: 'heart', feast: 'star', tonic: 'bolt', disk: 'guard', sp_drink: 'bolt', link_chip: 'link', cleanse: 'smile', cookie: 'feed', firewall: 'guard', overclock: 'evo', restore_point: 'heart', exp_shard: 'star', turbo_patch: 'bolt' };
const tag = (txt, col) => `<span class="tag" style="background:${col}">${esc(txt)}</span>`;
const putPortraits = (body) => body.querySelectorAll('[data-portrait]').forEach((n) => { const c = portrait(n.dataset.portrait, +(n.dataset.size || 64)); n.replaceWith(c); });

export function feedSheet(game, onPick) {
  const s = game.s, list = Object.keys(ITEMS).filter((k) => ITEMS[k].use !== 'battle');
  openSheet('Feed', `<p>Feeding is never required — it just makes training and moods better.</p><div class="grid2">${list.map((k) => {
    const it = ITEMS[k], n = it.infinite ? '∞' : s.inventory[k] || 0;
    return `<button class="tile" data-k="${k}" ${n === 0 ? 'disabled' : ''}><div class="ic">${icon(ITEM_ICON[k], 'var(--acc)')}</div><div><b>${it.n}</b><span>${it.desc}</span></div><div class="n">${n}</div></button>`;
  }).join('')}</div>`, (b) => b.onclick = (e) => { const t = e.target.closest('[data-k]'); if (t && !t.disabled) onPick(t.dataset.k); });
}

const TRAIN_ICON = { strength: 'train', defense: 'guard', endurance: 'heart', agility: 'run', intellect: 'book' };
const bestOf = (s, k) => Math.max(0, ...Object.values(s.training?.best?.[k] || {}));
export function trainSheet(game, onPick) {
  const p = game.s.p, s = game.s;
  const fed = p.hunger >= 50, happy = p.happy >= 70, low = p.energy < TRAIN_COST || p.sleeping;
  openSheet('Training', `<p>Pick a training game. Each session costs ${TRAIN_COST} energy and permanently raises a stat.${fed ? ' Well fed: +15%.' : ''}${happy ? ' Happy: +10%.' : ''}${p.boost ? ` Feast boost: ${p.boost} left.` : ''}${p.sleeping ? ' <b>Wake your partner first.</b>' : ''}</p>
    <div class="grid2">${Object.entries(TRAININGS).map(([k, t]) => `<button class="tile" data-k="${k}" ${low ? 'disabled' : ''}><div class="ic">${icon(TRAIN_ICON[k], 'var(--acc)')}</div><div><b>${t.game}</b><span>${t.n} · ${t.tip} ${k === 'endurance' ? p.stats.hp : p.stats[t.stat]}${bestOf(s, k) ? ` · best ${bestOf(s, k)}` : ''}</span></div></button>`).join('')}</div>
    <p style="margin-top:12px">Energy ${Math.floor(p.energy)}/${p.maxEnergy}. Energy refills over time (4× faster while resting).</p>`,
  (b) => b.onclick = (e) => { const t = e.target.closest('[data-k]'); if (t && !t.disabled) diffSheet(game, t.dataset.k, onPick); });
}

// Difficulty: Advanced unlocks after an A or better on Beginner; Expert after an A or better on Advanced.
export function diffSheet(game, kind, onPick) {
  const s = game.s, t = TRAININGS[kind], lv = s.training?.level?.[kind] || 0, best = s.training?.best?.[kind] || {};
  openSheet(t.game, `<p>${esc(t.how)}</p><p>Trains <b>${t.n}</b> (${t.tip}).</p>
    <div class="grid1">${DIFFS.map((d, i) => `<button class="tile" data-d="${i}" ${i > lv ? 'disabled' : ''}><div class="ic">${icon(i > lv ? 'guard' : 'star', i > lv ? 'var(--mut)' : 'var(--acc)')}</div><div><b>${d.n}${d.bonus ? ` · +${Math.round(d.bonus * 100)}% rewards` : ''}</b><span>${i > lv ? `Locked — get grade A or better on ${DIFFS[i - 1].n}` : best[d.id] ? `Best ${best[d.id]}` : 'No record yet'}</span></div></button>`).join('')}</div>
    <button class="cta ghost" data-a="back" style="margin-top:10px">Back</button>`,
  (b) => b.onclick = (e) => {
    if (e.target.closest('[data-a=back]')) return trainSheet(game, onPick);
    const d = e.target.closest('[data-d]'); if (d && !d.disabled) onPick(kind, +d.dataset.d);
  });
}

export function trainResultSheet(game, r, { onAgain, onHome, onOther, onClose }) {
  const t = TRAININGS[r.kind], st = t.stat;
  const row = (l, v) => `<div class="tr-row"><span>${l}</span><b>${v}</b></div>`;
  const statName = STAT_LABEL[st] || st.toUpperCase();
  const lines = [
    row('Training', `${esc(t.game)} · ${esc(DIFFS[r.diff].n)}`),
    row('Score', `${r.score}${r.newBest ? ' <em class="tr-new">NEW BEST!</em>' : ''}`),
    row('Personal best', r.best),
    ...(r.lines || []).map(([l, v]) => row(esc(l), esc(v))),
    row(statName, `${r.before[st]} → ${r.after[st]} <em class="tr-up">+${r.after[st] - r.before[st]}</em>`),
    ...(t.also && r.after[t.also] > r.before[t.also] ? [row(STAT_LABEL[t.also] || t.also.toUpperCase(), `${r.before[t.also]} → ${r.after[t.also]} <em class="tr-up">+${r.after[t.also] - r.before[t.also]}</em>`)] : []),
    ...(r.after.maxEnergy > r.before.maxEnergy ? [row('Max energy', `${r.before.maxEnergy} → ${r.after.maxEnergy}`)] : []),
    row('Fullness bonus', r.fed ? '+15%' : '—'),
    row('Happiness bonus', r.happy ? '+10%' : '—'),
    ...(DIFFS[r.diff].bonus ? [row('Difficulty bonus', `+${Math.round(DIFFS[r.diff].bonus * 100)}%`)] : []),
    row('XP', `+${r.xp}`), row('Bond', `+${r.bond}`),
    row('Energy left', `${Math.floor(r.energy)}/${game.s.p.maxEnergy}`),
  ];
  const v = r.versus;
  const vsHtml = v ? `<div class="vs-res ${v.outcome === 'lose' ? 'lose' : v.outcome === 'tie' ? '' : 'win'}"><b>${v.outcome === 'win' ? 'You win!' : v.outcome === 'lose' ? `${esc(v.name)} wins!` : v.outcome === 'tie' ? "It's a tie!" : 'You win!'}</b>
    <span>${v.outcome === 'left' ? `${esc(v.name)} didn't finish the match.` : `You ${v.me} · ${esc(v.name)} ${v.them}`}${v.outcome === 'win' || v.outcome === 'left' ? ' · winner bonus: +Bond +Happy' : ''}</span></div>` : '';
  openSheet(v ? 'Training match' : 'Training results', `${vsHtml}<div class="tr-grade g-${r.grade.id}"><small>GRADE</small><b>${r.grade.id}</b><span>×${r.grade.mult.toFixed(2)} gains</span></div>
    ${r.unlocked ? `<p class="tr-unlock">${esc(DIFFS[r.unlocked].n)} difficulty unlocked!</p>` : ''}
    <div class="tr-list">${lines.join('')}</div>
    <div class="grid1" style="margin-top:12px"><button class="cta" data-a="again" ${game.s.p.energy < TRAIN_COST ? 'disabled' : ''}>${v ? 'Rematch' : 'Train again'}</button>
    <div class="grid2"><button class="cta ghost" data-a="other">Another training</button><button class="cta ghost" data-a="home">Habitat</button></div></div>`,
  (b) => b.onclick = (e) => { const a = e.target.closest('[data-a]')?.dataset.a; if (a === 'again') onAgain(); if (a === 'home') onHome(); if (a === 'other') onOther(); }, onClose);
}

export function battleSheet(game) {
  const s = game.s, rank = s.arena;
  const next = ARENA[rank];
  openSheet('Battle', `<div class="grid2">
    <button class="tile" data-k="wild"><div class="ic">${icon('battle', 'var(--acc)')}</div><div><b>Wild encounter</b><span>Random foe near your level</span></div></button>
    <button class="tile" data-k="arena" ${next ? '' : 'disabled'}><div class="ic">${icon('trophy', 'var(--acc)')}</div><div><b>Arena rank ${Math.min(rank + 1, ARENA.length)}</b><span>${next ? `Lv ${next.level} ${esc(game.formName(next.formId))}${next.evoTo ? ' · evolves' : ''}` : 'All cleared!'}</span></div></button>
    </div>
    <div class="section">Arena ladder</div>
    <div class="grid3">${ARENA.map((a, i) => `<div class="form ${i < rank ? 'on' : ''} ${i > rank ? 'locked' : ''}"><span data-portrait="${a.formId}" data-size="56"></span><b>${i + 1}</b><span>Lv ${a.level}</span></div>`).join('')}</div>
    <p style="margin-top:10px">HP fully recovers after every battle. Losing never costs anything but time.</p>`,
  (b) => { putPortraits(b); b.onclick = (e) => { const t = e.target.closest('[data-k]'); if (t && !t.disabled) game.startBattle(t.dataset.k); }; });
}

export function statusSheet(game) {
  const s = game.s, p = s.p, sp = getSpecies(p.species);
  const st = p.stats, cap = Math.max(60, ...Object.values({ atk: st.atk, spa: st.spa, def: st.def, spd: st.spd }));
  const bar = (k, v, max, col) => `<div class="stat"><span>${k}</span><div class="bar"><i style="width:${Math.min(100, (v / max) * 100)}%;background:${col}"></i></div><b>${Math.floor(v)}</b></div>`;
  openSheet(p.name, `
    <div class="row" style="gap:14px"><span data-portrait="${homeForm(s)}" data-size="96"></span>
      <div><div class="row">${tag(ELEMENTS[sp.el].name, ELEMENTS[sp.el].color)}${tag(sp.personality, '#c99bff')}</div>
      <p style="margin:6px 0 0">${esc(game.formName(homeForm(s)))} · ${STAGE_NAMES[getFormEntry(homeForm(s)).form.stage]} · Level ${p.level}<br>${esc(sp.blurb)}</p></div></div>
    <div class="section">Form</div>
    <p>Energy recovers at ${Math.round((STAGE_REGEN[getFormEntry(homeForm(s)).form.stage] || 1) * 100)}% speed in this form. Bond gives +${bondXpBonus(p.bond)}% experience.</p>
    <button class="cta" data-a="form">${s.unlocked.length > 1 ? 'Evolve / change form' : 'Evolve (no forms unlocked yet)'}</button>
    <div class="section">Permanent stats</div>
    ${bar('Health', st.hp, Math.max(200, st.hp), 'var(--hp)')}${bar('Attack', st.atk, cap, '#ff8a4a')}${bar('Sp. Attack', st.spa, cap, '#c99bff')}${bar('Defense', st.def, cap, '#4fc3ff')}${bar('Speed', st.spd, cap, '#7cf0c0')}
    <div class="section">Condition</div>
    ${bar('Energy', p.energy, p.maxEnergy, 'var(--en)')}${bar('Fullness', p.hunger, 100, 'var(--hun)')}${bar('Happiness', p.happy, 100, 'var(--hap)')}${bar('Bond', p.bond, 1000, 'var(--bond)')}${bar('Link energy', p.link, 100, 'var(--link)')}
    <div class="section">Record</div>
    <p>${s.stats.wins} wins · ${s.stats.battles} battles · ${s.stats.trainings} trainings · arena rank ${s.arena}/10</p>
    <div class="grid2" style="margin-top:10px"><button class="cta" data-a="tree">Link evolution tree</button><button class="cta ghost" data-a="rename">Rename</button></div>
    <button class="cta ghost" data-a="cry" style="margin-top:8px">Hear ${esc(p.name)}'s cry</button>`,
  (b) => {
    putPortraits(b);
    b.onclick = (e) => {
      const a = e.target.closest('[data-a]')?.dataset.a;
      if (a === 'tree') treeSheet(game);
      if (a === 'rename') renameSheet(game);
      if (a === 'form') formSheet(game);
      if (a === 'cry') playCry(homeForm(game.s));
    };
  });
}

function renameSheet(game) {
  const s = game.s, formNm = game.formName(homeForm(s));
  openSheet('Rename', `<p>Give your partner a nickname. Leave it blank to use the name of their current form (${esc(formNm)}).</p><input id="nm" type="text" maxlength="14" value="${s.p.nick ? esc(s.p.name) : ''}" placeholder="${esc(formNm)}" aria-label="Nickname"><div style="height:10px"></div><button class="cta" data-a="ok">Save</button>`, (b) => {
    b.querySelector('[data-a=ok]').onclick = () => {
      const v = b.querySelector('#nm').value.trim();
      s.p.nick = !!v && !lineNames(s.p.species).includes(v); // typing a form name of its own line counts as no nickname
      if (s.p.nick) s.p.name = v; syncName(s, game.formName); game.persist(); closeSheet();
    };
  });
}

export function treeSheet(game, focus) {
  const s = game.s, sp = getSpecies(s.p.species);
  const tiers = [2, 3, 4].map((stg) => sp.forms.filter((f) => f.stage === stg));
  const card = (id) => {
    const { form } = getFormEntry(id), on = s.unlocked.includes(id), m = masteryLevel(s, id);
    return `<button class="form ${on ? 'on' : 'locked'}" data-f="${id}"><span data-portrait="${on || s.seen[id] ? id : id}" data-size="72"></span><b>${on ? esc(game.formName(id)) : '???'}</b><span>${STAGE_NAMES[form.stage]} · ${form.branch}</span>
      <div class="pips">${[1, 2, 3, 4, 5].map((i) => `<i class="${i <= m ? 'f' : ''}"></i>`).join('')}</div></button>`;
  };
  openSheet('Link evolution', `<p>Unlocked forms are temporary transformations used in battle. ${esc(s.p.name)} always returns to ${esc(game.formName(sp.id))}. Tap a form for details.</p>
    <div class="tree"><div class="tier">${card(sp.id).replace('locked', 'on')}</div>${tiers.map((t) => `<div class="tier">${t.map((f) => card(f.id)).join('')}</div>`).join('')}</div>
    <div id="fd"></div>`, (b) => {
    putPortraits(b);
    const show = (id) => {
      const { form } = getFormEntry(id), on = s.unlocked.includes(id), m = masteryLevel(s, id);
      const req = form.stage > 1 ? requirements(s, id) : [];
      const moves = form.stage > 1 ? form.moves : sp.moves;
      b.querySelector('#fd').innerHTML = `<div class="section">${on ? esc(game.formName(id)) : 'Locked form'} · ${STAGE_NAMES[form.stage]}</div>
        ${form.stage > 1 ? `<p>Stat boost: ${Object.entries(form.mult).map(([k, v]) => `${k.toUpperCase()} ×${v.toFixed(2)}`).join(' · ')}<br>
        Cost from base: ${evoCost(s, sp.id, id)} Link · drain ${drainPerTurn(s, id)}/turn · mastery ${m}/5 (${s.mastery[id] || 0}/${MASTERY_STEPS[Math.min(5, m + 1)]} pts)</p>` : '<p>Permanent base form.</p>'}
        <div class="mv-list">${moves.map((mid) => { const m = getMove(mid); return `<div>${kindTag(m)}<b>${esc(m.n)}</b><small>${m.k === 'x' ? '' : 'Power ' + m.p + ' · '}${m.c ? m.c + ' SP' : 'Free'}</small></div>`; }).join('')}</div>
        ${req.length ? `<div class="req">${req.map((r) => `<span>${esc(r.label)}</span><span class="${r.ok ? 'ok' : 'no'}">${r.need !== undefined ? `${r.have}/${r.need}` : r.ok ? 'Done' : 'Needed'}</span>`).join('')}</div>` : ''}
        ${form.stage > 1 ? '<p>Mastery lowers cost and drain, adds +3% stats per level, and at level 2 lets you warp straight to this form.</p>' : ''}`;
      b.querySelector('#fd').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    };
    b.onclick = (e) => { const f = e.target.closest('[data-f]'); if (f) { sfx.tap(); show(f.dataset.f); } };
    if (focus) show(focus);
  });
}

// Home evolution: pick any unlocked form; the partner stays in it (higher forms recover energy slower).
export function formSheet(game) {
  const s = game.s, sp = getSpecies(s.p.species), cur = homeForm(s);
  const forms = [{ id: sp.id, stage: 1 }, ...sp.forms].filter((f) => s.unlocked.includes(f.id)).sort((a, b) => a.stage - b.stage);
  openSheet('Evolve', `<p>${esc(s.p.name)} can stay in any unlocked form. Battles start in that form. Higher forms are stronger, but energy recovers more slowly.</p>
    <div class="grid2">${forms.map((f) => `<button class="tile" data-f="${f.id}" ${f.id === cur ? 'disabled style="opacity:1;outline:2px solid var(--acc)"' : ''}><span data-portrait="${f.id}" data-size="48"></span><div><b>${esc(game.formName(f.id))}</b><span>${STAGE_NAMES[f.stage]} · energy ${Math.round((STAGE_REGEN[f.stage] || 1) * 100)}%${f.id === cur ? ' · current' : ''}</span></div></button>`).join('')}</div>
    ${forms.length < 2 ? '<p>No other forms unlocked yet. Train, battle and bond to unlock them (see the evolution tree).</p>' : ''}`,
  (b) => { putPortraits(b); b.onclick = (e) => { const t = e.target.closest('[data-f]'); if (t && !t.disabled) { sfx.tap(); changeForm(game, t.dataset.f); } }; });
}
export async function changeForm(game, to) {
  const s = game.s, from = homeForm(s);
  if (to === from) return closeSheet();
  if (s.p.sleeping) { toast('Your partner is asleep — wake them first.'); sfx.no(); return; }
  if (game.mode !== 'home' || game.locked) { toast('Change form from the home screen.'); return; }
  closeSheet();
  const up = getFormEntry(to).form.stage > getFormEntry(from).form.stage;
  const was = s.p.name;
  s.p.form = to === s.p.species ? null : to; syncName(s, game.formName); save(s);
  if (up) { game.locked = true; try { await playEvoCutscene(game, { from, to, name: was }); } finally { game.locked = false; } }
  game.persist();
  game.habitat?.celebrate();
  toast(up ? `${was} evolved into ${game.formName(to)}! Energy now recovers at ${Math.round((STAGE_REGEN[getFormEntry(to).form.stage] || 1) * 100)}% speed.` : `${was} changed back to ${game.formName(to)}.`);
}

export function unlockSheet(game, ids) {
  openSheet('New power!', `<div style="text-align:center">${ids.map((id) => `<div><span data-portrait="${id}" data-size="128"></span><h2 style="margin:4px 0">${esc(game.formName(id))}</h2><p>${STAGE_NAMES[getFormEntry(id).form.stage]} form unlocked. ${esc(game.s.p.name)} can Link Evolve into it during battle, or evolve now and stay in this form.</p></div>`).join('')}
    <div class="grid2"><button class="cta" data-a="evo">Evolve now</button><button class="cta ghost" data-a="tree">Evolution tree</button></div></div>`, (b) => {
    putPortraits(b);
    b.querySelector('[data-a=tree]').onclick = () => treeSheet(game, ids[0]);
    b.querySelector('[data-a=evo]').onclick = () => changeForm(game, ids[ids.length - 1]);
    game.habitat?.celebrate();
    game.companion.say('unlock').then((t) => game.habitat?.say(t));
  });
}

export function resultSheet(game, b, res, line, done) {
  const s = game.s;
  openSheet(res.win ? 'Victory!' : 'Defeated', `
    <div class="row" style="gap:12px"><span data-portrait="${homeForm(s)}" data-size="80"></span><p style="margin:0">“${esc(line)}”</p></div>
    <div class="grid2" style="margin:12px 0">
      <div class="tile"><div class="ic">${icon('star', 'var(--acc)')}</div><div><b>+${res.xp} XP</b><span>Level ${s.p.level}${res.bossXp ? ` · boss bonus +${res.bossXp}` : ''}${res.turbo !== undefined ? ` · Turbo ×2 (${res.turbo} left)` : ''}</span></div></div>
      ${res.friend ? `<div class="tile"><div class="ic">${icon('heart', 'var(--acc)')}</div><div><b>Friendly battle</b><span>vs ${esc(res.friend)} · bond up</span></div></div>`
        : `<div class="tile"><div class="ic">${icon('shop', 'var(--acc)')}</div><div><b>+${res.bits} bits</b><span>${s.bits} total</span></div></div>`}
    </div>
    ${res.arena ? `<p>Arena rank ${res.arena} cleared! Bonus bits awarded.</p>` : ''}
    ${res.mastery.map((f) => `<p>Mastery up: ${esc(game.formName(f))} is now level ${masteryLevel(s, f)}.</p>`).join('')}
    ${!res.win && !res.friend ? '<p>No penalty. Train a little and try again — Guard to build Link energy for an evolution.</p>' : ''}
    <button class="cta" data-a="ok">Continue</button>`, (body) => {
    putPortraits(body);
    body.querySelector('[data-a=ok]').onclick = () => closeSheet();
  }, done);
}

export function menuSheet(game) {
  const T = [['friends', 'Play with friends', 'heart'], ['status', 'Partner', 'smile'], ['form', 'Evolve', 'evo'], ['tree', 'Evolution tree', 'evo'], ['dex', 'LinkDex', 'book'], ['elements', 'Element chart', 'el_zap'], ['shop', 'Shop', 'shop'], ['habitat', 'Habitats', 'home'], ['shell', 'Device shells', 'star'], ['frame', 'Device frames', 'sprite'], ['ach', 'Achievements', 'trophy'], ['packs', 'Sprite packs', 'sprite'], ['settings', 'Settings & backup', 'gear']];
  openSheet('Menu', `<div class="grid2">${T.map(([k, n, ic]) => `<button class="tile" data-k="${k}"><div class="ic">${icon(ic, 'var(--acc)')}</div><div><b>${n}</b></div></button>`).join('')}</div>`, (b) => b.onclick = (e) => {
    const k = e.target.closest('[data-k]')?.dataset.k; if (!k) return; sfx.tap();
    ({ friends: friendsSheet, status: statusSheet, form: formSheet, tree: treeSheet, dex: (g) => { closeSheet(); openLinkDex(g); }, elements: elementSheet, shop: shopSheet, habitat: habitatSheet, shell: shellSheet, frame: frameSheet, ach: achSheet, packs: packsSheet, settings: settingsSheet })[k](game);
  });
}

export function shopSheet(game) {
  const s = game.s;
  const render = () => `<p>You have <b style="color:var(--acc)">${s.bits}</b> bits. Earn more from battles and achievements.</p><div class="grid2">${SHOP.map((k) => {
    const it = ITEMS[k];
    return `<button class="tile" data-k="${k}" ${s.bits < it.price ? 'disabled' : ''}><div class="ic">${icon(ITEM_ICON[k], 'var(--acc)')}</div><div><b>${it.n}</b><span>${it.desc} Owned ${s.inventory[k] || 0}.</span></div><div class="n">${it.price}</div></button>`;
  }).join('')}</div>`;
  const body = openSheet('Shop', render(), (b) => b.onclick = (e) => {
    const t = e.target.closest('[data-k]'); if (!t || t.disabled) return;
    const it = ITEMS[t.dataset.k]; if (s.bits < it.price) return;
    s.bits -= it.price; s.inventory[t.dataset.k] = (s.inventory[t.dataset.k] || 0) + 1; sfx.ok(); game.persist();
    b.innerHTML = render();
  });
}

function unlockables(game, title, table, owned, current, apply) {
  const s = game.s;
  const render = () => `<div class="grid2">${Object.entries(table).map(([k, h]) => {
    const has = s[owned].includes(k);
    return `<button class="tile" data-k="${k}" ${!has && (h.unlock || s.bits < h.price) ? 'disabled' : ''}>${h.main ? `<div class="ic" style="background:${h.main};border:3px solid ${h.accent}"></div>` : `<div class="ic">${icon('home', 'var(--acc)')}</div>`}<div><b>${h.n}</b><span>${s[current] === k ? 'In use' : has ? 'Tap to use' : h.unlock ? 'Arena champion reward' : h.desc || ''}</span></div>${has ? '' : `<div class="n">${h.price}</div>`}</button>`;
  }).join('')}</div>`;
  openSheet(title, render(), (b) => b.onclick = (e) => {
    const t = e.target.closest('[data-k]'); if (!t || t.disabled) return;
    const k = t.dataset.k, h = table[k];
    if (!s[owned].includes(k)) { if (s.bits < h.price) return; s.bits -= h.price; s[owned].push(k); sfx.ok(); }
    s[current] = k; apply?.(); game.persist(); b.innerHTML = render();
  });
}
export const habitatSheet = (game) => unlockables(game, 'Habitats', HABITATS, 'habitats', 'habitat');
export const shellSheet = (game) => unlockables(game, 'Device shells', SHELLS, 'shells', 'shell', game.applyShell);

export function frameSheet(game) {
  const s = game.s;
  const render = () => `<p>Play inside a device. The buttons drawn on each device work: arrows choose, the main button selects, and the small buttons go back or open the menu. You can still tap the screen and menus directly.</p><div class="grid2">${Object.entries(FRAMES).map(([k, f]) => `<button class="tile" data-k="${k}">${f.src ? `<img src="${f.src}" alt="" style="width:40px;height:52px;object-fit:contain;flex:none">` : `<div class="ic">${icon('star', 'var(--acc)')}</div>`}<div><b>${f.n}</b><span>${(s.frame || 'classic') === k ? 'In use' : 'Tap to use'}</span></div></button>`).join('')}</div>${FRAMES[s.frame]?.tip ? `<p style="margin-top:12px">${esc(FRAMES[s.frame].tip)}</p>` : ''}`;
  openSheet('Device frames', render(), (b) => b.onclick = (e) => {
    const t = e.target.closest('[data-k]'); if (!t) return;
    s.frame = t.dataset.k; sfx.ok(); game.applyFrame(); game.persist(); b.innerHTML = render();
  });
}

export function achSheet(game) {
  const s = game.s;
  openSheet('Achievements', `<div class="grid2">${ACHIEVEMENTS.map((a) => { const on = s.achievements.includes(a.id); return `<div class="tile" ${on ? '' : 'style="opacity:.55"'}><div class="ic">${icon('trophy', on ? 'var(--acc)' : '#555')}</div><div><b>${a.n}</b><span>${a.desc} +${a.reward}</span></div></div>`; }).join('')}</div>`);
}

export function settingsSheet(game) {
  const s = game.s;
  openSheet('Settings & backup', `
    <button class="tile" data-a="sound" style="width:100%"><div class="ic">${icon('star', 'var(--acc)')}</div><div><b>Sound</b><span>${s.settings.sound !== false ? 'On' : 'Off'}</span></div></button>
    <button class="tile" data-a="music" style="width:100%;margin-top:8px"><div class="ic">${icon('star', 'var(--acc)')}</div><div><b>Music</b><span>${s.settings.music !== false ? 'On' : 'Off'}</span></div></button>
    <button class="tile" data-a="retro" style="width:100%;margin-top:8px"><div class="ic">${icon('star', 'var(--acc)')}</div><div><b>Battle music style</b><span>${s.settings.retro !== false ? '16-bit' : 'Original'}</span></div></button>
    <button class="tile" data-a="vibrate" style="width:100%;margin-top:8px"><div class="ic">${icon('bolt', 'var(--acc)')}</div><div><b>Vibration</b><span>${s.settings.vibrate !== false ? 'On' : 'Off'} · training feedback (where supported)</span></div></button>
    <button class="cta ghost" data-a="testsound" style="margin-top:8px">Test sound</button>
    <p style="margin-top:6px">No sound? Turn up the volume. On older iPhones, also switch off silent mode (the switch on the side).</p>
    <div class="section">Backup code</div>
    <p>Your progress is saved on this device automatically. Copy this code somewhere safe to move or restore your partner.</p>
    <textarea id="code" readonly>${exportCode(s)}</textarea>
    <div class="grid2" style="margin-top:8px"><button class="cta" data-a="copy">Copy code</button><button class="cta ghost" data-a="import">Restore from code</button></div>
    <div class="section">Testing</div>
    <p>Instantly set ${esc(s.p.name)} to level 50 with high stats, full bond and Link energy, and every evolution unlocked and mastered.</p>
    <button class="cta" data-a="maxout">Max out ${esc(s.p.name)}</button>
    <div class="section">Test mode</div>
    <p>${location.hash === '#test-mode' ? 'You are in test mode: a separate max-level save. Your real partner is untouched.' : 'Opens a separate max-level partner with every form unlocked and mastered. You can pick which Bitlink inside test mode. Your real save is not changed.'}</p>
    ${location.hash === '#test-mode'
      ? '<div class="grid2"><button class="cta" data-a="leave">Back to my partner</button><button class="cta ghost" data-a="retest">Reset test partner</button></div><button class="cta" data-a="pickTest" style="margin-top:8px">Choose a different test partner</button>'
      : '<button class="cta" data-a="test">Open test mode</button>'}
    <div class="section">Start over</div>
    <button class="cta ghost" data-a="reset" style="color:#ff8a8a">Release partner and start over</button>
    <div class="section">Screen</div>
    <p>${(() => { const c = document.documentElement.classList, m = c.contains('fold-book') ? 'half-folded (book)' : c.contains('fold-table') ? 'half-folded (tabletop)' : c.contains('lay-wide') ? 'two-pane' : c.contains('lay-big') ? 'unfolded, single column' : c.contains('lay-narrow') ? 'narrow cover screen' : 'phone'; return `${innerWidth}×${innerHeight} · ${(devicePixelRatio || 1).toFixed(2)}x · layout: ${m}`; })()}. If the game doesn't fit your screen, send this line so the layout can be tuned for your phone.</p>
    <p style="margin-top:14px">Bitlink · original creatures and art generated in-app. Works offline once installed.</p>`, (b) => b.onclick = async (e) => {
    const ai = e.target.closest('[data-ai]')?.dataset.ai;
    if (ai) { sfx.tap(); s.settings.ai = ai; game.persist(); settingsSheet(game); return; }
    const a = e.target.closest('[data-a]')?.dataset.a;
    if (a === 'maxout') {
      openSheet('Max out partner?', `<p>This permanently changes ${esc(s.p.name)} in this save. Copy your backup code first if you want to undo it later.</p><button class="cta" data-a="yes">Yes, max out</button>`, (bb) => bb.querySelector('[data-a=yes]').onclick = () => {
        maxPartner(s, getSpecies(s.p.species).forms.map((f) => f.id), getSpecies(s.p.species).energy?.max || 200);
        game.checkAchievements(); game.persist(); closeSheet(); sfx.level(); game.habitat?.celebrate('MAX POWER!'); toast(`${s.p.name} is now level 50 with every form unlocked.`);
      });
    }
    if (a === 'test') { save(s); location.hash = 'test-mode'; location.reload(); }
    if (a === 'leave') { save(s); history.replaceState(null, '', location.pathname + location.search); location.reload(); }
    if (a === 'retest') { localStorage.setItem('bitlink.test.species', s.p.species); wipe(); location.reload(); }
    if (a === 'pickTest') { wipe(); localStorage.setItem('bitlink.test.pick', '1'); location.reload(); }
    if (a === 'testsound') { if (s.settings.sound === false) { s.settings.sound = true; setSound(true); game.persist(); settingsSheet(game); } testSound(); toast('Playing test sounds…'); }
    if (a === 'aisave') { const url = b.querySelector('#aiUrl').value.trim().replace(/\/+$/, ''), model = b.querySelector('#aiModel').value.trim();
      if (url && !/^https?:\/\//i.test(url)) { toast('Enter a full address starting with https://'); return; }
      s.settings.aiEndpoint = url ? { url, model } : null; game.persist(); toast(url ? 'Server saved.' : 'Server cleared.'); }
    if (a === 'vibrate') { s.settings.vibrate = s.settings.vibrate === false; game.persist(); settingsSheet(game); }
    if (a === 'retro') { s.settings.retro = s.settings.retro === false; setRetro(s.settings.retro); game.persist(); settingsSheet(game); }
    if (a === 'music') { s.settings.music = s.settings.music === false; setMusic(s.settings.music); game.persist(); settingsSheet(game); }
    if (a === 'sound') { s.settings.sound = s.settings.sound === false; setSound(s.settings.sound); game.persist(); settingsSheet(game); }
    if (a === 'copy') { try { await navigator.clipboard.writeText(b.querySelector('#code').value); toast('Backup code copied.'); } catch { b.querySelector('#code').select(); toast('Select the code and copy it manually.'); } }
    if (a === 'import') {
      openSheet('Restore', `<p>Paste a backup code. This replaces the current partner on this device.</p><textarea id="in"></textarea><div style="height:8px"></div><button class="cta" data-a="go">Restore</button>`, (bb) => bb.querySelector('[data-a=go]').onclick = () => {
        try { const ns = importCode(bb.querySelector('#in').value); save(ns); closeSheet(); game.startGame(ns, true); toast('Partner restored!'); } catch { toast('That code could not be read.'); }
      });
    }
    if (a === 'reset') {
      openSheet('Are you sure?', `<p>This permanently removes ${esc(s.p.name)} from this device. Copy your backup code first if you might want them back.</p><button class="cta" data-a="yes" style="background:#ff6a6a">Yes, start over</button>`, (bb) => bb.querySelector('[data-a=yes]').onclick = () => { wipe(); location.reload(); });
    }
  });
}

// Complete elemental reference, generated from the one authoritative chart in data/types.js.
export function elementSheet() {
  const badge = (e) => `<span class="tag el-tag" style="background:${ELEMENTS[e].color}">${elIcon(e, '#1b1d24')}${ELEMENTS[e].name}</span>`;
  const list = (a) => a.map(badge).join(' ') || '<i style="color:var(--mut)">none</i>';
  const cell = (a, d) => { const r = effectiveness(a, d); return r === 'super' ? '<td class="s">▲</td>' : r === 'resist' ? '<td class="r">▼</td>' : '<td></td>'; };
  openSheet('Element chart', `
    <p>Rows are the <b>attack's</b> element, columns the <b>defender's</b> element.</p>
    <table class="elc" aria-label="Element effectiveness chart"><thead><tr><th></th>${ELEMENT_IDS.map((d) => `<th title="${ELEMENTS[d].name}">${elIcon(d)}</th>`).join('')}</tr></thead>
    <tbody>${ELEMENT_IDS.map((a) => `<tr><th title="${ELEMENTS[a].name}">${elIcon(a)}</th>${ELEMENT_IDS.map((d) => cell(a, d)).join('')}</tr>`).join('')}</tbody></table>
    <div class="elc-key"><span><b style="background:#ffd23f;color:#1b1d24">▲</b> Super effective ×${COMBAT.super}</span><span><b style="background:#3a4462;color:#c9d2ea">▼</b> Not very effective ×${COMBAT.resist}</span><span>Blank: neutral ×${COMBAT.neutral}</span></div>
    <p>Same-element bonus: ×${COMBAT.sameElement} when an attack matches its user's element. Light and Dark are super effective against each other. There are no immunities, and elements change damage only — not status chances, healing or defensive moves. Basic techniques like Strike are typeless and always neutral.</p>
    <div class="section">Each element</div>
    ${ELEMENT_IDS.map((e) => { const m = matchups(e); return `<div class="elc-row"><div>${badge(e)}</div><div><p style="color:var(--mut)">${ELEMENTS[e].identity}</p><p>Attacks hit hard: ${list(m.attacksStrong)}</p><p>Attacks hit softly: ${list(m.attacksWeak)}</p><p>Weak to: ${list(m.weakTo)}</p><p>Resists: ${list(m.resists)}</p></div></div>`; }).join('')}`);
}
