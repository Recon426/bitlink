// Original Bitlink roster. Each species has a permanent base (Core) form and a
// tree of temporary Link Evolution forms. `look` drives the procedural sprite generator;
// any form can also be skinned with a user-imported sprite pack (see sprites/importer.js).
//
// req keys: lv, bond, wins, battles, stat:{atk:n,...}, mastery:{formId:level}, arena:rank
// mult: battle multipliers applied to the partner's permanent stats while in the form.

const M2 = (o = {}) => ({ hp: 1.45, atk: 1.4, spa: 1.4, def: 1.4, spd: 1.3, ...o });
const M3 = (o = {}) => ({ hp: 1.9, atk: 1.85, spa: 1.85, def: 1.8, spd: 1.6, ...o });
const M4 = (o = {}) => ({ hp: 2.5, atk: 2.45, spa: 2.45, def: 2.3, spd: 2.0, ...o });

export const SPECIES = [
  {
    id: 'paxmon', name: 'Pax', el: 'light', personality: 'loyal',
    blurb: 'A brave young hawk with a red scarf, sworn to protect its partner.',
    base: { hp: 60, atk: 14, spa: 12, def: 11, spd: 13 },
    moves: ['strike', 'gloria_wing', 'glow_ray', 'guard_pulse'],
    look: { body: 'bird', pal: { b: '#eef0f6', be: '#ffffff', a: '#c8303a', h: '#f0b830', e: '#2a6ad6' }, crest: true, tail: 'feather', wings: 'feather', claws: true },
    forms: [
      { id: 'auralmon', name: 'Aural', stage: 2, from: 'paxmon', branch: 'Aura',
        req: { lv: 5, bond: 80, wins: 2, stat: { atk: 21 } }, mult: M2({ atk: 1.5, spd: 1.45 }),
        moves: ['vortex_breaker', 'divine_talon'], look: { armor: true, pal: { h: '#f0b830' } } },
      { id: 'aurionmon', name: 'Aurion', stage: 3, from: 'auralmon', branch: 'Aura',
        req: { lv: 12, bond: 250, wins: 10, stat: { atk: 40 }, mastery: { auralmon: 2 } }, mult: M3({ spd: 1.85, spa: 1.95 }),
        moves: ['judgment_talon', 'heaven_gale', 'solar_roar'], look: { armor: true, wings: 'angel', horns: 1, pal: { h: '#f0b830' } } },
      { id: 'paxapex', name: 'Dominus', stage: 4, from: 'aurionmon', branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { atk: 68 }, mastery: { aurionmon: 3 } }, mult: M4({ atk: 2.6, def: 2.45 }),
        moves: ['spear_of_sanctis', 'aeternum_break', 'heavens_ascension'], look: { body: 'biped', armor: true, wings: 'angel', horns: 2, glow: '#ffe07a', pal: { h: '#f0b830' } } },
    ],
  },
  {
    id: 'pebble', name: 'Pebble', el: 'earth', personality: 'brave',
    blurb: 'A spiky little striker who never goes anywhere without its stone ball.',
    base: { hp: 62, atk: 15, spa: 10, def: 12, spd: 13 },
    moves: ['strike', 'boulder_kick', 'shell_up'],
    look: { body: 'biped', pal: { b: '#efe0c0', be: '#fff4dc', a: '#7a5534', h: '#3f8f3a', e: '#2f9a4a' }, crest: true, spikes: 3, claws: true },
    forms: [
      { id: 'strikor', name: 'Strikor', stage: 2, from: 'pebble', branch: 'Striker',
        req: { lv: 5, bond: 80, wins: 2, stat: { atk: 21 } }, mult: M2({ atk: 1.55, spd: 1.4 }),
        moves: ['cannon_kick', 'seismic_tackle'], look: { spikes: 4, pal: { h: '#2f7a34' } } },
      { id: 'terravolley', name: 'Terravolley', stage: 3, from: 'strikor', branch: 'Striker',
        req: { lv: 12, bond: 250, wins: 10, stat: { atk: 40 }, mastery: { strikor: 2 } }, mult: M3({ atk: 2.0, def: 1.9 }),
        moves: ['meteor_volley', 'faultline_drive', 'granite_guard'], look: { armor: true, spikes: 4, pal: { h: '#2f7a34' } } },
      { id: 'titanstrike', name: 'Titanstrike', stage: 4, from: 'terravolley', branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { atk: 68 }, mastery: { terravolley: 3 } }, mult: M4({ atk: 2.65, def: 2.4 }),
        moves: ['continental_breaker', 'titan_bicycle', 'final_whistle'], look: { armor: true, spikes: 5, horns: 2, glow: '#ffcf5a', pal: { h: '#2f7a34' } } },
    ],
  },
  {
    id: 'cinder', name: 'Cinder', el: 'fire', personality: 'inventive',
    blurb: 'A small charcoal tinkerer with glowing cracks and a flame on his head, always building something.',
    base: { hp: 66, atk: 15, spa: 13, def: 15, spd: 7 },
    moves: ['strike', 'ember_fist', 'shell_up'],
    look: { body: 'biped', pal: { b: '#3a3436', be: '#5a4c48', a: '#ff7a2b', h: '#ffb02e', e: '#ffd23f' }, crest: true, claws: true, stocky: 1.2 },
    forms: [
      { id: 'ferron', name: 'Ferron', stage: 2, from: 'cinder', branch: 'Forge',
        req: { lv: 5, bond: 80, wins: 2, stat: { def: 21 } }, mult: M2({ def: 1.6, atk: 1.45, spd: 1.1 }),
        moves: ['forge_hammer', 'furnace_blast'], look: { armor: true, pal: { h: '#ff9a2e' } } },
      { id: 'magmaris', name: 'Magmaris', stage: 3, from: 'ferron', branch: 'Forge',
        req: { lv: 12, bond: 250, wins: 10, stat: { def: 40 }, mastery: { ferron: 2 } }, mult: M3({ def: 2.1, atk: 1.95, spd: 1.3 }),
        moves: ['molten_anvil', 'tempered_armor', 'crucible_burst'], look: { armor: true, horns: 2, pal: { h: '#ff9a2e' } } },
      { id: 'forgeheart', name: 'Forgeheart', stage: 4, from: 'magmaris', branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { def: 68 }, mastery: { magmaris: 3 } }, mult: M4({ def: 2.7, atk: 2.55, spa: 2.5, spd: 1.6 }),
        moves: ['genesis_hammer', 'eternal_furnace', 'worldforge'], look: { armor: true, horns: 2, glow: '#ffb02e', pal: { h: '#ffcf5a' } } },
    ],
  },
  {
    id: 'zip', name: 'Zip', el: 'electric', personality: 'energetic',
    blurb: 'A small silver robot with a lightning antenna and a glowing battery heart, always ready for the next challenge.',
    base: { hp: 64, atk: 12, spa: 15, def: 9, spd: 14 },
    // Proposed energy trait (doc recommendation, not final): 300 care-energy cap instead of 200, 25% faster recovery.
    energy: { max: 300, regen: 1.25 },
    moves: ['strike', 'spark_shot', 'focus'],
    look: { body: 'biped', pal: { b: '#e6eaf0', be: '#2b2f38', a: '#22d3ee', h: '#ffd21f', e: '#22e3ff' }, crest: true },
    forms: [
      { id: 'amp', name: 'Amp', stage: 2, from: 'zip', branch: 'Circuit',
        req: { lv: 5, bond: 80, wins: 2, stat: { spa: 21 } }, mult: M2({ spa: 1.55, spd: 1.5, atk: 1.45 }),
        moves: ['volt_punch', 'circuit_dash'], look: { armor: true, claws: true } },
      { id: 'vector', name: 'Vector', stage: 3, from: 'amp', branch: 'Circuit',
        req: { lv: 12, bond: 250, wins: 10, stat: { spa: 40 }, mastery: { amp: 2 } }, mult: M3({ spa: 2.05, spd: 1.95, def: 1.7 }),
        moves: ['rail_pulse', 'thunder_drive', 'static_barrier'], look: { armor: true, horns: 2, pal: { a: '#2ee6ff' } } },
      { id: 'nexus', name: 'Nexus', stage: 4, from: 'vector', branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { spa: 68 }, mastery: { vector: 3 } }, mult: M4({ spa: 2.7, spd: 2.4, def: 2.1 }),
        moves: ['omega_railgun', 'emp_dominion', 'maximum_voltage'], look: { armor: true, horns: 2, wings: 'angel', glow: '#2ee6ff' } },
    ],
  },
  {
    id: 'trio', name: 'Trio', el: 'water', personality: 'adventurous',
    blurb: 'A curious little turquoise Triops with big eyes and a tiny third eye, always poking under rocks for something new.',
    base: { hp: 68, atk: 15, spa: 11, def: 16, spd: 8 },
    moves: ['strike', 'bubble_burst', 'shell_up'],
    look: { body: 'quad', pal: { b: '#3fc6d6', be: '#ffc98a', a: '#1a7fd6', h: '#ff7a2b', e: '#0f1a2a' } },
    forms: [
      { id: 'clawfin', name: 'Clawfin', stage: 2, from: 'trio', branch: 'Tide',
        req: { lv: 5, bond: 80, wins: 2, stat: { def: 21 } }, mult: M2({ def: 1.6, atk: 1.55, spd: 1.15 }),
        moves: ['hydro_claw', 'aqua_jet'], look: { armor: true, claws: true, pal: { b: '#1f5fd6' } } },
      { id: 'crustalon', name: 'Crustalon', stage: 3, from: 'clawfin', branch: 'Tide',
        req: { lv: 12, bond: 250, wins: 10, stat: { def: 40 }, mastery: { clawfin: 2 } }, mult: M3({ def: 2.2, atk: 2.05, spd: 1.3 }),
        moves: ['pressure_crush', 'riptide_cannon', 'abyssal_armor'], look: { armor: true, claws: true, stocky: 1.2, pal: { b: '#1f4fb8' } } },
      { id: 'abyssor', name: 'Abyssor', stage: 4, from: 'crustalon', branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { def: 68 }, mastery: { crustalon: 3 } }, mult: M4({ def: 2.8, atk: 2.65, spd: 1.6 }),
        moves: ['abyssal_crusher', 'abyssal_cannon', 'depth_dominion'], look: { body: 'biped', armor: true, claws: true, glow: '#2ee6ff', pal: { b: '#d8dde6' } } },
    ],
  },
  {
    id: 'nimbus', name: 'Nimbus', el: 'wind', personality: 'freespirited',
    blurb: 'A small floating cloud with big cyan eyes and a swirling blue tail, always drifting toward the next horizon.',
    base: { hp: 63, atk: 12, spa: 14, def: 8, spd: 16 },
    moves: ['strike', 'gust_shot', 'focus'],
    look: { body: 'quad', pal: { b: '#eef3ff', be: '#ffffff', a: '#3a9dff', h: '#7fe6ff', e: '#16d4ff' } },
    forms: [
      { id: 'vortex', name: 'Vortex', stage: 2, from: 'nimbus', branch: 'Skyborn',
        req: { lv: 5, bond: 80, wins: 2, stat: { spd: 21 } }, mult: M2({ spd: 1.6, spa: 1.5, atk: 1.35 }),
        moves: ['cyclone_burst', 'slipstream'], look: { pal: { h: '#f0b830' } } },
      { id: 'zephyr', name: 'Zephyr', stage: 3, from: 'vortex', branch: 'Skyborn',
        req: { lv: 12, bond: 250, wins: 10, stat: { spd: 40 }, mastery: { vortex: 2 } }, mult: M3({ spd: 2.2, spa: 2.0, atk: 1.8, def: 1.6 }),
        moves: ['gale_impact', 'wind_guard', 'jetstream_rush'], look: { body: 'biped', armor: true, pal: { h: '#f0b830' } } },
      { id: 'aetherion', name: 'Aetherion', stage: 4, from: 'zephyr', branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { spd: 68 }, mastery: { zephyr: 3 } }, mult: M4({ spd: 2.8, spa: 2.6, atk: 2.3, def: 2.0 }),
        moves: ['tempest_burst', 'skybreaker', 'sovereign_current'], look: { body: 'biped', armor: true, glow: '#7fe6ff', pal: { h: '#f0b830' } } },
    ],
  },
  {
    id: 'void', name: 'Void', el: 'dark', personality: 'contemplative',
    blurb: 'A tiny floating spark of darkness with violet eyes, orbiting shards and a glowing ring, quietly curious about everything.',
    base: { hp: 64, atk: 12, spa: 16, def: 11, spd: 11 },
    moves: ['strike', 'dark_spark', 'focus'],
    look: { body: 'quad', pal: { b: '#1a1424', be: '#2a2036', a: '#9b3dff', h: '#d27bff', e: '#f3d6ff' } },
    forms: [
      { id: 'singulus', name: 'Singulus', stage: 2, from: 'void', branch: 'Event Horizon',
        req: { lv: 5, bond: 80, wins: 2, stat: { spa: 21 } }, mult: M2({ spa: 1.6, atk: 1.4, def: 1.4 }),
        moves: ['gravity_pulse', 'void_coil'], look: { pal: { h: '#b45cff' } } },
      { id: 'graviton', name: 'Graviton', stage: 3, from: 'singulus', branch: 'Event Horizon',
        req: { lv: 12, bond: 250, wins: 10, stat: { spa: 40 }, mastery: { singulus: 2 } }, mult: M3({ spa: 2.15, atk: 1.85, def: 1.8 }),
        moves: ['gravity_crush', 'dark_matter', 'event_horizon'], look: { armor: true, horns: 2, pal: { h: '#b45cff' } } },
      { id: 'abyssion', name: 'Abyssion', stage: 4, from: 'graviton', branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { spa: 68 }, mastery: { graviton: 3 } }, mult: M4({ spa: 2.8, atk: 2.45, def: 2.3 }),
        moves: ['singularity_collapse', 'spacetime_rupture', 'eternal_horizon'], look: { armor: true, horns: 2, wings: 'angel', glow: '#b45cff', pal: { h: '#ff9a2e' } } },
    ],
  },
  {
    id: 'bud', name: 'Bud', el: 'nature', personality: 'graceful',
    blurb: 'A tiny orchid-mantis nymph with big green eyes and a closed pink bud on its back, affectionate and endlessly curious about little living things.',
    base: { hp: 62, atk: 14, spa: 13, def: 9, spd: 15 },
    moves: ['strike', 'pollen_shot', 'focus'],
    look: { body: 'quad', tail: 'none', pal: { b: '#f4a6c8', be: '#fff4e8', a: '#5fae3a', h: '#ff7fb6', e: '#3fbf5a' } },
    forms: [
      { id: 'petalis', name: 'Petalis', stage: 2, from: 'bud', branch: 'Bloom',
        req: { lv: 5, bond: 80, wins: 2, stat: { spd: 21 } }, mult: M2({ spd: 1.55, atk: 1.45, spa: 1.45, def: 1.3 }),
        moves: ['petal_storm', 'thorn_lash'], look: { spikes: 3, pal: { h: '#e0559a' } } },
      { id: 'florantis', name: 'Florantis', stage: 3, from: 'petalis', branch: 'Bloom',
        req: { lv: 12, bond: 250, wins: 10, stat: { spd: 40 }, mastery: { petalis: 2 } }, mult: M3({ spd: 1.8, atk: 1.95, spa: 1.9, def: 1.65 }),
        moves: ['blossom_blade', 'toxic_pollen', 'floral_recovery'], look: { claws: true, spikes: 4, pal: { h: '#e0559a' } } },
      { id: 'orchidia', name: 'Orchidia', stage: 4, from: 'florantis', branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { spd: 68 }, mastery: { florantis: 3 } }, mult: M4({ spd: 2.25, atk: 2.55, spa: 2.5, def: 2.1 }),
        moves: ['orchid_requiem', 'thousand_petals', 'eternal_blossom'], look: { body: 'biped', claws: true, wings: 'feather', glow: '#ffd36a', pal: { h: '#ffd36a' } } },
    ],
  },
  {
    id: 'embrix', name: 'Embrix', el: 'fire', personality: 'brave',
    blurb: 'A hot-headed little drake who never backs down.',
    base: { hp: 62, atk: 14, spa: 12, def: 10, spd: 10 },
    moves: ['strike', 'ember_shot', 'cinder_claw', 'focus'],
    look: { body: 'biped', pal: { b: '#ff8a2a', be: '#ffe1a8', a: '#c8401a', h: '#fff3dc', e: '#1f9f5a' },
      snout: 1, tail: 'flame', claws: true, marks: 'stripes', ears: 'none' },
    forms: [
      { id: 'pyrorex', name: 'Pyrorex', stage: 2, from: 'embrix', branch: 'Power',
        req: { lv: 5, bond: 80, wins: 2, stat: { atk: 22 } }, mult: M2({ atk: 1.55, def: 1.45 }),
        moves: ['pyro_fang'], look: { horns: 1, crest: true, spikes: 3, stocky: 1.15 } },
      { id: 'cinderwing', name: 'Cinderwing', stage: 2, from: 'embrix', branch: 'Speed',
        req: { lv: 5, bond: 80, wins: 2, stat: { spd: 20 } }, mult: M2({ spd: 1.55, spa: 1.5 }),
        moves: ['ash_gale'], look: { wings: 'bat', ears: 'fin', stocky: 0.9, legLen: 1.2, pal: { a: '#7a2a8a' } } },
      { id: 'magmarex', name: 'Magmarex', stage: 3, from: 'pyrorex', branch: 'Power',
        req: { lv: 12, bond: 250, wins: 10, stat: { atk: 42 }, mastery: { pyrorex: 2 } }, mult: M3({ atk: 2.0, def: 1.95 }),
        moves: ['magma_core'], look: { horns: 2, armor: true, spikes: 4, stocky: 1.2, pal: { h: '#9aa6b2' } } },
      { id: 'blazewyrm', name: 'Blazewyrm', stage: 3, from: 'cinderwing', branch: 'Speed',
        req: { lv: 12, bond: 250, wins: 10, stat: { spd: 40 }, mastery: { cinderwing: 2 } }, mult: M3({ spd: 1.95, spa: 2.0 }),
        moves: ['wyrm_flare'], look: { wings: 'bat', horns: 2, ears: 'fin', spikes: 5, legLen: 1.15, pal: { a: '#7a2a8a' } } },
      { id: 'solarex', name: 'Solarex', stage: 4, from: ['magmarex', 'blazewyrm'], branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { atk: 70 }, mastery: { any: ['magmarex', 'blazewyrm'], lv: 3 } }, mult: M4(),
        moves: ['solar_nova'], look: { horns: 3, armor: true, wings: 'angel', glow: '#ffd04a', crest: true, pal: { h: '#ffcf3a', w: '#fff2c0' } } },
    ],
  },
  {
    id: 'frostail', name: 'Frostail', el: 'water', personality: 'loyal',
    blurb: 'A cool, quiet pup with a fiercely loyal heart.',
    base: { hp: 58, atk: 12, spa: 13, def: 10, spd: 13 },
    moves: ['strike', 'frost_bite', 'snow_howl', 'guard_pulse'],
    look: { body: 'quad', pal: { b: '#8fd6ff', be: '#f2fbff', a: '#2f6fd6', h: '#e9fbff', e: '#3436c9' },
      ears: 'pointy', tail: 'fluffy', snout: 0.8, marks: 'none' },
    forms: [
      { id: 'glacilupe', name: 'Glacilupe', stage: 2, from: 'frostail', branch: 'Power',
        req: { lv: 5, bond: 80, wins: 2, stat: { atk: 20 } }, mult: M2({ atk: 1.5, hp: 1.5 }),
        moves: ['glacier_lance'], look: { mane: true, spikes: 3, stocky: 1.15, marks: 'stripes' } },
      { id: 'rimefox', name: 'Rimefox', stage: 2, from: 'frostail', branch: 'Mind',
        req: { lv: 5, bond: 80, wins: 2, stat: { spa: 21 } }, mult: M2({ spa: 1.6, spd: 1.45 }),
        moves: ['rime_mirage'], look: { ears: 'long', tail: 'fluffy', legLen: 1.15, stocky: 0.9, pal: { a: '#8a6bff' } } },
      { id: 'cryofang', name: 'Cryofang', stage: 3, from: 'glacilupe', branch: 'Power',
        req: { lv: 12, bond: 250, wins: 10, stat: { atk: 40 }, mastery: { glacilupe: 2 } }, mult: M3({ atk: 2.0, hp: 2.0 }),
        moves: ['cryo_crush'], look: { mane: true, armor: true, horns: 2, spikes: 4, stocky: 1.2, pal: { h: '#b9c8d6' } } },
      { id: 'hailseer', name: 'Hailseer', stage: 3, from: 'rimefox', branch: 'Mind',
        req: { lv: 12, bond: 250, wins: 10, stat: { spa: 42 }, mastery: { rimefox: 2 } }, mult: M3({ spa: 2.05, spd: 1.8 }),
        moves: ['hail_oracle'], look: { ears: 'long', wings: 'feather', crest: true, legLen: 1.15, pal: { a: '#8a6bff', w: '#d9f6ff' } } },
      { id: 'aurorwolf', name: 'Aurorwolf', stage: 4, from: ['cryofang', 'hailseer'], branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { spa: 65 }, mastery: { any: ['cryofang', 'hailseer'], lv: 3 } }, mult: M4(),
        moves: ['aurora_veil'], look: { mane: true, armor: true, wings: 'angel', horns: 1, glow: '#9af0ff', pal: { h: '#e8f4ff', w: '#c8f0ff' } } },
    ],
  },
  {
    id: 'voltkit', name: 'Voltkit', el: 'electric', personality: 'mischievous',
    blurb: 'A crackling trickster that loves to dart around.',
    base: { hp: 54, atk: 12, spa: 14, def: 9, spd: 15 },
    moves: ['strike', 'static_snap', 'volt_dash', 'focus'],
    look: { body: 'quad', pal: { b: '#ffd84a', be: '#fff6d6', a: '#3a3a5a', h: '#ffffff', e: '#6a2bd6' },
      ears: 'long', tail: 'bolt', snout: 0.7, marks: 'stripes', stocky: 0.9 },
    forms: [
      { id: 'arclynx', name: 'Arclynx', stage: 2, from: 'voltkit', branch: 'Power',
        req: { lv: 5, bond: 80, wins: 2, stat: { atk: 20 } }, mult: M2({ atk: 1.55, spd: 1.4 }),
        moves: ['arc_slash'], look: { mane: true, spikes: 2, stocky: 1.05, claws: true } },
      { id: 'sparkhare', name: 'Sparkhare', stage: 2, from: 'voltkit', branch: 'Speed',
        req: { lv: 5, bond: 80, wins: 2, stat: { spd: 22 } }, mult: M2({ spd: 1.6, spa: 1.5 }),
        moves: ['spark_storm'], look: { ears: 'long', legLen: 1.3, stocky: 0.85, pal: { a: '#2a7ad6' } } },
      { id: 'stormvixen', name: 'Stormvixen', stage: 3, from: 'arclynx', branch: 'Power',
        req: { lv: 12, bond: 250, wins: 10, stat: { atk: 40 }, mastery: { arclynx: 2 } }, mult: M3({ atk: 2.0, spd: 1.75 }),
        moves: ['tempest_tail'], look: { mane: true, armor: true, spikes: 3, horns: 1, pal: { h: '#3a3a5a' } } },
      { id: 'coilwyrm', name: 'Coilwyrm', stage: 3, from: 'sparkhare', branch: 'Speed',
        req: { lv: 12, bond: 250, wins: 10, stat: { spd: 42 }, mastery: { sparkhare: 2 } }, mult: M3({ spd: 2.0, spa: 2.0 }),
        moves: ['storm_wyrm'], look: { ears: 'long', wings: 'bat', legLen: 1.25, crest: true, pal: { a: '#2a7ad6' } } },
      { id: 'raijora', name: 'Raijora', stage: 4, from: ['stormvixen', 'coilwyrm'], branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { spd: 68 }, mastery: { any: ['stormvixen', 'coilwyrm'], lv: 3 } }, mult: M4(),
        moves: ['raijin_drum'], look: { mane: true, armor: true, wings: 'feather', horns: 2, glow: '#fff07a', pal: { h: '#5a4ad6', w: '#fff6b0' } } },
    ],
  },
  {
    id: 'pebbleon', name: 'Rubblin', el: 'earth', personality: 'stubborn',
    blurb: 'Slow, sturdy and impossible to knock over.',
    base: { hp: 70, atk: 13, spa: 9, def: 15, spd: 7 },
    moves: ['strike', 'pebble_toss', 'shell_up', 'focus'],
    look: { body: 'biped', pal: { b: '#b08a5a', be: '#ead6aa', a: '#6f5a3e', h: '#9aa6b2', e: '#c03030' },
      ears: 'round', tail: 'thick', snout: 0.6, stocky: 1.35, legLen: 0.8, spikes: 2, marks: 'spots' },
    forms: [
      { id: 'bouldrill', name: 'Bouldrill', stage: 2, from: 'pebbleon', branch: 'Power',
        req: { lv: 5, bond: 80, wins: 2, stat: { atk: 20 } }, mult: M2({ atk: 1.55, def: 1.55 }),
        moves: ['drill_horn'], look: { horns: 1, hornLen: 1.6, spikes: 3, claws: true } },
      { id: 'quarrytusk', name: 'Quarrytusk', stage: 2, from: 'pebbleon', branch: 'Guard',
        req: { lv: 5, bond: 80, wins: 2, stat: { def: 24 } }, mult: M2({ def: 1.7, hp: 1.6 }),
        moves: ['quake_tusk'], look: { body: 'quad', horns: 2, spikes: 4, stocky: 1.3 } },
      { id: 'terragon', name: 'Terragon', stage: 3, from: 'bouldrill', branch: 'Power',
        req: { lv: 12, bond: 250, wins: 10, stat: { atk: 40 }, mastery: { bouldrill: 2 } }, mult: M3({ atk: 2.05, def: 2.0 }),
        moves: ['terra_break'], look: { horns: 1, hornLen: 1.8, armor: true, spikes: 4, claws: true } },
      { id: 'monolith', name: 'Monolithan', stage: 3, from: 'quarrytusk', branch: 'Guard',
        req: { lv: 12, bond: 250, wins: 10, stat: { def: 46 }, mastery: { quarrytusk: 2 } }, mult: M3({ def: 2.2, hp: 2.15 }),
        moves: ['grave_lith'], look: { body: 'quad', horns: 2, armor: true, spikes: 5, stocky: 1.35 } },
      { id: 'gaialith', name: 'Gaialith', stage: 4, from: ['terragon', 'monolith'], branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { def: 70 }, mastery: { any: ['terragon', 'monolith'], lv: 3 } }, mult: M4({ def: 2.6 }),
        moves: ['gaia_pillar'], look: { horns: 3, armor: true, spikes: 5, glow: '#ffb84a', crest: true, pal: { h: '#3fd08a' } } },
    ],
  },
  {
    id: 'zephling', name: 'Zephling', el: 'wind', personality: 'free',
    blurb: 'A breezy chick that cannot sit still for long.',
    base: { hp: 52, atk: 11, spa: 13, def: 9, spd: 16 },
    moves: ['strike', 'gust_peck', 'tail_wind', 'guard_pulse'],
    look: { body: 'bird', pal: { b: '#6fe0b0', be: '#f0fff8', a: '#1f8f8f', h: '#ffb02e', e: '#202030' },
      crest: true, tail: 'feather', wings: 'feather' },
    forms: [
      { id: 'galehawk', name: 'Galehawk', stage: 2, from: 'zephling', branch: 'Power',
        req: { lv: 5, bond: 80, wins: 2, stat: { atk: 19 } }, mult: M2({ atk: 1.55, spd: 1.45 }),
        moves: ['gale_talon'], look: { claws: true, crest: true, wings: 'feather', legLen: 1.2 } },
      { id: 'breezewing', name: 'Breezewing', stage: 2, from: 'zephling', branch: 'Mind',
        req: { lv: 5, bond: 80, wins: 2, stat: { spa: 20 } }, mult: M2({ spa: 1.55, hp: 1.5 }),
        moves: ['breeze_song'], look: { crest: true, wings: 'angel', pal: { a: '#ff8ad0', w: '#e0fff2' } } },
      { id: 'cyclornis', name: 'Cyclornis', stage: 3, from: 'galehawk', branch: 'Power',
        req: { lv: 12, bond: 250, wins: 10, stat: { atk: 38 }, mastery: { galehawk: 2 } }, mult: M3({ atk: 2.0, spd: 1.85 }),
        moves: ['cyclone_dive'], look: { claws: true, armor: true, crest: true, wings: 'feather', legLen: 1.2, pal: { h: '#c8d0d8' } } },
      { id: 'tempestra', name: 'Tempestra', stage: 3, from: 'breezewing', branch: 'Mind',
        req: { lv: 12, bond: 250, wins: 10, stat: { spa: 40 }, mastery: { breezewing: 2 } }, mult: M3({ spa: 2.05, hp: 1.95 }),
        moves: ['tempest_aria'], look: { crest: true, wings: 'angel', horns: 1, pal: { a: '#ff8ad0', w: '#e0fff2' } } },
      { id: 'skyrion', name: 'Skyrion', stage: 4, from: ['cyclornis', 'tempestra'], branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { spd: 70 }, mastery: { any: ['cyclornis', 'tempestra'], lv: 3 } }, mult: M4({ spd: 2.3 }),
        moves: ['sky_lance'], look: { claws: true, armor: true, crest: true, wings: 'angel', glow: '#9affd8', pal: { h: '#f0f4ff', w: '#ffffff' } } },
    ],
  },
  {
    id: 'luminpup', name: 'Luminpup', el: 'light', personality: 'gentle',
    blurb: 'A glowing puppy that soothes everyone nearby.',
    base: { hp: 60, atk: 10, spa: 15, def: 11, spd: 11 },
    moves: ['strike', 'glow_ray', 'soothe', 'guard_pulse'],
    look: { body: 'quad', pal: { b: '#fff1d2', be: '#ffffff', a: '#ff9fbd', h: '#ffd54a', e: '#3a8ad6' },
      ears: 'floppy', tail: 'fluffy', wings: 'mini', snout: 0.6, stocky: 0.95 },
    forms: [
      { id: 'halorin', name: 'Halorin', stage: 2, from: 'luminpup', branch: 'Mind',
        req: { lv: 5, bond: 90, wins: 2, stat: { spa: 21 } }, mult: M2({ spa: 1.6 }),
        moves: ['halo_ring'], look: { wings: 'feather', ears: 'floppy', crest: true, pal: { w: '#ffffff' } } },
      { id: 'prismutt', name: 'Prismutt', stage: 2, from: 'luminpup', branch: 'Guard',
        req: { lv: 5, bond: 90, wins: 2, stat: { def: 18 } }, mult: M2({ def: 1.6, hp: 1.55 }),
        moves: ['prism_beam'], look: { armor: true, ears: 'pointy', stocky: 1.1, pal: { h: '#9ad8ff' } } },
      { id: 'seraphound', name: 'Seraphound', stage: 3, from: 'halorin', branch: 'Mind',
        req: { lv: 12, bond: 280, wins: 10, stat: { spa: 42 }, mastery: { halorin: 2 } }, mult: M3({ spa: 2.05 }),
        moves: ['seraph_wing'], look: { wings: 'angel', ears: 'floppy', crest: true, armor: true, pal: { h: '#ffd54a', w: '#ffffff' } } },
      { id: 'radianx', name: 'Radianx', stage: 3, from: 'prismutt', branch: 'Guard',
        req: { lv: 12, bond: 280, wins: 10, stat: { def: 40 }, mastery: { prismutt: 2 } }, mult: M3({ def: 2.1, hp: 2.0 }),
        moves: ['radiant_edge'], look: { armor: true, horns: 1, ears: 'pointy', spikes: 3, stocky: 1.15, pal: { h: '#9ad8ff' } } },
      { id: 'celestior', name: 'Celestior', stage: 4, from: ['seraphound', 'radianx'], branch: 'Apex',
        req: { lv: 22, bond: 600, wins: 25, stat: { spa: 68 }, mastery: { any: ['seraphound', 'radianx'], lv: 3 } }, mult: M4(),
        moves: ['celestial'], look: { armor: true, wings: 'angel', horns: 1, crest: true, glow: '#fff4a0', pal: { h: '#ffd54a', w: '#ffffff' } } },
    ],
  },
  {
    id: 'shadebit', name: 'Shadebit', el: 'dark', personality: 'sly',
    blurb: 'A grinning imp of static and shadow.',
    base: { hp: 55, atk: 14, spa: 14, def: 8, spd: 13 },
    moves: ['strike', 'shade_nip', 'hex_flick', 'focus'],
    look: { body: 'biped', pal: { b: '#5d3d8f', be: '#bba3e3', a: '#e04a8a', h: '#eeeef6', e: '#ff3a3a' },
      ears: 'bigpointy', tail: 'spade', wings: 'mini', horns: 2, hornLen: 0.6, snout: 0.2, stocky: 0.95, claws: true },
    forms: [
      { id: 'nightclaw', name: 'Nightclaw', stage: 2, from: 'shadebit', branch: 'Power',
        req: { lv: 5, bond: 80, wins: 2, stat: { atk: 21 } }, mult: M2({ atk: 1.6 }),
        moves: ['night_claw'], look: { wings: 'bat', horns: 2, hornLen: 1, claws: true, legLen: 1.2, snout: 0.5 } },
      { id: 'hexling', name: 'Hexling', stage: 2, from: 'shadebit', branch: 'Mind',
        req: { lv: 5, bond: 80, wins: 2, stat: { spa: 21 } }, mult: M2({ spa: 1.6, spd: 1.4 }),
        moves: ['curse_mark'], look: { wings: 'bat', ears: 'long', marks: 'spots', pal: { a: '#3ad0c0' } } },
      { id: 'umbrask', name: 'Umbrask', stage: 3, from: 'nightclaw', branch: 'Power',
        req: { lv: 12, bond: 250, wins: 10, stat: { atk: 42 }, mastery: { nightclaw: 2 } }, mult: M3({ atk: 2.05 }),
        moves: ['umbra_rend'], look: { wings: 'bat', horns: 2, hornLen: 1.3, armor: true, spikes: 3, claws: true, legLen: 1.2, snout: 0.5, pal: { h: '#30303a' } } },
      { id: 'grimvex', name: 'Grimvex', stage: 3, from: 'hexling', branch: 'Mind',
        req: { lv: 12, bond: 250, wins: 10, stat: { spa: 42 }, mastery: { hexling: 2 } }, mult: M3({ spa: 2.05, spd: 1.75 }),
        moves: ['grim_hex'], look: { wings: 'bat', ears: 'long', crest: true, horns: 1, marks: 'spots', pal: { a: '#3ad0c0' } } },
      { id: 'voidreign', name: 'Voidreign', stage: 4, from: ['umbrask', 'grimvex'], branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { atk: 68 }, mastery: { any: ['umbrask', 'grimvex'], lv: 3 } }, mult: M4(),
        moves: ['void_crown'], look: { wings: 'bat', horns: 3, hornLen: 1.4, armor: true, crest: true, claws: true, glow: '#c070ff', snout: 0.5, pal: { h: '#1c1c28' } } },
    ],
  },
  {
    id: 'sproutle', name: 'Sproutle', el: 'nature', personality: 'calm',
    blurb: 'A sleepy sprout-lizard that grows with every sunbeam.',
    base: { hp: 64, atk: 11, spa: 13, def: 12, spd: 9 },
    moves: ['strike', 'seed_shot', 'vine_lash', 'guard_pulse'],
    look: { body: 'biped', pal: { b: '#7ccf4a', be: '#f2f8c8', a: '#2f8a3a', h: '#ff7fb0', e: '#7a3a12' },
      ears: 'leaf', tail: 'leaf', snout: 0.8, stocky: 1.05, marks: 'spots' },
    forms: [
      { id: 'thornback', name: 'Thornback', stage: 2, from: 'sproutle', branch: 'Power',
        req: { lv: 5, bond: 80, wins: 2, stat: { atk: 19 } }, mult: M2({ atk: 1.55, def: 1.5 }),
        moves: ['thorn_volley'], look: { spikes: 4, claws: true, stocky: 1.15, ears: 'leaf' } },
      { id: 'bloomtail', name: 'Bloomtail', stage: 2, from: 'sproutle', branch: 'Mind',
        req: { lv: 5, bond: 80, wins: 2, stat: { spa: 20 } }, mult: M2({ spa: 1.6, hp: 1.5 }),
        moves: ['bloom_burst'], look: { crest: true, ears: 'leaf', tail: 'leaf', wings: 'leaf' } },
      { id: 'verdrake', name: 'Verdrake', stage: 3, from: 'thornback', branch: 'Power',
        req: { lv: 12, bond: 250, wins: 10, stat: { atk: 40 }, mastery: { thornback: 2 } }, mult: M3({ atk: 2.0, def: 1.95 }),
        moves: ['verdant_maw'], look: { spikes: 5, claws: true, horns: 2, wings: 'leaf', stocky: 1.2, armor: true, pal: { h: '#8a5a2a' } } },
      { id: 'sporeling', name: 'Sporelord', stage: 3, from: 'bloomtail', branch: 'Mind',
        req: { lv: 12, bond: 250, wins: 10, stat: { spa: 40 }, mastery: { bloomtail: 2 } }, mult: M3({ spa: 2.05, hp: 2.0 }),
        moves: ['spore_field'], look: { crest: true, ears: 'leaf', wings: 'leaf', marks: 'spots', horns: 1, pal: { a: '#c04aa0' } } },
      { id: 'elderwood', name: 'Elderwood', stage: 4, from: ['verdrake', 'sporeling'], branch: 'Apex',
        req: { lv: 22, bond: 550, wins: 25, stat: { def: 62 }, mastery: { any: ['verdrake', 'sporeling'], lv: 3 } }, mult: M4({ hp: 2.7 }),
        moves: ['elder_grove'], look: { spikes: 5, horns: 3, crest: true, armor: true, wings: 'leaf', glow: '#b8ff7a', pal: { h: '#8a5a2a' } } },
    ],
  },
];

