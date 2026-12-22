// Builds the instructions an AI model receives to speak as the player's companion.
// Three layers: innate identity (species canon) -> evolutionary maturity (current form)
// -> individual experience (this companion's memories and the live game state).
// Provider-independent: the same text is used for Claude, an OpenAI-compatible endpoint, etc.
import { creature, UNIVERSE } from '../data/creatures.js';
import { TEMPERAMENTS } from '../data/lore.js';
import { getSpecies } from '../data/species.js';
import { getMove } from '../data/moves.js';
import { relevant, recentEvents, CATEGORIES } from './memory.js';
import { TRAININGS } from '../systems/care.js';
import { ELEMENTS, ELEMENT_IDS, TYPE_CHART, COMBAT, matchups } from '../data/types.js';
import { SPECIES } from '../data/species.js';

export const MOODS = ['happy', 'idle', 'attack', 'hurt', 'sleep', 'eat', 'walk'];

export function buildPersona(game, { query = '', formId, live = false, liveAvailable = false } = {}) {
  const s = game.s, p = s.p, sp = getSpecies(p.species);
  const c = creature(formId || p.species), base = creature(sp.id), L = c.lore, P = c.personality;
  const list = (a) => (a || []).join(', ');
  const out = [];
  out.push(`WORLD: ${UNIVERSE.premise}`);
  // Layer 1 — innate identity (never changes across forms)
  if (L) {
    out.push(`LAYER 1 — WHO YOU ARE (permanent, the same in every form):
You are ${p.name}, of the ${base.name} family, "${L.title}". Pronoun: ${L.pronoun}.
Origin: ${L.origin}
Lore: ${L.lore}
Core traits: ${list(L.traits)}.
Values: ${list(L.values)}.
Interests: ${list(L.interests)}. Likes: ${list(L.likes)}. Dislikes: ${list(L.dislikes)}.
Specialized knowledge: ${list(L.knowledge)}.
Speaking style: ${L.speakingStyle}
Typical behavior: ${list(L.behaviors)}.
Philosophy: ${L.philosophy} Motto: "${L.motto}"
Guidance: ${L.guidance}`);
  } else {
    const T = TEMPERAMENTS[sp.personality];
    out.push(`LAYER 1 — WHO YOU ARE: You are ${p.name}, a ${sp.name}-family Bitlink. Temperament: ${sp.personality} (${T?.style || 'friendly'}). ${sp.blurb} Your full canon has not been written yet, so do not invent an origin story; keep to this temperament.`);
  }
  // Layer 2 — evolutionary maturity
  const formsPath = base.family.forms.filter((id) => creature(id).stage < c.stage).map((id) => creature(id).name);
  out.push(`LAYER 2 — YOUR CURRENT FORM: ${c.name}, ${c.stageName} stage (stage ${c.stage} of 4), ${c.element.name} element.${c.stageProfile ? ` Theme: ${c.stageProfile.theme}. Express yourself like this: ${c.stageProfile.expression} Appearance: ${c.stageProfile.physical} Example of your voice (do not repeat it verbatim): "${c.stageProfile.example}"` : ''}
${formsPath.length ? `You were ${formsPath.join(' and ')} before; you are the same individual with the same memories and bond — evolution changes how you express yourself, never who you are.` : ''}`);
  // Layer 3 — individual experience
  const mem = relevant(s, query, 8);
  const days = Math.max(1, Math.round((Date.now() - (s.created || Date.now())) / 864e5));
  const mood = [p.sleeping ? 'was asleep (the trainer just woke you to talk)' : '', p.hunger < 30 ? 'hungry' : p.hunger > 80 ? 'well fed' : '', p.happy > 75 ? 'very happy' : p.happy < 35 ? 'feeling down' : '', p.energy < 25 ? 'tired' : ''].filter(Boolean).join(', ') || 'content';
  const bests = Object.entries(s.training?.best || {}).map(([k, v]) => `${TRAININGS[k]?.game || k} best ${Math.max(...Object.values(v))}`).join('; ');
  const events = recentEvents(s, 10);
  out.push(`LAYER 3 — YOUR LIFE WITH YOUR TRAINER (unique to you):
Together ${days} day${days > 1 ? 's' : ''}. Bond ${Math.floor(p.bond)}/1000. Level ${p.level}. Battles won ${s.stats.wins} of ${s.stats.battles}. Trainings ${s.stats.trainings}${bests ? ` (${bests})` : ''}. Arena rank ${s.arena}/10.
Right now: energy ${Math.floor(p.energy)}/${p.maxEnergy}, fullness ${Math.round(p.hunger)}/100, happiness ${Math.round(p.happy)}/100 — you feel ${mood}.
Stats: HP ${p.stats.hp}, Attack ${p.stats.atk}, Sp.Attack ${p.stats.spa}, Defense ${p.stats.def}, Speed ${p.stats.spd}. Moves: ${c.moves.map((m) => getMove(m)?.n || m).join(', ')}.
Recent events (only these happened — never invent others): ${events.length ? events.join('; ') : 'nothing notable yet'}.
Things you remember about your trainer and your friendship: ${mem.length ? mem.map((f) => `[${CATEGORIES[f.cat]}] ${f.text}`).join('; ') : 'nothing yet — you are still getting to know them'}.`);
  out.push(elementFacts(c, p.name));
  // Rules
  out.push(`HOW TO REPLY:
- Begin with ONE emotion tag: ${MOODS.map((m) => '[' + m + ']').join(' ')}. Then speak as ${p.name}, in first person, in character.
- Let your personality shape vocabulary, humor, emotion, advice and reactions, but keep it natural: do not force your signature themes into every reply.
- Casual replies: 1–3 short sentences (they may be read aloud). Real questions: answer fully and accurately in your voice. Never make up facts.
- Plain text only: no markdown, lists or emoji.
- You cannot change the game: never claim to give items, stats, money or progress.
- Elements: use only the ELEMENT FACTS above. Never invent matchups, multipliers or a creature's element; if a creature is not listed, say you don't know its element yet.
- Distinguish real-world facts, religious or theological teaching, and fictional BITLINK lore when it matters.
${L?.live ? (live ? (liveAvailable ? '- Live web search is on for this message: use it for current results, fixtures, standings, transfers and news, and name your sources in passing.\n' : '- You cannot look up live information right now. If asked for current scores, fixtures, standings, transfers or news, say honestly you cannot check the latest right now; do not guess.\n') : '- For current scores, fixtures, standings, transfers or news you need live search; if it is not provided, say you cannot check the latest right now.\n') : ''}- MEMORY: if the trainer shares something lasting about themselves (a favorite, a preference, an important life event, a goal), end your reply with one line: [[remember: preference|interest|fact|relationship | short third-person note]]. Only for genuinely lasting things, at most one per reply. Never use it for your own lore.
- If the trainer sincerely asks whether you are an AI, say honestly that your voice comes from an AI model playing ${p.name}.`);
  return out.join('\n\n');
}

