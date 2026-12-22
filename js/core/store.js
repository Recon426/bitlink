// Persistent local save. Versioned, with migration and a portable backup code.
export const TEST_MODE = typeof location !== 'undefined' && location.hash === '#test-mode';
const KEY = TEST_MODE ? 'bitlink.share.save.test' : 'bitlink.share.save.v1';
export const SAVE_VERSION = 1;

export function newSave(speciesId, name, base) {
  const now = Date.now();
  return {
    v: SAVE_VERSION, created: now, lastSeen: now, lastTick: now,
    p: {
      species: speciesId, name,
      level: 1, xp: 0,
      stats: { ...base },            // permanent stats (hp = max HP)
      energy: 100, maxEnergy: 100,   // training energy
      hunger: 70,                    // fullness 0-100 (higher = fuller)
      happy: 70, bond: 20, link: 60, // link = evolution energy 0-100
      sleeping: false, boost: 0,
      petCooldown: 0,
    },
    unlocked: [speciesId],           // forms unlocked (base always)
    mastery: {},                     // formId -> points
    inventory: { disk: 2, sp_drink: 1, berry: 2, link_chip: 1 },
    bits: 50,
    arena: 0,                        // highest arena rank cleared
    habitat: 'meadow', habitats: ['meadow'],
    shell: 'tangerine', shells: ['tangerine'],
    stats: { trainings: 0, battles: 0, wins: 0, feeds: 0, pets: 0, evolutions: 0 },
    seen: {}, defeated: {},
    achievements: [],
    flags: {},
    memory: [],                      // companion event log (shared moments the partner remembers)
    chat: [],                        // Talk screen conversation [{role, content, t}]
    companion: { facts: [], nextId: 1 }, // individual memories of this companion (editable by the player)
    dex: {},                         // LinkDex discoveries: formId -> { first, how }
    settings: { sound: true },
    training: { best: {}, level: {} }, // minigame personal bests + unlocked difficulty per game
    packs: {},                       // formId -> {name?, anims:{idle:[ids]...}} ; frames stored in IndexedDB
  };
}

export function load() {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    return migrate(JSON.parse(raw));
  } catch (e) { console.warn('load failed', e); return null; }
}

let pending = null;
let frozen = false; // set by wipe(): nothing may write the save back while the page reloads
export function save(state) {
  if (!state || frozen) return;
  state.lastSeen = Date.now();
  try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { console.warn('save failed', e); }
}
export function saveSoon(state) { clearTimeout(pending); pending = setTimeout(() => save(state), 300); }
// Max-level partner with everything unlocked, for testing.
export function maxSave(speciesId, name, base, forms, extra) {
  const s = newSave(speciesId, name, base);
  const cap = extra.energyMax || 200;
  Object.assign(s.p, { level: 50, xp: 0, energy: cap, maxEnergy: cap, hunger: 100, happy: 100, bond: 1000, link: 100 });
  s.p.stats = { hp: 460, atk: 120, spa: 105, def: 100, spd: 105 };
  s.unlocked = [speciesId, ...forms];
  for (const f of forms) s.mastery[f] = 40;
  s.bits = 99999;
  s.inventory = Object.fromEntries(extra.items.map((k) => [k, 99]));
  s.habitats = [...extra.habitats]; s.shells = [...extra.shells];
  s.stats.wins = 30; s.stats.battles = 30; s.stats.trainings = 100;
  return s;
}
// Test helper: max out the current partner in place (keeps items, habitats, records).
export function maxPartner(s, forms, cap = 200) {
  Object.assign(s.p, { level: 50, xp: 0, energy: cap, maxEnergy: cap, hunger: 100, happy: 100, bond: 1000, link: 100, sleeping: false });
  const st = s.p.stats;
  s.p.stats = { hp: Math.max(st.hp, 460), atk: Math.max(st.atk, 120), spa: Math.max(st.spa, 120), def: Math.max(st.def, 100), spd: Math.max(st.spd, 105) };
  for (const f of forms) { if (!s.unlocked.includes(f)) s.unlocked.push(f); s.mastery[f] = Math.max(s.mastery[f] || 0, 40); }
  s.stats.wins = Math.max(s.stats.wins, 30);
}
export function wipe() { frozen = true; clearTimeout(pending); try { localStorage.removeItem(KEY); } catch {} }

// Forms removed in the Bitlink overhaul -> replacement, and old display names -> new ones.
const GONE = { patamon: 'pebble', angemon: 'pebble', magnaangemon: 'pebble', seraphimon: 'pebble' };
const RENAMED = { Paxmon: 'Pax', Auralmon: 'Aural', Aurionmon: 'Aurion', Dominusmon: 'Dominus', Patamon: 'Pebble', Pebbleon: 'Rubblin' };
function migrate(s) {
  if (!s || typeof s !== 'object' || !s.p) return null;
  if (GONE[s.p.species]) { s.p.species = GONE[s.p.species]; s.flags = { ...(s.flags || {}), movedToPebble: true }; }
  if (RENAMED[s.p.name]) s.p.name = RENAMED[s.p.name];
  if (['flame', 'classicblue', 'crimson', 'crest'].includes(s.frame)) s.frame = 'link'; // old device frames were retired
  if (Array.isArray(s.unlocked)) { s.unlocked = s.unlocked.filter((id) => !GONE[id]); if (!s.unlocked.includes(s.p.species)) s.unlocked.unshift(s.p.species); }
  for (const k of ['mastery', 'seen', 'defeated', 'packs']) if (s[k]) for (const id of Object.keys(GONE)) delete s[k][id];
  const d = newSave(s.p.species, s.p.name, s.p.stats);
  // fill any missing keys from defaults (forward-compatible)
  for (const k of Object.keys(d)) if (s[k] === undefined) s[k] = d[k];
  for (const k of Object.keys(d.p)) if (s.p[k] === undefined) s.p[k] = d.p[k];
  for (const k of Object.keys(d.stats)) if (s.stats[k] === undefined) s.stats[k] = 0;
  s.v = SAVE_VERSION;
  return s;
}

// Backup code: base64 of JSON (UTF-8 safe).
export function exportCode(state) {
  const bytes = new TextEncoder().encode(JSON.stringify(state));
  let bin = ''; bytes.forEach((b) => (bin += String.fromCharCode(b)));
  return 'BL1:' + btoa(bin);
}
export function importCode(code) {
  const c = code.trim().replace(/^BL1:/, '');
  const bin = atob(c);
  const bytes = Uint8Array.from(bin, (ch) => ch.charCodeAt(0));
  const s = migrate(JSON.parse(new TextDecoder().decode(bytes)));
  if (!s) throw new Error('Invalid save code');
  return s;
}
