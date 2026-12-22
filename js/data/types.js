// BITLINK elemental combat system: the single authoritative source for elements and
// type effectiveness. Battle (player and enemy alike), the LinkDex, the element chart,
// move previews and the AI companions all read from here. Pure data + helpers, no DOM.

// Multipliers live here so they can be rebalanced in one place.
export const COMBAT = { super: 1.5, neutral: 1.0, resist: 0.75, sameElement: 1.1 };

// The eight primary elements, in display order.
export const ELEMENT_IDS = ['fire', 'water', 'nature', 'electric', 'earth', 'wind', 'light', 'dark'];

export const ELEMENTS = {
  fire:     { name: 'Fire',     color: '#ff6a2b', icon: 'flame',    identity: 'Burn, offensive power and sustained damage.' },
  water:    { name: 'Water',    color: '#3a8dff', icon: 'droplet',  identity: 'Recovery, adaptability and balanced combat.' },
  nature:   { name: 'Nature',   color: '#5fcf3a', icon: 'leaf',     identity: 'Healing, regeneration and attrition.' },
  electric: { name: 'Electric', color: '#ffe14a', icon: 'zap',      identity: 'High energy, speed, paralysis and special attacks.' },
  earth:    { name: 'Earth',    color: '#b07a45', icon: 'mountain', identity: 'Physical strength, armor and endurance.' },
  wind:     { name: 'Wind',     color: '#aef2ec', icon: 'spiral',   identity: 'Evasion, mobility and rapid attacks.' },
  light:    { name: 'Light',    color: '#ffe39a', icon: 'sun',      identity: 'Protection, purification and balanced offensive abilities.' },
  dark:     { name: 'Dark',     color: '#a66bff', icon: 'moon',     identity: 'Debuffs, deception and tactical disruption.' },
  // Not a creature element: basic techniques (Strike, Focus, Guard Pulse...) carry no element
  // and are always neutral. It never gets the same-element bonus.
  neutral:  { name: 'Typeless', color: '#c9ced6', icon: null, typeless: true },
};

// Offensive chart: attacking element -> defending primary elements it is strong / weak against.
// Unlisted pairs are neutral. Defensive data is derived from this, never assumed reciprocal.
export const TYPE_CHART = {
  fire:     { strong: ['nature', 'earth'],   weak: ['water', 'wind'] },
  water:    { strong: ['fire', 'earth'],     weak: ['nature', 'electric'] },
  nature:   { strong: ['water', 'electric'], weak: ['fire', 'dark'] },
  electric: { strong: ['water', 'wind'],     weak: ['nature', 'earth'] },
  earth:    { strong: ['electric', 'light'], weak: ['fire', 'water'] },
  wind:     { strong: ['fire', 'dark'],      weak: ['electric', 'light'] },
  light:    { strong: ['dark', 'wind'],      weak: ['earth'] },
  dark:     { strong: ['light', 'nature'],   weak: ['wind'] },
};

export function getTypeMultiplier(moveType, defenderType) {
  const type = TYPE_CHART[moveType];
  if (!type) return COMBAT.neutral;
  if (type.strong.includes(defenderType)) return COMBAT.super;
  if (type.weak.includes(defenderType)) return COMBAT.resist;
  return COMBAT.neutral;
}
export function getElementalModifier(attackerType, moveType, defenderType) {
  const sameTypeBonus = TYPE_CHART[moveType] && attackerType === moveType ? COMBAT.sameElement : 1.0;
  return getTypeMultiplier(moveType, defenderType) * sameTypeBonus;
}
// 'super' | 'resist' | 'neutral' for UI labels.
export function effectiveness(moveType, defenderType) {
  const m = getTypeMultiplier(moveType, defenderType);
  return m > COMBAT.neutral ? 'super' : m < COMBAT.neutral ? 'resist' : 'neutral';
}

// Everything the LinkDex / companions need about one primary element.
// attacksStrong / attacksWeak: how its attacks fare. weakTo / resists: what hits it hard / softly.
export function matchups(el) {
  const c = TYPE_CHART[el] || { strong: [], weak: [] };
  return {
    attacksStrong: c.strong.slice(), attacksWeak: c.weak.slice(),
    weakTo: ELEMENT_IDS.filter((a) => TYPE_CHART[a].strong.includes(el)),
    resists: ELEMENT_IDS.filter((a) => TYPE_CHART[a].weak.includes(el)),
  };
}

export const STATUS = {
  burn:   { name: 'Burn',   color: '#ff7a2b', turns: 3 },
  poison: { name: 'Poison', color: '#b05cff', turns: 4 },
  stun:   { name: 'Stun',   color: '#ffe14a', turns: 1 },
  weak:   { name: 'Weaken', color: '#9aa3ad', turns: 3 },
  slow:   { name: 'Slow',   color: '#7fd8ff', turns: 3 },
};