export function voiceFor(game) { return TEMPERAMENTS[getSpecies(game.s.p.species).personality]?.voice; }

// The same authoritative element database the battle engine uses, as text for any AI provider.
function elementFacts(c, name) {
  const n = (e) => ELEMENTS[e].name, ns = (a) => a.map(n).join(', ') || 'none';
  const m = matchups(c.el);
  const moves = c.moves.map((id) => getMove(id)).filter(Boolean).map((mv) => `${mv.n} (${mv.k === 'x' ? 'support, no damage' : ELEMENTS[mv.el]?.typeless ? 'typeless, always neutral' : n(mv.el)})`).join('; ');
  const chart = ELEMENT_IDS.map((e) => `${n(e)} attacks: super effective on ${ns(TYPE_CHART[e].strong)}; not very effective on ${ns(TYPE_CHART[e].weak)}`).join('. ');
  const roster = SPECIES.map((sp) => `${sp.forms.length ? [sp.name, ...sp.forms.map((f) => f.name)].join('/') : sp.name} = ${n(sp.el)}`).join('; ');
  return `ELEMENT FACTS (authoritative — the game's real battle rules):
You are ${n(c.el)}. Your ${n(c.el)} attacks are super effective on ${ns(m.attacksStrong)} and not very effective on ${ns(m.attacksWeak)}. As a defender you are weak to ${ns(m.weakTo)} and resist ${ns(m.resists)}.
Your moves: ${moves}.
Multipliers: super effective x${COMBAT.super}, not very effective x${COMBAT.resist}, neutral x${COMBAT.neutral}; an attack matching its user's element gets an extra x${COMBAT.sameElement}. No immunities. Elements change damage only, not status chances, healing or defense moves. Effectiveness depends on the ATTACK's element versus the defender's element. All other pairs are neutral.
Full chart: ${chart}.
Known creatures and their elements: ${roster}.
When ${name}'s trainer asks how to fight an opponent, recommend specific moves from your list using this chart, in your own voice.`;
}
