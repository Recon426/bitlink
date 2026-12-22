// Move definitions.
// k: 'p' physical | 's' special | 'x' support
// p: power, c: SP cost, acc: accuracy (0-1), fx: effect
// fx: { st: statusId, ch: chance } | { buff: stat, v: stages, self: true } | { heal: fraction } | { debuff: stat, v }
export const MOVES = {
  strike:      { n: 'Strike',        k: 'p', p: 24, c: 0,  el: 'neutral', acc: 0.98 },
  guard_pulse: { n: 'Guard Pulse',   k: 'x', p: 0,  c: 6,  el: 'neutral', acc: 1, fx: { buff: 'def', v: 1, self: true } },
  focus:       { n: 'Focus',         k: 'x', p: 0,  c: 6,  el: 'neutral', acc: 1, fx: { buff: 'atk', v: 1, self: true } },

  // Pax line (light / wind)
  wing_slash:  { n: 'Wing Slash',    k: 'p', p: 36, c: 8,  el: 'wind', acc: 0.97 },
  aura_talon:  { n: 'Aura Talon',    k: 'p', p: 58, c: 16, el: 'light', acc: 0.94, fx: { debuff: 'def', v: 1, ch: 0.3 } },
  gilded_gale: { n: 'Gilded Gale',   k: 's', p: 74, c: 22, el: 'light', acc: 0.94, fx: { st: 'stun', ch: 0.15 } },
  paladin_edge:{ n: 'Paladin Edge',  k: 'p', p: 100,c: 30, el: 'light', acc: 0.93 },
  aegis_wall:  { n: 'Aegis Wall',    k: 'x', p: 0,  c: 12, el: 'light', acc: 1, fx: { buff: 'def', v: 2, self: true } },

  // Pax line signature attacks (animated from the player's own sheet)
  gloria_wing:      { n: 'Gloria Wing',        k: 'p', p: 36,  c: 8,  el: 'light', acc: 0.98, fx: { st: 'weak', ch: 0.15 } },
  vortex_breaker:   { n: 'Vortex Breaker',     k: 's', p: 52,  c: 15, el: 'wind',  acc: 0.95, fx: { st: 'slow', ch: 0.4 } },
  divine_talon:     { n: 'Divine Talon',       k: 'p', p: 58,  c: 16, el: 'light', acc: 0.92, fx: { st: 'stun', ch: 0.2 } },
  judgment_talon:   { n: 'Judgment Talon',     k: 'p', p: 76,  c: 23, el: 'light', acc: 0.92, fx: { debuff: 'def', v: 1, ch: 0.3 } },
  heaven_gale:      { n: 'Heaven Gale',        k: 's', p: 70,  c: 21, el: 'wind',  acc: 0.95, fx: { st: 'slow', ch: 0.4 } },
  solar_roar:       { n: 'Solar Roar',         k: 's', p: 78,  c: 23, el: 'fire',  acc: 0.9,  fx: { st: 'burn', ch: 0.3 } },
  spear_of_sanctis: { n: 'Spear of Sanctis',   k: 's', p: 98,  c: 30, el: 'light', acc: 0.94, fx: { st: 'weak', ch: 0.3 } },
  aeternum_break:   { n: 'Aeternum Break',     k: 'p', p: 100, c: 30, el: 'light', acc: 0.9,  fx: { debuff: 'def', v: 1, ch: 0.25 } },
  heavens_ascension:{ n: "Heaven's Ascension", k: 's', p: 96,  c: 30, el: 'light', acc: 0.94, fx: { heal: 0.15 } },

  // Pebble line (earth) — basic kicks and signature attacks
  boulder_kick:        { n: 'Boulder Kick',       k: 'p', p: 36,  c: 8,  el: 'earth', acc: 0.97, fx: { st: 'stun', ch: 0.12 } },
  // Rock Volley appears on Pebble's sheet but is not yet approved canon: defined, not assigned.
  rock_volley:         { n: 'Rock Volley',        k: 'p', p: 32,  c: 7,  el: 'earth', acc: 0.95, fx: { debuff: 'def', v: 1, ch: 0.2 } },
  cannon_kick:         { n: 'Cannon Kick',        k: 'p', p: 58,  c: 16, el: 'earth', acc: 0.92, fx: { st: 'stun', ch: 0.2 } },
  seismic_tackle:      { n: 'Seismic Tackle',     k: 'p', p: 54,  c: 15, el: 'earth', acc: 0.95, fx: { st: 'slow', ch: 0.35 } },
  meteor_volley:       { n: 'Meteor Volley',      k: 'p', p: 76,  c: 23, el: 'earth', acc: 0.92, fx: { st: 'weak', ch: 0.2 } },
  faultline_drive:     { n: 'Faultline Drive',    k: 'p', p: 72,  c: 21, el: 'earth', acc: 0.95, fx: { debuff: 'def', v: 1, ch: 0.35 } },
  continental_breaker: { n: 'Continental Breaker', k: 'p', p: 100, c: 30, el: 'earth', acc: 0.9,  fx: { debuff: 'def', v: 1, ch: 0.3 } },
  titan_bicycle:       { n: 'Titan Bicycle',      k: 'p', p: 96,  c: 30, el: 'earth', acc: 0.94, fx: { st: 'stun', ch: 0.2 } },
  granite_guard:       { n: 'Granite Guard',      k: 'x', p: 0,   c: 10, el: 'earth', acc: 1, anim: 'guard', fx: { buff: 'def', v: 2, self: true } },
  final_whistle:       { n: 'Final Whistle',      k: 's', p: 98,  c: 30, el: 'earth', acc: 0.92, fx: { st: 'weak', ch: 0.3 } },

  // Nature
  // Bud family (nature). Names are canon; numbers are placeholders balanced against the other families.
  pollen_shot:     { n: 'Pollen Shot',     k: 's', p: 36,  c: 8,  el: 'nature', acc: 0.98, fx: { st: 'poison', ch: 0.15 } },
  petal_storm:     { n: 'Petal Storm',     k: 's', p: 58,  c: 16, el: 'nature', acc: 0.95 },
  thorn_lash:      { n: 'Thorn Lash',      k: 'p', p: 56,  c: 15, el: 'nature', acc: 0.98 },
  blossom_blade:   { n: 'Blossom Blade',   k: 'p', p: 78,  c: 23, el: 'nature', acc: 0.95 },
  toxic_pollen:    { n: 'Toxic Pollen',    k: 's', p: 50,  c: 16, el: 'nature', acc: 0.95, fx: { st: 'poison', ch: 0.5 } },
  floral_recovery: { n: 'Floral Recovery', k: 'x', p: 0,   c: 12, el: 'nature', acc: 1, anim: 'guard', fx: { heal: 0.25 } },
  orchid_requiem:  { n: 'Orchid Requiem',  k: 's', p: 100, c: 32, el: 'nature', acc: 0.92 },
  thousand_petals: { n: 'Thousand Petals', k: 'p', p: 94,  c: 30, el: 'nature', acc: 0.93 },
  eternal_blossom: { n: 'Eternal Blossom', k: 'x', p: 0,   c: 14, el: 'nature', acc: 1, anim: 'guard', fx: { heal: 0.3 } },

  // Dark
  // Void family (dark). Names are canon; numbers are placeholders balanced against the other families.
  dark_spark:           { n: 'Dark Spark',           k: 's', p: 36,  c: 8,  el: 'dark', acc: 0.97, fx: { st: 'weak', ch: 0.15 } },
  gravity_pulse:        { n: 'Gravity Pulse',        k: 's', p: 58,  c: 16, el: 'dark', acc: 0.95, fx: { st: 'slow', ch: 0.3 } },
  void_coil:            { n: 'Void Coil',            k: 's', p: 54,  c: 15, el: 'dark', acc: 0.95, fx: { st: 'weak', ch: 0.35 } },
  gravity_crush:        { n: 'Gravity Crush',        k: 's', p: 76,  c: 23, el: 'dark', acc: 0.93, fx: { st: 'slow', ch: 0.2 } },
  dark_matter:          { n: 'Dark Matter',          k: 's', p: 72,  c: 21, el: 'dark', acc: 0.94, fx: { debuff: 'def', v: 1, ch: 0.35 } },
  event_horizon:        { n: 'Event Horizon',        k: 'x', p: 0,   c: 10, el: 'dark', acc: 1, anim: 'guard', fx: { buff: 'def', v: 2, self: true } },
  singularity_collapse: { n: 'Singularity Collapse', k: 's', p: 100, c: 32, el: 'dark', acc: 0.9,  fx: { st: 'slow', ch: 0.3 } },
  spacetime_rupture:    { n: 'Spacetime Rupture',    k: 's', p: 96,  c: 30, el: 'dark', acc: 0.93, fx: { debuff: 'def', v: 1, ch: 0.3 } },
  eternal_horizon:      { n: 'Eternal Horizon',      k: 'x', p: 0,   c: 14, el: 'dark', acc: 1, anim: 'guard', fx: { heal: 0.3 } },
  // Wind
  // Nimbus family (wind). Names are canon; numbers are placeholders balanced against the other families.
  gust_shot:         { n: 'Gust Shot',         k: 's', p: 36,  c: 8,  el: 'wind', acc: 1,    fx: { st: 'slow', ch: 0.15 } },
  cyclone_burst:     { n: 'Cyclone Burst',     k: 's', p: 58,  c: 16, el: 'wind', acc: 0.95, fx: { st: 'slow', ch: 0.25 } },
  slipstream:        { n: 'Slipstream',        k: 'x', p: 0,   c: 8,  el: 'wind', acc: 1, fx: { buff: 'spd', v: 2, self: true } },
  gale_impact:       { n: 'Gale Impact',       k: 's', p: 76,  c: 23, el: 'wind', acc: 0.94, fx: { debuff: 'def', v: 1, ch: 0.2 } },
  wind_guard:        { n: 'Wind Guard',        k: 'x', p: 0,   c: 10, el: 'wind', acc: 1, anim: 'guard', fx: { buff: 'def', v: 2, self: true } },
  jetstream_rush:    { n: 'Jetstream Rush',    k: 'p', p: 72,  c: 21, el: 'wind', acc: 0.99 },
  tempest_burst:     { n: 'Tempest Burst',     k: 's', p: 100, c: 30, el: 'wind', acc: 0.92, fx: { st: 'slow', ch: 0.3 } },
  skybreaker:        { n: 'Skybreaker',        k: 'p', p: 96,  c: 30, el: 'wind', acc: 0.94, fx: { debuff: 'def', v: 1, ch: 0.3 } },
  sovereign_current: { n: 'Sovereign Current', k: 'x', p: 0,   c: 12, el: 'wind', acc: 1, fx: { buff: 'spd', v: 2, self: true } },
  // Water
  // Trio family (water). Names are canon; numbers are placeholders balanced against the other families.
  bubble_burst:    { n: 'Bubble Burst',    k: 's', p: 36,  c: 8,  el: 'water', acc: 0.97, fx: { debuff: 'spd', v: 1, ch: 0.2 } },
  hydro_claw:      { n: 'Hydro Claw',      k: 'p', p: 58,  c: 16, el: 'water', acc: 0.93, fx: { debuff: 'def', v: 1, ch: 0.2 } },
  aqua_jet:        { n: 'Aqua Jet',        k: 's', p: 54,  c: 15, el: 'water', acc: 0.97 },
  pressure_crush:  { n: 'Pressure Crush',  k: 'p', p: 78,  c: 23, el: 'water', acc: 0.9,  fx: { debuff: 'def', v: 1, ch: 0.3 } },
  riptide_cannon:  { n: 'Riptide Cannon',  k: 's', p: 72,  c: 21, el: 'water', acc: 0.94, fx: { st: 'slow', ch: 0.25 } },
  abyssal_armor:   { n: 'Abyssal Armor',   k: 'x', p: 0,   c: 10, el: 'water', acc: 1, anim: 'guard', fx: { buff: 'def', v: 2, self: true } },
  abyssal_crusher: { n: 'Abyssal Crusher', k: 'p', p: 100, c: 30, el: 'water', acc: 0.9,  fx: { st: 'stun', ch: 0.2 } },
  abyssal_cannon:  { n: 'Abyssal Cannon',  k: 's', p: 96,  c: 30, el: 'water', acc: 0.93 },
  depth_dominion:  { n: 'Depth Dominion',  k: 's', p: 100, c: 32, el: 'water', acc: 0.9,  fx: { st: 'weak', ch: 0.3 } },
  // Electric
  // Zip family (electric). Names are canon; numbers are placeholders balanced against the other families.
  spark_shot:      { n: 'Spark Shot',      k: 's', p: 36,  c: 8,  el: 'electric', acc: 0.97, fx: { st: 'stun', ch: 0.2 } },
  volt_punch:      { n: 'Volt Punch',      k: 'p', p: 58,  c: 16, el: 'electric', acc: 0.93, fx: { st: 'stun', ch: 0.2 } },
  circuit_dash:    { n: 'Circuit Dash',    k: 'p', p: 54,  c: 15, el: 'electric', acc: 0.99 },
  rail_pulse:      { n: 'Rail Pulse',      k: 's', p: 76,  c: 23, el: 'electric', acc: 0.93, fx: { st: 'stun', ch: 0.15 } },
  thunder_drive:   { n: 'Thunder Drive',   k: 'p', p: 72,  c: 21, el: 'electric', acc: 0.97 },
  static_barrier:  { n: 'Static Barrier',  k: 'x', p: 0,   c: 10, el: 'electric', acc: 1, anim: 'guard', fx: { buff: 'def', v: 2, self: true } },
  omega_railgun:   { n: 'Omega Railgun',   k: 's', p: 100, c: 30, el: 'electric', acc: 0.92 },
  emp_dominion:    { n: 'EMP Dominion',    k: 's', p: 90,  c: 28, el: 'electric', acc: 0.94, fx: { debuff: 'spa', v: 1, ch: 0.4 } },
  maximum_voltage: { n: 'Maximum Voltage', k: 's', p: 100, c: 32, el: 'electric', acc: 0.9,  fx: { st: 'stun', ch: 0.3 } },
  // Fire
  // Cinder family (fire). Names are canon; numbers are placeholders balanced against the other families.
  ember_fist:      { n: 'Ember Fist',      k: 'p', p: 36,  c: 8,  el: 'fire', acc: 0.97, fx: { st: 'burn', ch: 0.2 } },
  forge_hammer:    { n: 'Forge Hammer',    k: 'p', p: 58,  c: 16, el: 'fire', acc: 0.92, fx: { st: 'burn', ch: 0.2 } },
  furnace_blast:   { n: 'Furnace Blast',   k: 's', p: 54,  c: 15, el: 'fire', acc: 0.95, fx: { st: 'burn', ch: 0.3 } },
  molten_anvil:    { n: 'Molten Anvil',    k: 'p', p: 76,  c: 23, el: 'fire', acc: 0.9,  fx: { st: 'stun', ch: 0.2 } },
  tempered_armor:  { n: 'Tempered Armor',  k: 'x', p: 0,   c: 10, el: 'fire', acc: 1, anim: 'guard', fx: { buff: 'def', v: 2, self: true } },
  crucible_burst:  { n: 'Crucible Burst',  k: 's', p: 72,  c: 21, el: 'fire', acc: 0.94, fx: { st: 'burn', ch: 0.3 } },
  genesis_hammer:  { n: 'Genesis Hammer',  k: 'p', p: 100, c: 30, el: 'fire', acc: 0.9,  fx: { st: 'burn', ch: 0.3 } },
  eternal_furnace: { n: 'Eternal Furnace', k: 's', p: 96,  c: 30, el: 'fire', acc: 0.94, fx: { st: 'burn', ch: 0.35 } },
  worldforge:      { n: 'Worldforge',      k: 's', p: 100, c: 32, el: 'fire', acc: 0.9,  fx: { debuff: 'def', v: 1, ch: 0.35 } },
  ember_shot:  { n: 'Ember Shot',    k: 's', p: 32, c: 7,  el: 'fire', acc: 0.95, fx: { st: 'burn', ch: 0.2 } },
  cinder_claw: { n: 'Cinder Claw',   k: 'p', p: 40, c: 10, el: 'fire', acc: 0.92 },
  pyro_fang:   { n: 'Pyro Fang',     k: 'p', p: 58, c: 16, el: 'fire', acc: 0.9, fx: { st: 'burn', ch: 0.3 } },
  ash_gale:    { n: 'Ash Gale',      k: 's', p: 54, c: 15, el: 'fire', acc: 0.95, fx: { debuff: 'spd', v: 1, ch: 0.4 } },
  magma_core:  { n: 'Magma Core',    k: 's', p: 76, c: 22, el: 'fire', acc: 0.9, fx: { st: 'burn', ch: 0.35 } },
  wyrm_flare:  { n: 'Wyrm Flare',    k: 'p', p: 74, c: 22, el: 'fire', acc: 0.92 },
  solar_nova:  { n: 'Solar Nova',    k: 's', p: 98, c: 30, el: 'fire', acc: 0.92, fx: { st: 'burn', ch: 0.4 } },

  // Ice
  frost_bite:  { n: 'Frost Bite',    k: 'p', p: 36, c: 8,  el: 'water', acc: 0.95, fx: { st: 'slow', ch: 0.25 } },
  snow_howl:   { n: 'Snow Howl',     k: 's', p: 30, c: 7,  el: 'water', acc: 1, fx: { debuff: 'atk', v: 1, ch: 0.5 } },
  glacier_lance:{n: 'Glacier Lance', k: 'p', p: 58, c: 16, el: 'water', acc: 0.9 },
  rime_mirage: { n: 'Rime Mirage',   k: 's', p: 52, c: 15, el: 'water', acc: 0.95, fx: { st: 'slow', ch: 0.4 } },
  cryo_crush:  { n: 'Cryo Crush',    k: 'p', p: 76, c: 22, el: 'water', acc: 0.9, fx: { st: 'stun', ch: 0.15 } },
  hail_oracle: { n: 'Hail Oracle',   k: 's', p: 72, c: 21, el: 'water', acc: 0.95 },
  aurora_veil: { n: 'Aurora Requiem',k: 's', p: 98, c: 30, el: 'water', acc: 0.92, fx: { st: 'slow', ch: 0.5 } },

  // Thunder
  static_snap: { n: 'Static Snap',   k: 's', p: 32, c: 7,  el: 'electric', acc: 0.95, fx: { st: 'stun', ch: 0.12 } },
  volt_dash:   { n: 'Volt Dash',     k: 'p', p: 38, c: 9,  el: 'electric', acc: 0.97 },
  arc_slash:   { n: 'Arc Slash',     k: 'p', p: 58, c: 16, el: 'electric', acc: 0.92 },
  spark_storm: { n: 'Spark Storm',   k: 's', p: 54, c: 15, el: 'electric', acc: 0.92, fx: { st: 'stun', ch: 0.2 } },
  tempest_tail:{ n: 'Tempest Tail',  k: 'p', p: 76, c: 22, el: 'electric', acc: 0.92 },
  storm_wyrm:  { n: 'Storm Coil',    k: 's', p: 74, c: 22, el: 'electric', acc: 0.92, fx: { st: 'stun', ch: 0.2 } },
  raijin_drum: { n: 'Thunder Drum',  k: 's', p: 98, c: 30, el: 'electric', acc: 0.92, fx: { st: 'stun', ch: 0.25 } },

  // Earth
  pebble_toss: { n: 'Pebble Toss',   k: 'p', p: 34, c: 7,  el: 'earth', acc: 0.95 },
  shell_up:    { n: 'Shell Up',      k: 'x', p: 0,  c: 8,  el: 'earth', acc: 1, fx: { buff: 'def', v: 2, self: true } },
  drill_horn:  { n: 'Drill Horn',    k: 'p', p: 60, c: 16, el: 'earth', acc: 0.9 },
  quake_tusk:  { n: 'Quake Tusk',    k: 'p', p: 54, c: 15, el: 'earth', acc: 0.95, fx: { debuff: 'def', v: 1, ch: 0.4 } },
  terra_break: { n: 'Terra Break',   k: 'p', p: 80, c: 23, el: 'earth', acc: 0.88 },
  grave_lith:  { n: 'Monolith Fall', k: 's', p: 72, c: 21, el: 'earth', acc: 0.92, fx: { st: 'stun', ch: 0.15 } },
  gaia_pillar: { n: 'Gaia Pillar',   k: 'p', p: 100,c: 30, el: 'earth', acc: 0.9 },

  // Wind
  gust_peck:   { n: 'Gust Peck',     k: 'p', p: 34, c: 7,  el: 'wind', acc: 1 },
  tail_wind:   { n: 'Tailwind',      k: 'x', p: 0,  c: 7,  el: 'wind', acc: 1, fx: { buff: 'spd', v: 2, self: true } },
  gale_talon:  { n: 'Gale Talon',    k: 'p', p: 58, c: 16, el: 'wind', acc: 0.95 },
  breeze_song: { n: 'Breeze Song',   k: 's', p: 50, c: 14, el: 'wind', acc: 1, fx: { heal: 0.12 } },
  cyclone_dive:{ n: 'Cyclone Dive',  k: 'p', p: 76, c: 22, el: 'wind', acc: 0.92 },
  tempest_aria:{ n: 'Tempest Aria',  k: 's', p: 72, c: 21, el: 'wind', acc: 0.95, fx: { debuff: 'spd', v: 1, ch: 0.5 } },
  sky_lance:   { n: 'Sky Lance',     k: 'p', p: 98, c: 30, el: 'wind', acc: 0.94 },

  // Light
  glow_ray:    { n: 'Glow Ray',      k: 's', p: 32, c: 7,  el: 'light', acc: 0.97 },
  soothe:      { n: 'Soothe',        k: 'x', p: 0,  c: 10, el: 'light', acc: 1, fx: { heal: 0.25 } },
  halo_ring:   { n: 'Halo Ring',     k: 's', p: 56, c: 16, el: 'light', acc: 0.95 },
  prism_beam:  { n: 'Prism Beam',    k: 's', p: 54, c: 15, el: 'light', acc: 0.95, fx: { debuff: 'def', v: 1, ch: 0.3 } },
  seraph_wing: { n: 'Seraph Wing',   k: 's', p: 74, c: 22, el: 'light', acc: 0.94, fx: { heal: 0.1 } },
  radiant_edge:{ n: 'Radiant Edge',  k: 'p', p: 76, c: 22, el: 'light', acc: 0.92 },
  celestial:   { n: 'Celestial Gate',k: 's', p: 98, c: 30, el: 'light', acc: 0.94 },

  // Dark
  shade_nip:   { n: 'Shade Nip',     k: 'p', p: 34, c: 7,  el: 'dark', acc: 0.97, fx: { st: 'poison', ch: 0.2 } },
  hex_flick:   { n: 'Hex Flick',     k: 's', p: 30, c: 7,  el: 'dark', acc: 0.95, fx: { debuff: 'spa', v: 1, ch: 0.4 } },
  night_claw:  { n: 'Night Claw',    k: 'p', p: 58, c: 16, el: 'dark', acc: 0.92, fx: { st: 'poison', ch: 0.25 } },
  curse_mark:  { n: 'Curse Mark',    k: 's', p: 50, c: 14, el: 'dark', acc: 0.95, fx: { st: 'weak', ch: 0.4 } },
  umbra_rend:  { n: 'Umbra Rend',    k: 'p', p: 78, c: 23, el: 'dark', acc: 0.9 },
  grim_hex:    { n: 'Grim Hex',      k: 's', p: 72, c: 21, el: 'dark', acc: 0.92, fx: { st: 'poison', ch: 0.4 } },
  void_crown:  { n: 'Void Crown',    k: 's', p: 100,c: 30, el: 'dark', acc: 0.9, fx: { st: 'weak', ch: 0.4 } },

  // Nature
  seed_shot:   { n: 'Seed Shot',     k: 's', p: 32, c: 7,  el: 'nature', acc: 0.97 },
  vine_lash:   { n: 'Vine Lash',     k: 'p', p: 36, c: 8,  el: 'nature', acc: 0.95, fx: { st: 'slow', ch: 0.2 } },
  thorn_volley:{ n: 'Thorn Volley',  k: 'p', p: 58, c: 16, el: 'nature', acc: 0.92, fx: { st: 'poison', ch: 0.2 } },
  bloom_burst: { n: 'Bloom Burst',   k: 's', p: 52, c: 15, el: 'nature', acc: 0.95, fx: { heal: 0.12 } },
  verdant_maw: { n: 'Verdant Maw',   k: 'p', p: 76, c: 22, el: 'nature', acc: 0.92 },
  spore_field: { n: 'Spore Field',   k: 's', p: 70, c: 21, el: 'nature', acc: 0.95, fx: { st: 'poison', ch: 0.4 } },
  elder_grove: { n: 'Elder Grove',   k: 's', p: 98, c: 30, el: 'nature', acc: 0.92, fx: { heal: 0.15 } },
  // Corrupted data (adventure enemies only). Names and numbers approved.
  rot_bite:      { n: 'Rot Bite',      k: 'p', p: 32, c: 0,  el: 'nature',   acc: 0.96, fx: { st: 'poison', ch: 0.15 } },
  link_rot:      { n: 'Link Rot',      k: 's', p: 54, c: 14, el: 'nature',   acc: 0.94, fx: { st: 'poison', ch: 0.3 } },
  buffer_wave:   { n: 'Buffer Wave',   k: 's', p: 32, c: 0,  el: 'water',    acc: 0.96, fx: { st: 'slow', ch: 0.2 } },
  pixel_flood:   { n: 'Pixel Flood',   k: 's', p: 56, c: 14, el: 'water',    acc: 0.94 },
  flame_post:    { n: 'Flame Post',    k: 's', p: 32, c: 0,  el: 'fire',     acc: 0.96, fx: { st: 'burn', ch: 0.2 } },
  caps_rage:     { n: 'Caps Rage',     k: 'p', p: 56, c: 14, el: 'fire',     acc: 0.92, fx: { buff: 'atk', v: 1, self: true } },
  ping_spam:     { n: 'Ping Spam',     k: 's', p: 32, c: 0,  el: 'electric', acc: 0.96, fx: { st: 'stun', ch: 0.12 } },
  clickbait_zap: { n: 'Clickbait Zap', k: 'p', p: 56, c: 14, el: 'electric', acc: 0.93 },
  spam_slam:     { n: 'Spam Slam',     k: 'p', p: 34, c: 0,  el: 'earth',    acc: 0.95 },
  package_drop:  { n: 'Package Drop',  k: 'p', p: 56, c: 14, el: 'earth',    acc: 0.9,  fx: { st: 'stun', ch: 0.15 } },
  packet_gust:   { n: 'Packet Gust',   k: 's', p: 32, c: 0,  el: 'wind',     acc: 0.98 },
  desync:        { n: 'Desync',        k: 's', p: 54, c: 14, el: 'wind',     acc: 0.94, fx: { st: 'slow', ch: 0.3 } },
  captcha_flash: { n: 'Captcha Flash', k: 's', p: 32, c: 0,  el: 'light',    acc: 0.96, fx: { st: 'weak', ch: 0.15 } },
  rank_beam:     { n: 'Rank Beam',     k: 's', p: 56, c: 14, el: 'light',    acc: 0.93 },
  null_pointer:  { n: 'Null Pointer',  k: 's', p: 34, c: 0,  el: 'dark',     acc: 0.95, fx: { st: 'weak', ch: 0.15 } },
  dead_link:     { n: 'Dead Link',     k: 'p', p: 56, c: 14, el: 'dark',     acc: 0.92, fx: { st: 'poison', ch: 0.25 } },
  corrupt:       { n: 'Corrupt',       k: 'x', p: 0,  c: 8,  el: 'neutral',  acc: 1, fx: { debuff: 'def', v: 1, ch: 1 } },
  system_crash:  { n: 'System Crash',  k: 's', p: 84, c: 24, el: 'neutral',  acc: 0.9,  fx: { st: 'stun', ch: 0.15 } },
};

export const getMove = (id) => MOVES[id] || MOVES.strike;
// Attack category, as the damage formula in systems/battle.js uses it.
export const MOVE_KIND = {
  p: { n: 'Physical', short: 'Phys', col: '#ff8a5a', how: 'Uses Attack against the target\'s Defense.' },
  s: { n: 'Special', short: 'Spec', col: '#c99bff', how: 'Uses Sp. Atk against the average of the target\'s Defense and Sp. Atk.' },
  x: { n: 'Support', short: 'Support', col: '#7fd8c4', how: 'Deals no damage; boosts, heals or weakens instead.' },
};
export const moveKind = (m) => MOVE_KIND[m.k] || MOVE_KIND.p;
// small coloured label for menus: <span class="mv-kind">Physical</span>
export const kindTag = (m, short = false) => { const k = moveKind(m); return `<span class="mv-kind" style="--kc:${k.col}">${short ? k.short : k.n}</span>`; };
