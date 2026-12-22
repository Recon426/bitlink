// Items, shop stock, habitats, device shells, achievements.
// use: 'care' (habitat) | 'battle' | 'both'
export const ITEMS = {
  meat:      { n: 'Data Meat',      use: 'care',   price: 0,   desc: 'Free, filling, always in stock.', fx: { hunger: 35, happy: 2 }, infinite: true, icon: 'meat' },
  berry:     { n: 'Glow Berry',     use: 'care',   price: 12,  desc: 'Sweet! Big happiness boost.', fx: { hunger: 15, happy: 14, bond: 4 }, icon: 'berry' },
  feast:     { n: 'Bit Feast',      use: 'care',   price: 40,  desc: 'Next 3 trainings give +50%.', fx: { hunger: 60, happy: 6, boost: 3 }, icon: 'feast' },
  tonic:     { n: 'Vigor Tonic',    use: 'care',   price: 30,  desc: 'Restores 50 energy.', fx: { energy: 50 }, icon: 'tonic' },
  disk:      { n: 'Recovery Disk',  use: 'battle', price: 25,  desc: 'Restores 40% HP in battle.', fx: { heal: 0.4 }, icon: 'disk' },
  sp_drink:  { n: 'SP Drink',       use: 'battle', price: 20,  desc: 'Restores 20 SP in battle.', fx: { sp: 20 }, icon: 'drink' },
  link_chip: { n: 'Link Chip',      use: 'both',   price: 45,  desc: 'Restores 40 Link energy.', fx: { link: 40 }, icon: 'chip' },
  cleanse:   { n: 'Patch Cleaner',  use: 'battle', price: 18,  desc: 'Cures status effects.', fx: { cure: true }, icon: 'patch' },
  // Found only in The Net (adventure). PLACEHOLDER names and effects, awaiting approval.
  cookie:        { n: 'Cache Cookie',   use: 'care',   price: 0, net: true, desc: 'A crunchy leftover from a website. Tasty!', fx: { hunger: 25, happy: 8 }, icon: 'cookie' },
  firewall:      { n: 'Firewall',       use: 'battle', price: 0, net: true, desc: 'Sharply raises Defense in battle.', fx: { buff: { def: 2 } }, icon: 'firewall' },
  overclock:     { n: 'Overclock Chip', use: 'battle', price: 0, net: true, desc: 'Raises Attack and Sp. Attack in battle.', fx: { buff: { atk: 1, spa: 1 } }, icon: 'overclock' },
  exp_shard:     { n: 'EXP Shard',      use: 'care',   price: 0, net: true, desc: 'Crystallised experience. Fills 35% of the way to the next level.', fx: { xp: 0.35, happy: 3 }, icon: 'shard' },
  turbo_patch:   { n: 'Turbo Patch',    use: 'care',   price: 0, net: true, desc: 'Double experience from the next 3 battles.', fx: { xpBoost: { mult: 2, n: 3 }, happy: 3 }, icon: 'turbo' },
  restore_point: { n: 'Restore Point',  use: 'battle', price: 0, net: true, desc: 'Restores 75% HP and cures status.', fx: { heal: 0.75, cure: true }, icon: 'restore' },
};

export const SHOP = ['berry', 'feast', 'tonic', 'disk', 'sp_drink', 'link_chip', 'cleanse'];

export const HABITATS = {
  meadow:  { n: 'Byte Meadow',   price: 0,   desc: 'Rolling green fields and data trees.' },
  shore:   { n: 'Pixel Shore',   price: 150, desc: 'A warm beach on the edge of the net.' },
  circuit: { n: 'Circuit City',  price: 300, desc: 'Neon towers humming with code.' },
  tundra:  { n: 'Frost Server',  price: 450, desc: 'Cold, quiet, and full of auroras.' },
};

export const SHELLS = {
  tangerine: { n: 'Tangerine', price: 0,   main: '#ff6b2c', dark: '#c94612', accent: '#ffd23f' },
  ocean:     { n: 'Deep Ocean', price: 120, main: '#1c8ad6', dark: '#0f5a96', accent: '#7cf0ff' },
  sakura:    { n: 'Sakura',     price: 120, main: '#ff8fb8', dark: '#d65a8a', accent: '#fff2a8' },
  onyx:      { n: 'Onyx',       price: 200, main: '#3a3f4a', dark: '#22262e', accent: '#ff5a5a' },
  lime:      { n: 'Lime Rush',  price: 200, main: '#8ad43a', dark: '#5a9a1c', accent: '#2a2a2a' },
  gold:      { n: 'Champion Gold', price: 0, main: '#e8b830', dark: '#a8801a', accent: '#ffffff', unlock: 'arena_champ' },
};

export const ACHIEVEMENTS = [
  { id: 'first_win',   n: 'First victory',        desc: 'Win a battle.',                    reward: 30,  test: (s) => s.stats.wins >= 1 },
  { id: 'train_25',    n: 'Dedicated',            desc: 'Complete 25 training sessions.',   reward: 60,  test: (s) => s.stats.trainings >= 25 },
  { id: 'train_100',   n: 'Relentless',           desc: 'Complete 100 training sessions.',  reward: 200, test: (s) => s.stats.trainings >= 100 },
  { id: 'lv10',        n: 'Growing up',           desc: 'Reach level 10.',                  reward: 80,  test: (s) => s.p.level >= 10 },
  { id: 'lv25',        n: 'Veteran',              desc: 'Reach level 25.',                  reward: 250, test: (s) => s.p.level >= 25 },
  { id: 'evo1',        n: 'First Link',           desc: 'Unlock a Surge form.',             reward: 50,  test: (s) => s.unlocked.some((id) => stageOf(id) >= 2) },
  { id: 'evo3',        n: 'Ascended',             desc: 'Unlock an Ascent form.',           reward: 150, test: (s) => s.unlocked.some((id) => stageOf(id) >= 3) },
  { id: 'evo4',        n: 'Apex',                 desc: 'Unlock an Apex form.',            reward: 400, test: (s) => s.unlocked.some((id) => stageOf(id) >= 4) },
  { id: 'both_paths',  n: 'Two paths',            desc: 'Unlock both Surge branches.',      reward: 120, test: (s) => s.unlocked.filter((id) => stageOf(id) === 2).length >= 2 },
  { id: 'bond_max',    n: 'Inseparable',          desc: 'Reach 1000 bond.',                 reward: 300, test: (s) => s.p.bond >= 1000 },
  { id: 'arena5',      n: 'Contender',            desc: 'Clear arena rank 5.',              reward: 150, test: (s) => s.arena >= 5 },
  { id: 'arena_champ', n: 'Arena champion',       desc: 'Clear all arena ranks.',           reward: 500, test: (s) => s.arena >= 10 },
  { id: 'underdog',    n: 'Underdog',             desc: 'Beat a Surge foe without evolving.', reward: 100, test: (s) => s.flags.underdog },
];

let stageLookup = () => 1;
export function setStageLookup(fn) { stageLookup = fn; }
const stageOf = (id) => stageLookup(id);
