// Turn-based battle engine (pure logic, no DOM). Produces an event list the UI animates.
import { getMove } from '../data/moves.js';
import { getFormEntry, getSpecies, formMoves } from '../data/species.js';
import { getElementalModifier, getTypeMultiplier, STATUS } from '../data/types.js';
import { evoOptions, drainPerTurn, masteryMult } from './evolution.js';
import { ITEMS } from '../data/items.js';
import { homeForm } from './care.js';

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
// Friend battles ignore mastery bonuses on both sides so neither save has an edge.
const NO_MASTERY = { mastery: {} };
const stageMul = (s) => (s >= 0 ? (2 + s) / 2 : 2 / (2 - s));

function computeStats(perm, formId, mm = 1) {
  const m = getFormEntry(formId).form.mult, o = {};
  for (const k of ['hp', 'atk', 'spa', 'def', 'spd']) o[k] = Math.round(perm[k] * m[k] * mm);
  return o;
}

function makeFighter({ side, name, formId, perm, level, ai = 0.7, link = 0, evoTo = null, bond = 0 }) {
  const { species, form } = getFormEntry(formId);
  const stats = computeStats(perm, formId);
  return {
    side, name, level, perm, bond,
    autoName: name === form.name, // no nickname: the shown name follows the current form
    baseForm: species.id === formId ? formId : formId, // enemies keep their form
    formId, speciesId: species.id, el: species.el,
    stats, maxHp: stats.hp, hp: stats.hp,
    maxSp: 30 + Math.floor(stats.spa * 0.3), sp: 30 + Math.floor(stats.spa * 0.3),
    moves: formMoves(formId), status: null, stages: { atk: 0, def: 0, spa: 0, spd: 0 },
    guarding: false, ai, link, evoTo, evolvedOnce: false,
  };
}

export function startBattle(s, enemySpec, kind = 'wild') {
  const p = s.p;
  const player = makeFighter({ side: 'p', name: p.name, formId: homeForm(s), perm: { ...p.stats }, level: p.level, link: p.link, bond: p.bond });
  player.baseForm = homeForm(s); // battles start in the home form; reverting returns to it
  const e = enemySpec;
  const enemy = makeFighter({ side: 'e', name: e.name || getFormEntry(e.formId).form.name, formId: e.formId, perm: e.perm, level: e.level, ai: e.ai ?? 0.7, evoTo: e.evoTo || null });
  return { kind, p: player, e: enemy, turn: 0, over: false, winner: null, formTurns: {}, evolved: false, items: 0, rank: e.rank || 0, boss: !!e.boss };
}

// Friend battle: my partner (p) against a friend's partner (e), built from the snapshot their game sent.
export function startFriendBattle(s, f) {
  const p = s.p;
  const player = makeFighter({ side: 'p', name: p.name, formId: homeForm(s), perm: { ...p.stats }, level: p.level, link: p.link, bond: p.bond });
  player.baseForm = homeForm(s);
  const enemy = makeFighter({ side: 'e', name: f.name, formId: f.formId, perm: { ...f.perm }, level: f.level, ai: 0, link: f.link, bond: f.bond });
  enemy.baseForm = f.formId;
  return { kind: 'friend', pvp: true, p: player, e: enemy, turn: 0, over: false, winner: null, formTurns: {}, evolved: false, items: 0, rank: 0, boss: false };
}

// Team battle on an adventure together: my partner (p) and my friend's partner (a) against one foe (e).
// The foe gets extra HP because it faces two partners (approved: x1.8).
export const COOP = { foeHp: 1.8 };
export function startCoopBattle(s, f, spec) {
  const b = startBattle(s, { ...spec, perm: { ...spec.perm, hp: Math.round(spec.perm.hp * COOP.foeHp) } }, 'wild');
  const ally = makeFighter({ side: 'a', name: f.name, formId: f.formId, perm: { ...f.perm }, level: f.level, ai: 0, link: f.link, bond: f.bond });
  ally.baseForm = f.formId;
  return Object.assign(b, { coop: true, a: ally, formTurnsA: {} });
}
// the foe's target in a team battle: whichever partner is still standing, leaning toward the weaker one
function pickTarget(b, rng) {
  const up = ['p', 'a'].filter((k) => b[k].hp > 0);
  if (up.length < 2) return up[0] || 'p';
  const r = (k) => b[k].hp / b[k].maxHp;
  return rng() < (r('p') <= r('a') ? 0.6 : 0.4) ? 'p' : 'a';
}
const teamDown = (b) => b.p.hp <= 0 && (!b.a || b.a.hp <= 0);

export function effStat(f, k) {
  let v = f.stats[k] * stageMul(f.stages[k] || 0);
  if (f.status?.id === 'weak' && (k === 'atk' || k === 'spa')) v *= 0.7;
  if (f.status?.id === 'slow' && k === 'spd') v *= 0.6;
  return v;
}

