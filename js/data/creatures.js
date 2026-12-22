// Centralized creature database. Merges gameplay data (species.js, moves.js) with canon
// lore and personality (lore.js) into one definition per form. Every screen — LinkDex,
// chat, offline dialogue, battle, training, evolution — should read creatures from here.
import { SPECIES, getFormEntry, STAGE_NAMES, formMoves } from './species.js';
import { getMove } from './moves.js';
import { ELEMENTS, matchups } from './types.js';
import { LORE, MOVE_LORE, UNIVERSE } from './lore.js';

export { UNIVERSE };
const STAT_NAMES = { hp: 'Health', atk: 'Attack', spa: 'Sp. Attack', def: 'Defense', spd: 'Speed' };

// Ordered list of forms: families in roster order, forms by stage. Dex numbers follow it.
const ORDER = SPECIES.flatMap((sp) => [sp.id, ...[...sp.forms].sort((a, b) => a.stage - b.stage).map((f) => f.id)]);
const NUM = Object.fromEntries(ORDER.map((id, i) => [id, i + 1]));
const famNo = Object.fromEntries(SPECIES.map((sp, i) => [sp.id, LORE[sp.id]?.family ?? i + 1]));

export const dexNo = (id) => String(NUM[id] || 0).padStart(3, '0');
export const allFormIds = () => ORDER.slice();
export const families = () => SPECIES.map((sp) => family(sp.id));

export function family(speciesId) {
  const sp = SPECIES.find((x) => x.id === speciesId), L = LORE[speciesId];
  return { id: sp.id, no: String(famNo[sp.id]).padStart(3, '0'), name: sp.name, title: L?.title || null, el: sp.el, forms: ORDER.filter((id) => getFormEntry(id).species.id === sp.id), lore: L || null };
}

const cache = new Map();
export function creature(id) {
  if (cache.has(id)) return cache.get(id);
  const e = getFormEntry(id); if (!e) return null;
  const { species: sp, form } = e, L = LORE[sp.id] || null, S = L?.stages?.[id] || null;
  const stat = (o) => Object.entries(o || {}).sort((a, b) => b[1] - a[1]);
  const potential = Object.fromEntries(Object.entries(sp.base).map(([k, v]) => [k, Math.round(v * (form.mult?.[k] || 1))]));
  const best = stat(potential).filter(([k]) => k !== 'hp')[0]?.[0];
  const sig = form.stage === 1 ? sp.moves.filter((m) => (L ? MOVE_LORE[m] : !['strike', 'guard_pulse', 'focus', 'shell_up'].includes(m))) : form.moves;
  const parents = form.from ? [].concat(form.from) : [];
  const c = {
    id, no: dexNo(id), name: form.name, speciesId: sp.id, family: family(sp.id),
    stage: form.stage, stageName: STAGE_NAMES[form.stage], branch: form.branch,
    el: sp.el, element: ELEMENTS[sp.el],
    matchups: matchups(sp.el), potential, statNames: STAT_NAMES,
    specialty: L?.specialty || `${ELEMENTS[sp.el].name} fighter with standout ${STAT_NAMES[best] || 'all-round'} potential.`,
    moves: formMoves(id), signature: sig.map((m) => ({ id: m, ...getMove(m), desc: MOVE_LORE[m] || autoDesc(getMove(m)) })),
    prev: parents, next: sp.forms.filter((f) => [].concat(f.from || []).includes(id)).map((f) => f.id),
    req: form.req || null,
    physical: S?.physical || sp.blurb, blurb: sp.blurb,
    lore: L, stageProfile: S, hasLore: !!L,
    personality: L ? { traits: L.traits, values: L.values, interests: L.interests, likes: L.likes, dislikes: L.dislikes, knowledge: L.knowledge, speakingStyle: L.speakingStyle, behaviors: L.behaviors, philosophy: L.philosophy, motto: L.motto, example: S?.example || '', expression: S?.expression || '', theme: S?.theme || '' }
      : { traits: [cap(sp.personality)], basic: sp.personality },
  };
  cache.set(id, c); return c;
}
const cap = (s) => s[0].toUpperCase() + s.slice(1);
function autoDesc(m) {
  if (!m) return '';
  if (m.k === 'x') return m.fx?.heal ? 'Restores health.' : m.fx?.buff ? `Raises the user's ${STAT_NAMES[m.fx.buff] || m.fx.buff}.` : 'A support technique.';
  const fx = m.fx?.st ? ` May inflict ${m.fx.st}.` : m.fx?.debuff ? ` May lower ${STAT_NAMES[m.fx.debuff] || m.fx.debuff}.` : '';
  return `A ${m.k === 'p' ? 'physical' : 'special'} ${ELEMENTS[m.el]?.name || ''} attack.${fx}`;
}

// ---- discovery (per save) ----------------------------------------------------
export function discover(s, id, how) {
  s.dex ||= {};
  if (!s.dex[id]) s.dex[id] = { first: Date.now(), how };
}
export const isDiscovered = (s, id) => !!(s.dex?.[id] || s.seen?.[id] || s.unlocked?.includes(id) || id === s.p?.species);
export function dexProgress(s) { const ids = allFormIds(); return { found: ids.filter((id) => isDiscovered(s, id)).length, total: ids.length }; }
