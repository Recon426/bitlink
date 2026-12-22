// Team of partners. The active partner lives in the usual save fields (s.p, s.unlocked...);
// the others wait in s.bench with their own copies of those fields. Switching swaps them.
import { newSave } from '../core/store.js';
import { getSpecies } from '../data/species.js';
import { tick } from './care.js';

// Everything that belongs to one partner rather than to the player.
const PER = ['p', 'unlocked', 'mastery', 'habitat', 'memory', 'chat', 'companion'];

export function ensureTeam(s) {
  s.team ||= [s.p.species];
  if (!s.team.includes(s.p.species)) s.team.unshift(s.p.species);
  s.bench ||= {};
  s.team = s.team.filter((id) => id === s.p.species || s.bench[id]);
  return s.team;
}
export const teamSize = (s) => ensureTeam(s).length;
export const owns = (s, speciesId) => ensureTeam(s).includes(speciesId);

// Make another team member active. Time that passed while it waited is applied now.
export function switchPartner(s, speciesId) {
  ensureTeam(s);
  const cur = s.p.species, entry = s.bench[speciesId];
  if (speciesId === cur || !entry) return false;
  const out = { lastTick: s.lastTick };
  for (const k of PER) out[k] = s[k];
  s.bench[cur] = out;
  for (const k of PER) s[k] = entry[k];
  s.lastTick = entry.lastTick || Date.now();
  delete s.bench[speciesId];
  tick(s);
  return true;
}
export function neighbour(s, dir) {
  const t = ensureTeam(s), i = t.indexOf(s.p.species);
  return t[(i + dir + t.length) % t.length];
}

// A wild Bitlink joins at the level it was met, with matching stats.
export function addPartner(s, speciesId, name, level = 1) {
  ensureTeam(s);
  if (owns(s, speciesId)) return false;
  const sp = getSpecies(speciesId), fresh = newSave(speciesId, name || sp.name, sp.base), p = fresh.p;
  for (let l = 1; l < level; l++) { for (const k in p.stats) p.stats[k] += k === 'hp' ? 4 : 1; }
  p.level = level; p.maxEnergy = Math.min(sp.energy?.max || 200, 100 + 2 * (level - 1)); p.energy = p.maxEnergy * 0.6; p.bond = 10;
  const entry = { lastTick: Date.now() };
  for (const k of PER) entry[k] = fresh[k];
  s.bench[speciesId] = entry;
  s.team.push(speciesId);
  return true;
}