export function previewDamage(att, def, moveId) {
  const m = getMove(moveId); if (m.k === 'x') return 0;
  const A = m.k === 'p' ? effStat(att, 'atk') : effStat(att, 'spa');
  const D = m.k === 'p' ? effStat(def, 'def') : (effStat(def, 'def') + effStat(def, 'spa')) / 2;
  // the elemental modifier (effectiveness x same-element bonus) is applied here, exactly once,
  // for player and enemy alike
  return (m.p * (A / Math.max(1, D)) * 0.42 + 2) * getElementalModifier(att.el, m.el, def.el);
}

function doMove(b, att, def, moveId, rng, ev) {
  const m = getMove(moveId);
  if (att.sp < m.c) moveId = 'strike';
  const mv = getMove(moveId);
  att.sp -= mv.c;
  const e = { t: 'move', who: att.side, tgt: def.side, move: moveId, el: mv.el, kind: mv.k };
  if (mv.k === 'x') {
    applyFx(mv.fx, att, def, rng, e, true);
    ev.push(e); return;
  }
  const spdRatio = effStat(def, 'spd') / Math.max(1, effStat(att, 'spd'));
  const acc = mv.acc * clamp(1.05 - (spdRatio - 1) * 0.12, 0.8, 1);
  if (rng() > acc) { e.miss = true; ev.push(e); return; }
  let dmg = previewDamage(att, def, moveId);
  const critCh = 0.06 + (att.side !== 'e' || b.pvp ? att.bond / 1000 * 0.06 : 0) + clamp((1 / spdRatio - 1) * 0.05, 0, 0.06);
  const crit = rng() < critCh;
  if (crit) dmg *= 1.5;
  if (def.guarding) dmg *= 0.5;
  dmg *= 0.88 + rng() * 0.12;
  dmg = Math.max(1, Math.round(dmg));
  def.hp = Math.max(0, def.hp - dmg);
  Object.assign(e, { dmg, crit, eff: getTypeMultiplier(mv.el, def.el), same: mv.el === att.el, guarded: def.guarding });
  if (def.hp > 0) applyFx(mv.fx, att, def, rng, e, false);
  ev.push(e);
}

function applyFx(fx, att, def, rng, e, support) {
  if (!fx) return;
  if (fx.heal) { att.heals = (att.heals || 0) + 1; const h = Math.round(att.maxHp * fx.heal * Math.pow(0.6, att.heals - 1)); att.hp = Math.min(att.maxHp, att.hp + h); e.heal = h; }
  if (fx.buff) { const tgt = fx.self ? att : def; tgt.stages[fx.buff] = clamp(tgt.stages[fx.buff] + fx.v, -3, 3); e.buff = { stat: fx.buff, v: fx.v }; }
  if (fx.debuff && rng() < (fx.ch ?? 1)) { def.stages[fx.debuff] = clamp(def.stages[fx.debuff] - fx.v, -3, 3); e.debuff = { stat: fx.debuff, v: fx.v }; }
  if (fx.st && !def.status && rng() < fx.ch) { def.status = { id: fx.st, turns: STATUS[fx.st].turns }; e.inflict = fx.st; }
}

function setForm(f, formId, s, keepRatio = true) {
  const ratio = f.hp / f.maxHp;
  f.formId = formId;
  if (f.autoName) f.name = getFormEntry(formId).form.name;
  const mm = s ? masteryMult(s, formId) : 1;
  f.stats = computeStats(f.perm, formId, mm);
  f.maxHp = f.stats.hp;
  f.hp = Math.max(1, Math.round(f.maxHp * (keepRatio ? ratio : 1)));
  const oldMax = f.maxSp;
  f.maxSp = 30 + Math.floor(f.stats.spa * 0.3);
  f.sp = Math.min(f.maxSp, f.sp + Math.max(0, f.maxSp - oldMax));
  f.moves = formMoves(formId);
  const sp = getFormEntry(formId).species;
  f.el = sp.el;
}

