// Corrupted data: the enemies of The Net. Not Bitlinks: broken files, spam and lost packets
// that came alive. PLACEHOLDER: names, stats and moves await approval.
import { registerForm } from './species.js';

const B = (hp, atk, spa, def, spd) => ({ hp, atk, spa, def, spd });
export const GLITCHES = [
  // Archive Grove (nature)
  { id: 'g_linkrot', name: 'Linkrot', zone: 'archive_grove', el: 'nature', shape: 'worm', base: B(54, 13, 10, 10, 11), moves: ['rot_bite', 'link_rot', 'corrupt'], blurb: 'A dead hyperlink that rotted into a worm.' },
  { id: 'g_stubling', name: 'Stubling', zone: 'archive_grove', el: 'nature', shape: 'page', base: B(50, 10, 13, 9, 12), moves: ['rot_bite', 'link_rot'], blurb: 'An unfinished page that wanders off looking for its missing paragraphs.' },
  { id: 'g_rotroot', name: 'Rotroot', zone: 'archive_grove', el: 'nature', shape: 'tree', boss: true, base: B(70, 15, 15, 14, 9), moves: ['rot_bite', 'link_rot', 'corrupt', 'system_crash'], blurb: 'Every broken link in the grove feeds its roots.' },
  // Stream Rapids (water)
  { id: 'g_bufferling', name: 'Bufferling', zone: 'stream_rapids', el: 'water', shape: 'blob', ring: true, base: B(58, 10, 13, 11, 9), moves: ['buffer_wave', 'pixel_flood'], blurb: 'A jelly of half-loaded video, forever spinning.' },
  { id: 'g_shoal', name: 'Artifact Shoal', zone: 'stream_rapids', el: 'water', shape: 'swarm', base: B(48, 13, 11, 9, 14), moves: ['buffer_wave', 'pixel_flood', 'corrupt'], blurb: 'Compression artifacts that school together like fish.' },
  { id: 'g_leviathan', name: 'Autoplay Leviathan', zone: 'stream_rapids', el: 'water', shape: 'serpent', kind: 'video', boss: true, base: B(74, 14, 16, 13, 10), moves: ['buffer_wave', 'pixel_flood', 'corrupt', 'system_crash'], blurb: 'It never stops. The next one is already starting.' },
  // Flame Forum (fire)
  { id: 'g_flamebait', name: 'Flamebait', zone: 'flame_forum', el: 'fire', shape: 'bubble', base: B(50, 11, 15, 9, 12), moves: ['flame_post', 'caps_rage'], blurb: 'A post written only to start fights.' },
  { id: 'g_capslock', name: 'Capslock', zone: 'flame_forum', el: 'fire', shape: 'key', base: B(56, 15, 9, 12, 10), moves: ['flame_post', 'caps_rage', 'corrupt'], blurb: 'It cannot lower its voice. It has tried.' },
  { id: 'g_necrothread', name: 'Necrothread', zone: 'flame_forum', el: 'fire', shape: 'tower', kind: 'thread', boss: true, base: B(72, 16, 15, 13, 9), moves: ['flame_post', 'caps_rage', 'corrupt', 'system_crash'], blurb: 'A ten-year-old argument that refuses to die.' },
  // Feed Circuit (electric)
  { id: 'g_notifly', name: 'Notifly', zone: 'feed_circuit', el: 'electric', shape: 'bug', kind: 'badge', base: B(46, 12, 13, 8, 16), moves: ['ping_spam', 'clickbait_zap'], blurb: 'Buzzes until you look at it. Then buzzes more.' },
  { id: 'g_clickbait', name: 'Clickbait', zone: 'feed_circuit', el: 'electric', shape: 'angler', base: B(56, 15, 11, 11, 10), moves: ['ping_spam', 'clickbait_zap', 'corrupt'], blurb: 'Its glowing lure promises something unbelievable.' },
  { id: 'g_scrollwyrm', name: 'Scrollwyrm', zone: 'feed_circuit', el: 'electric', shape: 'serpent', kind: 'cards', boss: true, base: B(72, 15, 16, 12, 12), moves: ['ping_spam', 'clickbait_zap', 'corrupt', 'system_crash'], blurb: 'An endless feed that grew a mouth. It has no bottom.' },
  // Cart Canyon (earth)
  { id: 'g_spamparcel', name: 'Spam Parcel', zone: 'cart_canyon', el: 'earth', shape: 'parcel', base: B(60, 15, 8, 14, 8), moves: ['spam_slam', 'package_drop'], blurb: 'A delivery nobody ordered, with teeth.' },
  { id: 'g_cookiemite', name: 'Cookie Mite', zone: 'cart_canyon', el: 'earth', shape: 'blob', kind: 'cookie', base: B(52, 13, 10, 12, 12), moves: ['spam_slam', 'package_drop', 'corrupt'], blurb: 'It follows you from page to page, remembering everything.' },
  { id: 'g_cartgolem', name: 'Cart Golem', zone: 'cart_canyon', el: 'earth', shape: 'golem', boss: true, base: B(80, 17, 11, 17, 7), moves: ['spam_slam', 'package_drop', 'corrupt', 'system_crash'], blurb: 'Built from every abandoned shopping cart on the Net.' },
  // Cloud Heights (wind)
  { id: 'g_syncwisp', name: 'Sync Wisp', zone: 'cloud_heights', el: 'wind', shape: 'wisp', base: B(48, 10, 15, 9, 15), moves: ['packet_gust', 'desync'], blurb: 'A file stuck syncing forever, spinning in the wind.' },
  { id: 'g_lostpacket', name: 'Lost Packet', zone: 'cloud_heights', el: 'wind', shape: 'page', kind: 'envelope', base: B(50, 13, 11, 10, 14), moves: ['packet_gust', 'desync', 'corrupt'], blurb: 'It forgot where it was being sent.' },
  { id: 'g_stormserver', name: 'Stormserver', zone: 'cloud_heights', el: 'wind', shape: 'cloudboss', boss: true, base: B(72, 13, 17, 13, 12), moves: ['packet_gust', 'desync', 'corrupt', 'system_crash'], blurb: 'An overloaded server that became a storm.' },
  // Beacon Index (light)
  { id: 'g_captchaeye', name: 'Captcha Eye', zone: 'beacon_index', el: 'light', shape: 'eye', kind: 'captcha', base: B(50, 10, 15, 10, 12), moves: ['captcha_flash', 'rank_beam'], blurb: 'Select every square that contains a threat.' },
  { id: 'g_indexmoth', name: 'Index Moth', zone: 'beacon_index', el: 'light', shape: 'bug', kind: 'moth', base: B(48, 13, 12, 9, 15), moves: ['captcha_flash', 'rank_beam', 'corrupt'], blurb: 'Drawn to the brightest result on the page.' },
  { id: 'g_ranksentinel', name: 'Rank Sentinel', zone: 'beacon_index', el: 'light', shape: 'tower', kind: 'results', boss: true, base: B(74, 14, 17, 14, 10), moves: ['captcha_flash', 'rank_beam', 'corrupt', 'system_crash'], blurb: 'It decides what gets seen, and it has decided against you.' },
  // Dead Link Abyss (dark)
  { id: 'g_shade404', name: '404 Shade', zone: 'dead_link_abyss', el: 'dark', shape: 'ghost', base: B(52, 11, 15, 10, 13), moves: ['null_pointer', 'dead_link'], blurb: 'The ghost of a page that was never found.' },
  { id: 'g_popup', name: 'Popup Phantom', zone: 'dead_link_abyss', el: 'dark', shape: 'window', base: B(54, 14, 12, 11, 12), moves: ['null_pointer', 'dead_link', 'corrupt'], blurb: 'Closing it only makes two more.' },
  { id: 'g_null', name: 'The Null', zone: 'dead_link_abyss', el: 'dark', shape: 'eye', kind: 'void', boss: true, scale: 1.5, base: B(78, 16, 18, 14, 11), moves: ['null_pointer', 'dead_link', 'corrupt', 'system_crash'], blurb: 'Where data goes when nothing points to it anymore.' },
];
export const getGlitch = (id) => GLITCHES.find((g) => g.id === String(id).split('@')[0]);
export const isGlitch = (id) => typeof id === 'string' && id.startsWith('g_');
export const randomEl = (rng = Math.random) => Object.keys(EL_MOVES)[Math.floor(rng() * 8)];

