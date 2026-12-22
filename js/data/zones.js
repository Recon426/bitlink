// The Net: adventure zones. Each zone is a generic type of website (never a real brand)
// with a home element. PLACEHOLDER: zone names, unlock levels and blurbs await approval.
// Stops are empty frames for now (battles, pickups, events and bosses get filled in later).

export const ZONES = [
  { id: 'archive_grove', name: 'Archive Grove', el: 'nature', site: 'Wikis & knowledge sites', unlock: 1,
    blurb: 'An ancient forest of page-trees where every branch links to another.' },
  { id: 'stream_rapids', name: 'Stream Rapids', el: 'water', site: 'Video streaming', unlock: 3,
    blurb: 'Rivers of endless video pour past giant screens. Watch out for buffering whirlpools.' },
  { id: 'flame_forum', name: 'Flame Forum', el: 'fire', site: 'Forums & comment sections', unlock: 6,
    blurb: 'Smoldering towers of comment threads. Arguments here burn hot.' },
  { id: 'feed_circuit', name: 'Feed Circuit', el: 'electric', site: 'Social feeds', unlock: 9,
    blurb: 'An endless scroll humming with notifications, likes and static.' },
  { id: 'cart_canyon', name: 'Cart Canyon', el: 'earth', site: 'Online shopping', unlock: 12,
    blurb: 'Canyon walls of stacked packages, carved by rivers of orders.' },
  { id: 'cloud_heights', name: 'Cloud Heights', el: 'wind', site: 'Cloud storage', unlock: 16,
    blurb: 'Floating folders drift on syncing winds high above the Net.' },
  { id: 'beacon_index', name: 'Beacon Index', el: 'light', site: 'Search engines', unlock: 20,
    blurb: 'Towers of ranked results lit by a searching beam that never sleeps.' },
  { id: 'dead_link_abyss', name: 'Dead Link Abyss', el: 'dark', site: '404s, spam & junk folders', unlock: 25,
    blurb: 'Where broken pages fall. Pop-ups lurk in the dark between the links.' },
];
export const getZone = (id) => ZONES.find((z) => z.id === id);

// Points of interest. Enemies are not markers: they roam the rooms.
export const STOPS = {
  cache:  { n: 'Data cache', col: '#ffd23f', glyph: '$' },
  event:  { n: 'Event', col: '#c99bff', glyph: '?' },
  rest:   { n: 'Rest point', col: '#5ef08a', glyph: '+' },
};

// A zone is a small grid of connected rooms (up to 4 wide x 3 tall). Each room is two
// screens wide; you walk left/right off the edges, and through portals to rooms above/below.
export const ROOM_W = 400, COLS = 4, ROWS = 3;
export const roomKey = (c, r) => c + ',' + r;
export function makeLayout(foeIds = [], rng = Math.random, size = 7) {
  const rooms = new Map(), start = roomKey(0, 1);
  const add = (c, r) => rooms.set(roomKey(c, r), { c, r, key: roomKey(c, r), stops: [], foes: [], seed: Math.floor(rng() * 9999) });
  add(0, 1);
  const D = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  let guard = 0;
  while (rooms.size < size && guard++ < 500) {
    const list = [...rooms.values()], from = list[Math.floor(rng() * list.length)], [dc, dr] = D[Math.floor(rng() * 4)];
    const c = from.c + dc, r = from.r + dr;
    if (c >= 0 && c < COLS && r >= 0 && r < ROWS && !rooms.has(roomKey(c, r))) add(c, r);
  }
  // boss room: farthest from the start
  const dist = new Map([[start, 0]]), q = [start];
  while (q.length) { const k = q.shift(), { c, r } = rooms.get(k); for (const [dc, dr] of D) { const n = roomKey(c + dc, r + dr); if (rooms.has(n) && !dist.has(n)) { dist.set(n, dist.get(k) + 1); q.push(n); } } }
  const boss = [...dist.entries()].sort((a, b) => b[1] - a[1])[0][0];
  // scatter stops through the middle rooms
  const kinds = ['cache', 'event', 'cache', 'rest', 'event', 'cache'];
  const mids = [...rooms.keys()].filter((k) => k !== start && k !== boss);
  kinds.forEach((kind, i) => { const room = rooms.get(mids[i % mids.length]); room.stops.push({ kind, x: 70 + Math.floor(rng() * (ROOM_W - 140)), y: 0.2 + rng() * 0.7, done: false }); });
  rooms.get(start).stops.push({ kind: 'rest', x: 150, y: 0.4, done: false });
  // roaming corrupted data: 1-2 per room, 2 guarding the boss room, none at the start
  if (foeIds.length) for (const room of rooms.values()) {
    if (room.key === start) continue;
    const n = room.key === boss ? 2 : 1 + (rng() < 0.5 ? 1 : 0);
    for (let i = 0; i < n; i++) room.foes.push({ gid: foeIds[Math.floor(rng() * foeIds.length)], x: 120 + rng() * 240, y: 0.15 + rng() * 0.7, dir: -1 });
  }
  return { rooms, start, boss };
}

// Loot tables (PLACEHOLDER odds). Caches: bits plus usually an item. Rare items are Net-only.
export const LOOT = { common: ['disk', 'sp_drink', 'cookie', 'cookie', 'berry', 'tonic', 'cleanse', 'exp_shard', 'exp_shard'], rare: ['firewall', 'overclock', 'link_chip', 'restore_point', 'turbo_patch', 'turbo_patch'] };
export function rollLoot(zone, rng = Math.random, rareChance = 0.2) {
  const bits = 8 + zone.unlock * 2 + Math.floor(rng() * 10);
  const r = rng(); let item = null;
  if (r < rareChance) item = LOOT.rare[Math.floor(rng() * LOOT.rare.length)];
  else if (r < 0.8) item = LOOT.common[Math.floor(rng() * LOOT.common.length)];
  return { bits, item };
}