// --- AI -------------------------------------------------------------------
export function chooseAI(b, me, foe, rng) {
  // Boss/elite enemies transform when hurt
  if (me.evoTo && !me.evolvedOnce && me.hp < me.maxHp * 0.55) return { type: 'evolve', to: me.evoTo };
  const usable = me.moves.filter((id) => getMove(id).c <= me.sp);
  const lowHp = me.hp / me.maxHp;
  let best = null, bestScore = -1;
  for (const id of usable) {
    const m = getMove(id);
    let score;
    if (m.k === 'x') {
      if (m.fx?.heal) score = lowHp < 0.45 && (me.heals || 0) < 3 ? 80 : 5;
      else if (m.fx?.buff) score = (me.stages[m.fx.buff] < 2 && lowHp > 0.55) ? 18 + b.turn * 0 : 2;
      else score = 5;
    } else {
      score = previewDamage(me, foe, id) * (getMove(id).acc);
      if (m.fx?.st && !foe.status) score *= 1 + m.fx.ch * 0.8;
      if (previewDamage(me, foe, id) >= foe.hp) score *= 1.6; // go for the KO
    }
    // smarter AI weighs scores closely; weaker AI is noisier
    score *= 1 + (rng() - 0.5) * (1.6 - me.ai);
    if (score > bestScore) { bestScore = score; best = id; }
  }
  const cheapest = Math.min(...me.moves.map((id) => getMove(id).c).filter((c) => c > 0));
  if (me.sp < cheapest && rng() < 0.45) return { type: 'guard' };
  if (foe.formId !== foe.baseForm && me.ai > 0.6 && lowHp < 0.35 && rng() < 0.3) return { type: 'guard' };
  return { type: 'move', id: best || 'strike' };
}

// --- turn resolution --------------------------------------------------------
const PRIORITY = { evolve: 3, revert: 3, item: 2, guard: 2, run: 4, move: 0 };

// Every event carries a snapshot of both fighters as they are right after it, so the
// battle screen can show HP/SP changing step by step instead of the turn's final result.
const snap = (f) => ({ name: f.name, formId: f.formId, level: f.level, hp: f.hp, maxHp: f.maxHp, sp: f.sp, maxSp: f.maxSp, link: f.link, status: f.status ? { ...f.status } : null });
function eventLog(b) {
  const ev = [];
  ev.push = (...xs) => { for (const x of xs) { x.view = b.a ? { p: snap(b.p), a: snap(b.a), e: snap(b.e) } : { p: snap(b.p), e: snap(b.e) }; Array.prototype.push.call(ev, x); } return ev.length; };
  return ev;
}

// eAct: the other side's action when a person chooses it (friend battles); otherwise the AI picks.
// aAct: my friend's partner's action in a team battle.
export function resolveTurn(b, s, pAct, rng = Math.random, eAct = null, aAct = null) {
  const ev = eventLog(b);
  if (b.over) return ev;
  b.turn++;
  const tgt = b.a ? pickTarget(b, rng) : 'p';
  eAct = eAct || { ...chooseAI(b, b.e, b[tgt], rng), tgt };
  const acts = [[b.p, b.e, pAct], [b.e, b[tgt], eAct]];
  if (b.a) acts.push([b.a, b.e, aAct || { type: 'none' }]);
  for (let i = acts.length - 1; i >= 0; i--) if (!acts[i][2] || acts[i][2].type === 'none' || acts[i][0].hp <= 0) acts.splice(i, 1);
  acts.sort((x, y) => {
    const px = PRIORITY[x[2].type], py = PRIORITY[y[2].type];
    if (px !== py) return py - px;
    return effStat(y[0], 'spd') - effStat(x[0], 'spd') || (rng() - 0.5);
  });
  b.p.guarding = false; b.e.guarding = false; if (b.a) b.a.guarding = false;
  for (let [me, foe, act] of acts) {
    if (b.over) break;
    if (me.hp <= 0) continue;
    if (b.a && me.side === 'e' && foe.hp <= 0) foe = b.p.hp > 0 ? b.p : b.a; // first target already down
    if (me.status?.id === 'stun' && act.type === 'move') { ev.push({ t: 'text', who: me.side, msg: `${me.name} is stunned!` }); continue; }
    switch (act.type) {
      case 'run':
        if (b.boss || b.kind === 'arena' || b.pvp) { ev.push({ t: 'text', msg: 'No escape from this fight!' }); break; }
        b.over = true; b.winner = 'run'; ev.push({ t: 'run' }); break;
      case 'guard':
        me.guarding = true; me.sp = Math.min(me.maxSp, me.sp + 12);
        if (me.side !== 'e' || b.pvp) me.link = Math.min(100, me.link + 6);
        ev.push({ t: 'guard', who: me.side }); break;
      case 'item': {
        const it = ITEMS[act.id]; if (b.pvp || !it || me.side === 'e') break;
        // my friend's game checks and spends its own item; mine is checked and spent here
        if (me.side === 'p') { if (!s.inventory[act.id]) break; s.inventory[act.id]--; b.items++; }
        const fx = it.fx, e = { t: 'item', who: me.side, item: act.id };
        if (fx.heal) { e.heal = Math.round(me.maxHp * fx.heal); me.hp = Math.min(me.maxHp, me.hp + e.heal); }
        if (fx.sp) me.sp = Math.min(me.maxSp, me.sp + fx.sp);
        if (fx.link) me.link = Math.min(100, me.link + fx.link);
        if (fx.cure) me.status = null;
        if (fx.buff) { for (const k in fx.buff) me.stages[k] = clamp(me.stages[k] + fx.buff[k], -3, 3); e.buffs = fx.buff; }
        ev.push(e); break;
      }
      case 'evolve': {
        if (b.pvp || (b.coop && me.side !== 'e')) {
          // each player's game sends its own unlocked option and cost; the link energy is checked here
          const cost = me.side === 'p' ? evoOptions(s, me.formId).find((o) => o.id === act.to)?.cost : act.cost;
          if (cost == null || me.link < cost) { ev.push({ t: 'text', msg: 'Not enough Link energy!' }); break; }
          me.link -= cost; if (me.side === 'p') b.evolved = true;
          const from = me.formId; setForm(me, act.to, null);
          me.hp = Math.min(me.maxHp, me.hp + Math.round(me.maxHp * 0.1));
          me.status = null; me.stages = { atk: 0, def: 0, spa: 0, spd: 0 };
          ev.push({ t: 'evolve', who: me.side, from, to: act.to, warp: !!act.warp });
        } else if (me.side === 'p') {
          const opt = evoOptions(s, me.formId).find((o) => o.id === act.to);
          if (!opt || me.link < opt.cost) { ev.push({ t: 'text', msg: 'Not enough Link energy!' }); break; }
          me.link -= opt.cost; b.evolved = true;
          const from = me.formId; setForm(me, act.to, s);
          me.hp = Math.min(me.maxHp, me.hp + Math.round(me.maxHp * 0.1));
          me.status = null; me.stages = { atk: 0, def: 0, spa: 0, spd: 0 };
          ev.push({ t: 'evolve', who: 'p', from, to: act.to, warp: opt.warp });
        } else {
          const from = me.formId; setForm(me, act.to, null); me.evolvedOnce = true;
          me.hp = Math.min(me.maxHp, me.hp + Math.round(me.maxHp * 0.15));
          ev.push({ t: 'evolve', who: 'e', from, to: act.to });
        }
        break;
      }
      case 'revert': {
        if (me.formId === me.baseForm) break;
        const from = me.formId; setForm(me, me.baseForm, b.pvp || b.coop || me.side !== 'p' ? null : s);
        ev.push({ t: 'revert', who: me.side, from, to: me.baseForm }); break;
      }
      default:
        doMove(b, me, foe, me.moves.includes(act.id) ? act.id : 'strike', rng, ev);
        if (foe.hp <= 0) {
          ev.push({ t: 'faint', who: foe.side });
          if (foe.side === 'e') { b.over = true; b.winner = 'p'; }
          else if (!b.a) { b.over = true; b.winner = me.side; }
          else if (teamDown(b)) { b.over = true; b.winner = 'e'; }
        }
    }
  }
  if (!b.over) endOfTurn(b, s, ev);
  return ev;
}

