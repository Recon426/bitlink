// Raising: time passage, feeding, training, play, bonding, rest, levelling.
// Philosophy: care gives bonuses; neglect never punishes. Meters drift toward a
// comfortable floor, never to zero, and nothing can die.
import { ITEMS } from '../data/items.js';
import { getSpecies, getFormEntry } from '../data/species.js';

export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const MIN = 60 * 1000;
// Species energy trait (Zip family: higher cap, faster recovery). Default cap 200, normal recovery.
export function energyTrait(s) { const e = getSpecies(s.p.species)?.energy; return { max: e?.max || 200, regen: e?.regen || 1 }; }

// The form the partner stays in at home (and starts battles in). Any unlocked form of its line.
export function homeForm(s) { const f = s.p.form; return f && f !== s.p.species && s.unlocked?.includes(f) && getFormEntry(f) ? f : s.p.species; }
// A partner without a nickname is called by its current form (Zip, then Amp, Vector, Nexus...).
export const lineNames = (speciesId) => { const sp = getSpecies(speciesId); return sp ? [sp.name, ...sp.forms.map((f) => f.name)] : []; };
export function syncName(s, nameOf = (id) => getFormEntry(id)?.form.name) {
  if (!s?.p) return;
  if (s.p.nick === undefined) s.p.nick = !lineNames(s.p.species).includes(s.p.name); // older saves
  if (!s.p.nick) { const n = nameOf(homeForm(s)); if (n) s.p.name = n; }
}
export const homeStage = (s) => getFormEntry(homeForm(s))?.form.stage || 1;
// Higher forms recover energy more slowly (approved rates).
export const STAGE_REGEN = { 1: 1, 2: 0.75, 3: 0.55, 4: 0.4 };
// Bond raises experience gain: up to +50% at 1000 bond (approved rate).
export const bondXpBonus = (bond) => Math.round((bond / 1000) * 50);

export const TRAININGS = {
  strength:  { n: 'Strength',     game: 'Power Strike',  stat: 'atk', also: 'hp',  tip: 'Physical attack', how: 'Tap STRIKE when the marker is in the green zone. Perfect strikes in a row build a combo and smash tougher targets.' },
  defense:   { n: 'Defense',      game: 'Guard Drill',   stat: 'def', also: 'hp',  tip: 'Defense',         how: 'Hold GUARD to block incoming attacks. Guarding just before impact is a Perfect Guard. Watch the barrier gauge.' },
  endurance: { n: 'Endurance',    game: 'Stamina Run',   stat: 'hp',  also: 'def', tip: 'Health & energy', how: 'Tap to jump over rocks, logs, gaps and glitches. Collect energy orbs. You have 3 hearts.' },
  agility:   { n: 'Agility',      game: 'Dash Circuit',  stat: 'spd', also: 'atk', tip: 'Speed',           how: 'Swipe or tap ◀ ▶ to switch between 3 lanes. Dodge obstacles to build a combo and hit boost pads.' },
  intellect: { n: 'Intelligence', game: 'Code Sync',     stat: 'spa', also: 'spd', tip: 'Special attack',  how: 'Drag across 3 or more matching element symbols to sync data. Longer chains score more; a wrong link breaks the combo.' },
};
export const TRAIN_COST = 12;

// Apply real time that passed (works for offline time too).
export function tick(s, now = Date.now()) {
  const p = s.p;
  const dt = clamp(now - (s.lastTick || now), 0, 1000 * 60 * 60 * 24 * 14);
  s.lastTick = now;
  const mins = dt / MIN;
  if (mins <= 0) return { mins: 0 };
  const sleepMul = p.sleeping ? 4 : 1;
  p.energy = clamp(p.energy + mins * 0.5 * sleepMul * energyTrait(s).regen * (STAGE_REGEN[homeStage(s)] || 1), 0, p.maxEnergy);
  p.link = clamp(p.link + mins * 0.6, 0, 100);
  // gentle drift: hunger to a floor of 25, happiness toward 55 (never below 45 from absence)
  p.hunger = Math.max(Math.min(p.hunger, 25), p.hunger - mins * 0.12);
  if (p.happy > 55) p.happy = Math.max(55, p.happy - mins * 0.05);
  if (p.sleeping && p.energy >= p.maxEnergy && mins > 1) p.sleeping = false; // wakes up rested
  p.petCooldown = Math.max(0, p.petCooldown - dt);
  return { mins };
}

export function xpToNext(level) { return Math.round(18 * Math.pow(level, 1.45)); }

// Returns list of level-ups gained.
export function addXp(s, amount) {
  const p = s.p, ups = [];
  const mult = 1 + (p.happy >= 75 ? 0.15 : 0) + bondXpBonus(p.bond) / 100;
  p.xp += Math.round(amount * mult);
  while (p.xp >= xpToNext(p.level)) {
    p.xp -= xpToNext(p.level);
    p.level++;
    const g = { hp: 4, atk: 1, spa: 1, def: 1, spd: 1 };
    for (const k in g) p.stats[k] += g[k];
    p.maxEnergy = Math.min(energyTrait(s).max, p.maxEnergy + 2);
    ups.push(p.level);
  }
  return ups;
}

