// Link Evolution: permanent unlocks of temporary transformations, mastery, and costs.
import { getSpecies, getFormEntry, STAGE_NAMES } from '../data/species.js';

export const MASTERY_STEPS = [0, 3, 8, 15, 25, 40]; // points for mastery level 0..5
export const masteryLevel = (s, formId) => {
  const pts = s.mastery[formId] || 0; let lv = 0;
  MASTERY_STEPS.forEach((t, i) => { if (pts >= t) lv = i; });
  return lv;
};
export const nextMasteryPts = (lv) => MASTERY_STEPS[Math.min(5, lv + 1)];

const BASE_COST = { 2: 30, 3: 40, 4: 50 };   // link energy to step up one stage
const DRAIN = { 1: 0, 2: 4, 3: 6, 4: 9 };     // link energy per turn while transformed

// Cost to evolve from one form to a target (sums each stage step; warp costs 85%).
export function evoCost(s, fromId, toId) {
  const from = getFormEntry(fromId).form, to = getFormEntry(toId).form;
  let cost = 0;
  for (let st = from.stage + 1; st <= to.stage; st++) cost += BASE_COST[st];
  const warp = to.stage - from.stage > 1;
  if (warp) cost *= 0.85;
  const m = masteryLevel(s, toId);
  return Math.round(cost * (1 - m * 0.08));
}
export function drainPerTurn(s, formId) {
  const f = getFormEntry(formId).form;
  return Math.max(1, Math.round(DRAIN[f.stage] * (1 - masteryLevel(s, formId) * 0.12)));
}
export function masteryMult(s, formId) { return 1 + masteryLevel(s, formId) * 0.03; }

// Requirement checks -> array of {label, ok, have, need}
export function requirements(s, formId) {
  const { form } = getFormEntry(formId);
  const r = form.req || {}, p = s.p, out = [];
  const parents = Array.isArray(form.from) ? form.from : [form.from];
  out.push({ label: parents.length > 1 ? 'Unlock an Ascent form' : `Unlock ${getFormEntry(parents[0]).form.name}`, ok: parents.some((f) => s.unlocked.includes(f)) });
  if (r.lv) out.push({ label: 'Level', have: p.level, need: r.lv, ok: p.level >= r.lv });
  if (r.bond) out.push({ label: 'Bond', have: Math.floor(p.bond), need: r.bond, ok: p.bond >= r.bond });
  if (r.wins) out.push({ label: 'Battle wins', have: s.stats.wins, need: r.wins, ok: s.stats.wins >= r.wins });
  if (r.stat) for (const k in r.stat) out.push({ label: STAT_LABEL[k], have: p.stats[k], need: r.stat[k], ok: p.stats[k] >= r.stat[k] });
  if (r.mastery) {
    if (r.mastery.any) {
      const best = Math.max(...r.mastery.any.map((f) => masteryLevel(s, f)));
      out.push({ label: 'Ascent mastery', have: best, need: r.mastery.lv, ok: best >= r.mastery.lv });
    } else for (const f in r.mastery) {
      const lv = masteryLevel(s, f);
      out.push({ label: `${getFormEntry(f).form.name} mastery`, have: lv, need: r.mastery[f], ok: lv >= r.mastery[f] });
    }
  }
  return out;
}
export const STAT_LABEL = { hp: 'Health', atk: 'Attack', spa: 'Sp. Attack', def: 'Defense', spd: 'Speed' };

// Check all locked forms; unlock those met. Returns newly unlocked form ids.
export function checkUnlocks(s) {
  const sp = getSpecies(s.p.species), fresh = [];
  let changed = true;
  while (changed) {
    changed = false;
    for (const f of sp.forms) {
      if (s.unlocked.includes(f.id)) continue;
      if (requirements(s, f.id).every((r) => r.ok)) { s.unlocked.push(f.id); fresh.push(f.id); changed = true; }
    }
  }
  return fresh;
}

// Forms reachable from current battle form. Warp: jump straight to a higher stage
// if that target has mastery >= 2 (you've learned to reach it directly).
export function evoOptions(s, currentId) {
  const sp = getSpecies(s.p.species), cur = getFormEntry(currentId).form, opts = [];
  for (const f of sp.forms) {
    if (!s.unlocked.includes(f.id) || f.stage <= cur.stage) continue;
    const parents = Array.isArray(f.from) ? f.from : [f.from];
    const direct = parents.includes(currentId);
    const warp = !direct && masteryLevel(s, f.id) >= 2 && pathExists(sp, currentId, f.id);
    if (direct || warp) opts.push({ id: f.id, warp, cost: evoCost(s, currentId, f.id) });
  }
  return opts;
}
function pathExists(sp, fromId, toId) {
  const f = sp.forms.find((x) => x.id === toId); if (!f) return false;
  const parents = Array.isArray(f.from) ? f.from : [f.from];
  return parents.some((pid) => pid === fromId || pathExists(sp, fromId, pid));
}

export function addMastery(s, formId, pts) {
  const before = masteryLevel(s, formId);
  s.mastery[formId] = (s.mastery[formId] || 0) + pts;
  return masteryLevel(s, formId) > before;
}

export function describeForm(formId) {
  const { form } = getFormEntry(formId);
  return `${STAGE_NAMES[form.stage]} · ${form.branch}`;
}