function endOfTurn(b, s, ev) {
  for (const f of [b.p, b.a, b.e]) {
    if (b.over) return;
    if (!f || f.hp <= 0) continue;
    if (f.status) {
      const id = f.status.id;
      if (id === 'burn' || id === 'poison') {
        const d = Math.max(1, Math.round(f.maxHp * (id === 'burn' ? 0.06 : 0.07)));
        f.hp = Math.max(0, f.hp - d);
        ev.push({ t: 'dot', who: f.side, st: id, dmg: d });
        if (f.hp <= 0) {
          ev.push({ t: 'faint', who: f.side });
          if (f.side === 'e') { b.over = true; b.winner = 'p'; return; }
          if (!b.a || teamDown(b)) { b.over = true; b.winner = 'e'; return; }
          continue;
        }
      }
      if (--f.status.turns <= 0) { ev.push({ t: 'cure', who: f.side, st: id }); f.status = null; }
    }
  }
  b.formTurns[b.p.formId] = (b.formTurns[b.p.formId] || 0) + 1;
  if (b.a) b.formTurnsA[b.a.formId] = (b.formTurnsA[b.a.formId] || 0) + 1;
  // evolved forms drain Link energy each turn (both partners in a friend or team battle)
  for (const p of b.pvp ? [b.p, b.e] : b.a ? [b.p, b.a] : [b.p]) {
    if (p.hp <= 0) continue;
    const ms = b.pvp || b.coop ? NO_MASTERY : s;
    if (p.formId !== p.baseForm) {
      const d = drainPerTurn(ms, p.formId);
      p.link = Math.max(0, p.link - d);
      if (p.link <= 0) {
        const from = p.formId; setForm(p, p.baseForm, b.pvp || b.coop ? null : s);
        ev.push({ t: 'revert', who: p.side, from, to: p.baseForm, forced: true });
      }
    } else {
      p.link = Math.min(100, p.link + 3);
    }
  }
}

export function playerEvoOptions(b, s) { return evoOptions(s, b.p.formId).map((o) => ({ ...o, affordable: b.p.link >= o.cost })); }