// Every enemy rolls a random element per encounter. Its colours and attacks follow that element.
// PLACEHOLDER: the element-to-move table awaits approval.
export const EL_MOVES = {
  nature: ['rot_bite', 'link_rot'], water: ['buffer_wave', 'pixel_flood'], fire: ['flame_post', 'caps_rage'], electric: ['ping_spam', 'clickbait_zap'],
  earth: ['spam_slam', 'package_drop'], wind: ['packet_gust', 'desync'], light: ['captcha_flash', 'rank_beam'], dark: ['null_pointer', 'dead_link'],
};
const BOSS_MULT = { hp: 2.3, atk: 1.6, spa: 1.6, def: 1.5, spd: 1.3 };
const ONE = { hp: 1, atk: 1, spa: 1, def: 1, spd: 1 };
const made = new Set();
// Battle form for an enemy in a given element (kept out of the LinkDex and the partner lists).
export function glitchForm(g, el) {
  const id = g.id + '@' + el;
  if (!made.has(id)) {
    made.add(id);
    const moves = [...EL_MOVES[el], 'corrupt', ...(g.boss ? ['system_crash'] : [])];
    registerForm({
      species: { id, name: g.name, el, moves, base: g.base, forms: [], look: {}, glitch: true },
      form: { id, name: g.name, stage: g.boss ? 3 : 1, from: null, branch: 'Base', mult: g.boss ? BOSS_MULT : ONE, moves: [], look: {} },
    });
  }
  return id;
}
export const variantEl = (formId) => formId.split('@')[1];

// Zone enemy levels sit in a band starting at the zone's unlock level.
export function zoneFoes(zone) {
  const list = GLITCHES.filter((g) => g.zone === zone.id);
  return { normal: list.filter((g) => !g.boss), boss: list.find((g) => g.boss) };
}
export function glitchSpec(g, zone, el, rng = Math.random) {
  const level = g.boss ? zone.unlock + 6 : zone.unlock + 1 + Math.floor(rng() * 4);
  const perm = {}, train = g.boss ? 1.15 : 1.0 + rng() * 0.1;
  for (const k in g.base) perm[k] = Math.round((g.base[k] + (k === 'hp' ? 4 : 1) * (level - 1)) * train);
  return { formId: glitchForm(g, el), name: g.name, level, perm, ai: g.boss ? 0.8 : 0.55 + rng() * 0.2, glitch: true, boss: !!g.boss };
}