export function feed(s, itemId) {
  const it = ITEMS[itemId]; if (!it) return null;
  if (!it.infinite) { if (!s.inventory[itemId]) return null; s.inventory[itemId]--; }
  const p = s.p, fx = it.fx, wasHungry = p.hunger < 50;
  if (fx.hunger) p.hunger = clamp(p.hunger + fx.hunger, 0, 100);
  if (fx.happy) p.happy = clamp(p.happy + fx.happy + (wasHungry ? 4 : 0), 0, 100);
  if (fx.bond) p.bond = clamp(p.bond + fx.bond, 0, 1000);
  if (fx.energy) p.energy = clamp(p.energy + fx.energy, 0, p.maxEnergy);
  if (fx.link) p.link = clamp(p.link + fx.link, 0, 100);
  if (fx.boost) p.boost = (p.boost || 0) + fx.boost;
  let ups = [];
  if (fx.xp) ups = addXp(s, Math.round(xpToNext(p.level) * fx.xp));
  if (fx.xpBoost) p.xpBoost = { mult: fx.xpBoost.mult, n: (p.xpBoost?.n || 0) + fx.xpBoost.n };
  if (wasHungry) p.bond = clamp(p.bond + 2, 0, 1000);
  s.stats.feeds++;
  return { item: it, wasHungry, ups };
}

// Training grades from minigame performance (0..1) and difficulty bonuses.
export const GRADES = [
  { id: 'D', min: 0, mult: 0.5 }, { id: 'C', min: 0.3, mult: 0.75 }, { id: 'B', min: 0.5, mult: 1 },
  { id: 'A', min: 0.68, mult: 1.25 }, { id: 'S', min: 0.82, mult: 1.5 }, { id: 'Perfect', min: 0.94, mult: 1.75 },
];
export const DIFFS = [{ id: 'beginner', n: 'Beginner', bonus: 0 }, { id: 'advanced', n: 'Advanced', bonus: 0.15 }, { id: 'expert', n: 'Expert', bonus: 0.3 }];
export const gradeFor = (perf) => [...GRADES].reverse().find((g) => perf >= g.min) || GRADES[0];

// quality: 0..1 from minigame (0.5 = ok, 1 = perfect).
// opts.mult (grade x difficulty) replaces the quality curve when a graded minigame was played.
export function train(s, kind, quality = 0.6, opts = {}) {
  const t = TRAININGS[kind], p = s.p;
  if (!t || p.energy < TRAIN_COST || p.sleeping) return null;
  p.energy -= TRAIN_COST;
  const fed = p.hunger >= 50 ? 0.15 : 0;
  const happy = p.happy >= 70 ? 0.1 : 0;
  const boost = p.boost > 0 ? 0.5 : 0;
  if (p.boost > 0) p.boost--;
  const q = opts.mult ?? (0.55 + quality * 0.9); // graded: 0.5 .. 2.275, legacy: 0.55 .. 1.45
  const before = { ...p.stats, maxEnergy: p.maxEnergy }, bond0 = p.bond;
  // diminishing returns relative to level so stats keep growing but plateau gently
  const sp = getSpecies(p.species);
  const curve = (stat) => 1 / (1 + Math.max(0, p.stats[stat] - sp.base[stat] * (1 + p.level * 0.12)) / 60);
  const mul = q * (1 + fed + happy + boost);
  const gain = {};
  const main = t.stat === 'hp' ? 3.2 : 1.6;
  const side = t.also === 'hp' ? 1.2 : 0.5;
  gain[t.stat] = Math.max(1, Math.round(main * mul * curve(t.stat) + Math.random() * 0.6));
  gain[t.also] = Math.max(0, Math.round(side * mul * curve(t.also) + Math.random() * 0.5)); // never negative
  for (const k in gain) p.stats[k] += gain[k];
  if (kind === 'endurance') p.maxEnergy = Math.min(energyTrait(s).max, p.maxEnergy + (quality > 0.8 ? 2 : 1));
  p.hunger = clamp(p.hunger - 4, 0, 100);
  p.happy = clamp(p.happy + (quality > 0.8 ? 3 : 1), 0, 100);
  p.bond = clamp(p.bond + 2, 0, 1000);
  p.link = clamp(p.link + 2, 0, 100);
  s.stats.trainings++;
  s.stats['train_' + kind] = (s.stats['train_' + kind] || 0) + 1;
  const xp = 6 + Math.round(quality * 6);
  const ups = addXp(s, xp);
  return { gain, ups, quality, before, after: { ...p.stats, maxEnergy: p.maxEnergy }, fed, happy, xp, bond: p.bond - bond0, energy: p.energy };
}

export function play(s) {
  const p = s.p; if (p.sleeping || p.energy < 5) return null;
  p.energy -= 5;
  p.happy = clamp(p.happy + 12, 0, 100);
  p.bond = clamp(p.bond + 5, 0, 1000);
  p.hunger = clamp(p.hunger - 3, 0, 100);
  return { ups: addXp(s, 3) };
}

export function pet(s) {
  const p = s.p;
  if (p.petCooldown > 0) { p.happy = clamp(p.happy + 1, 0, 100); return { small: true }; }
  p.petCooldown = 20 * 1000;
  p.happy = clamp(p.happy + 5, 0, 100);
  p.bond = clamp(p.bond + 4, 0, 1000);
  s.stats.pets++;
  return { small: false };
}

export function toggleSleep(s) { s.p.sleeping = !s.p.sleeping; return s.p.sleeping; }

// Mood used by the companion + habitat behaviour
export function mood(s) {
  const p = s.p;
  if (p.sleeping) return 'asleep';
  if (p.energy < 15) return 'tired';
  if (p.hunger < 30) return 'peckish';
  if (p.happy >= 80) return 'joyful';
  if (p.happy >= 55) return 'content';
  return 'calm';
}
