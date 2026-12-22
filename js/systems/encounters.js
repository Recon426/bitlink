// Opponent generation, arena ladder, and battle rewards.
import { SPECIES, getFormEntry, getSpecies } from '../data/species.js';
import { addXp, clamp } from './care.js';
import { addMastery, checkUnlocks } from './evolution.js';

// Enemy permanent stats approximate a reasonably trained wild creature of that level.
export function enemyPerm(speciesId, level, train = 1.1) {
  const b = getSpecies(speciesId).base, o = {};
  for (const k in b) o[k] = Math.round((b[k] + (k === 'hp' ? 4 : 1) * (level - 1)) * train);
  return o;
}

const pick = (arr, rng) => arr[Math.floor(rng() * arr.length)];

export function wildEncounter(s, rng = Math.random) {
  const L = s.p.level;
  const pool = SPECIES.filter((x) => x.id !== s.p.species);
  const sp = pick(pool, rng);
  const level = Math.max(1, L + Math.round((rng() - 0.55) * 3));
  let formId = sp.id;
  const roll = rng();
  if (L >= 4 && roll < Math.min(0.35, 0.08 + L * 0.02)) formId = pick(sp.forms.filter((f) => f.stage === 2), rng).id;
  if (L >= 14 && roll < 0.08) formId = pick(sp.forms.filter((f) => f.stage === 3), rng).id;
  // evolved wild foes are a bit lower level to keep the fight fair
  const stage = getFormEntry(formId).form.stage;
  const lvl = Math.max(1, level - (stage - 1) * 2);
  return { formId, level: lvl, perm: enemyPerm(sp.id, lvl, 1.05 + rng() * 0.1), ai: 0.5 + rng() * 0.3 };
}

// Arena ladder: fixed, escalating opponents. Ranks 7+ transform mid-fight.
export const ARENA = [
  { formId: 'sproutle',  level: 3,  train: 1.1 },
  { formId: 'voltkit',   level: 5,  train: 1.15 },
  { formId: 'glacilupe', level: 6,  train: 1.05 },
  { formId: 'shadebit',  level: 9,  train: 1.25, evoTo: 'nightclaw' },
  { formId: 'galehawk',  level: 11, train: 1.15 },
  { formId: 'bouldrill', level: 13, train: 1.05 },
  { formId: 'halorin',   level: 16, train: 1.0, evoTo: 'seraphound' },
  { formId: 'stormvixen',level: 19, train: 1.1 },
  { formId: 'blazewyrm', level: 23, train: 1.0, evoTo: 'solarex' },
  { formId: 'voidreign', level: 28, train: 1.0, boss: true },
];

export function arenaOpponent(rank) {
  const a = ARENA[rank]; if (!a) return null;
  const { species } = getFormEntry(a.formId);
  return { formId: a.formId, level: a.level, perm: enemyPerm(species.id, a.level, a.train), ai: 0.75 + rank * 0.025, evoTo: a.evoTo, rank: rank + 1, boss: a.boss };
}

// Apply results to the save. Returns a summary for the results screen.
export function settleBattle(s, b) {
  const win = b.winner === 'p';
  const e = b.e, stage = getFormEntry(b.e.formId).form.stage;
  s.stats.battles++;
  s.seen[e.formId] = true;
  const out = { win, xp: 0, bits: 0, ups: [], mastery: [], unlocked: [], arena: null };
  if (b.winner === 'run') return out;
  if (win) {
    s.stats.wins++;
    s.defeated[e.formId] = (s.defeated[e.formId] || 0) + 1;
    out.xp = Math.round((14 + e.level * 5) * (1 + (stage - 1) * 0.5) * (b.kind === 'arena' ? 1.3 : 1));
    // Adventure bosses: bonus experience on top (approved: ×2.5 total).
    if (b.boss) { out.bossXp = Math.round(out.xp * 1.5); out.xp += out.bossXp; }
    out.bits = Math.round(8 + e.level * 3 * (1 + (stage - 1) * 0.4) * (b.kind === 'arena' ? 2 : 1));
    if (!b.evolved && stage >= 2) s.flags.underdog = true;
    if (b.kind === 'arena' && b.rank > s.arena) { s.arena = b.rank; out.arena = b.rank; out.bits += 50 * b.rank; }
  } else {
    out.xp = Math.round((6 + e.level * 2));
    out.bits = 3;
  }
  s.bits += out.bits;
  // Turbo Patch: double experience for the next few battles.
  const tb = s.p.xpBoost;
  if (tb?.n > 0 && out.xp) { out.xp = Math.round(out.xp * tb.mult); out.turbo = --tb.n; if (!tb.n) delete s.p.xpBoost; }
  out.ups = addXp(s, out.xp);
  const p = s.p;
  p.bond = clamp(p.bond + (win ? 8 : 4), 0, 1000);
  p.happy = clamp(p.happy + (win ? 6 : 0), 0, 100);
  p.hunger = clamp(p.hunger - 6, 0, 100);
  p.link = b.p.link; // link energy spent stays spent; regenerates over time
  for (const f in b.formTurns) {
    if (f === p.species) continue;
    const pts = 1 + Math.floor(b.formTurns[f] / 3) + (win ? 1 : 0);
    if (addMastery(s, f, pts)) out.mastery.push(f);
  }
  out.unlocked = checkUnlocks(s);
  return out;
}