export const STAGE_NAMES = ['', 'Core', 'Surge', 'Ascent', 'Apex'];

const _speciesById = Object.fromEntries(SPECIES.map((s) => [s.id, s]));
const _formIndex = {};
for (const s of SPECIES) {
  _formIndex[s.id] = { species: s, form: { id: s.id, name: s.name, stage: 1, from: null, branch: 'Base', mult: { hp: 1, atk: 1, spa: 1, def: 1, spd: 1 }, moves: s.moves, look: {} } };
  for (const f of s.forms) _formIndex[f.id] = { species: s, form: f };
}

export const getSpecies = (id) => _speciesById[id];
// Extra battle-only forms (adventure enemies). Kept out of allFormIds so the LinkDex ignores them.
const _extra = {};
export function registerForm(entry) { _extra[entry.form.id] = entry; }
export const getFormEntry = (formId) => _formIndex[formId] || _extra[formId];
export const allFormIds = () => Object.keys(_formIndex);

// Full look for a form = species look merged with form overrides (palette merged deeply).
export function formLook(formId) {
  const { species, form } = _formIndex[formId];
  const l = { ...species.look, ...form.look };
  l.pal = { ...species.look.pal, ...(form.look?.pal || {}) };
  l.stage = form.stage;
  return l;
}

// Moves available to a form: species base moves + signatures of the path to it.
export function formMoves(formId) {
  const { species, form } = getFormEntry(formId);
  const set = [...species.moves];
  if (form.stage > 1) for (const m of form.moves) if (!set.includes(m)) set.push(m);
  return set;
}
