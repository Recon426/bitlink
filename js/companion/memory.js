// Individual companion memory (Layer 3). Lives in the save, separate from species canon.
//  - facts: lasting things learned about the trainer and the relationship (from chat or game
//    milestones). Reviewable, editable and deletable by the player.
//  - s.memory: the rolling log of recent game events (battles, training, evolutions...).
// Only relevant facts are sent to the AI, never the whole history.
import { creature } from '../data/creatures.js';
import { TRAININGS } from '../systems/care.js';

export const CATEGORIES = { preference: 'Preference', interest: 'Interest', fact: 'About you', milestone: 'Milestone', relationship: 'Relationship' };
const MAX_FACTS = 80;

export function store(s) { s.companion ||= { facts: [], nextId: 1 }; s.companion.facts ||= []; s.companion.nextId ||= 1; return s.companion; }
export const facts = (s) => store(s).facts;

const norm = (t) => t.toLowerCase().replace(/[^a-z0-9áéíóúñü ]/g, ' ').replace(/\s+/g, ' ').trim();
export function addFact(s, cat, text, src = 'chat') {
  const m = store(s); text = String(text || '').replace(/\s+/g, ' ').trim().slice(0, 160);
  if (text.length < 3) return null;
  if (!CATEGORIES[cat]) cat = 'fact';
  const n = norm(text);
  const dup = m.facts.find((f) => norm(f.text) === n || (n.length > 12 && (norm(f.text).includes(n) || n.includes(norm(f.text)))));
  if (dup) { if (text.length > dup.text.length) dup.text = text; dup.t = Date.now(); return dup; }
  const f = { id: m.nextId++, cat, text, t: Date.now(), src };
  m.facts.push(f);
  if (m.facts.length > MAX_FACTS) m.facts.splice(m.facts.findIndex((x) => x.cat !== 'milestone'), 1);
  return f;
}
export function updateFact(s, id, text) { const f = facts(s).find((x) => x.id === id); if (f && text.trim()) { f.text = text.trim().slice(0, 160); f.t = Date.now(); } }
export function deleteFact(s, id) { const m = store(s); m.facts = m.facts.filter((x) => x.id !== id); }
export function clearFacts(s) { store(s).facts = []; }

// Facts most relevant to the current message: keyword overlap + category + recency.
const STOP = new Set('the and you your are was were what when where which with that this have has for not but can about from they them their there then than just like into will would could should our out how why who its it\'s i\'m dont don\'t been very much more some any all'.split(' '));
const words = (t) => norm(t).split(' ').filter((w) => w.length > 2 && !STOP.has(w));
export function relevant(s, query = '', n = 8) {
  const q = new Set(words(query)), now = Date.now();
  return facts(s).map((f) => {
    const w = words(f.text); const hit = w.filter((x) => q.has(x) || [...q].some((y) => y.length > 4 && (x.startsWith(y.slice(0, 5)) || y.startsWith(x.slice(0, 5))))).length;
    const score = hit * 3 + (f.cat === 'preference' ? 1.5 : f.cat === 'relationship' ? 1 : 0) + Math.max(0, 1 - (now - f.t) / (30 * 864e5));
    return { f, score };
  }).sort((a, b) => b.score - a.score).slice(0, n).map((x) => x.f);
}

// Human-readable recent game events, only from what actually happened.
export function recentEvents(s, n = 10) {
  const name = (id) => creature(id)?.name || id;
  const fmt = { trained: (d) => `did ${TRAININGS[d]?.game || d} training`, fed: (d) => `ate ${d}`, levelup: (d) => `reached level ${d}`, unlocked: (d) => `unlocked the ${name(d)} form`,
    won: (d) => `won a battle against ${name(d)}`, lost: (d) => `lost a battle to ${name(d)}`, talked: () => 'chatted together', evolved: (d) => `evolved into ${name(d)} in battle` };
  const ago = (t) => { const m = (Date.now() - t) / 6e4; return m < 60 ? `${Math.max(1, Math.round(m))} min ago` : m < 1440 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} d ago`; };
  return (s.memory || []).filter((e) => fmt[e.type] && e.type !== 'talked').slice(-n).map((e) => `${fmt[e.type](e.detail)} (${ago(e.t)})`);
}

// Pull out "[[remember: category | fact]]" notes the AI may append; returns cleaned text.
export function extractNotes(text) {
  const notes = [];
  const clean = text.replace(/\[\[\s*remember\s*:\s*([a-z]+)\s*\|\s*([^\]]{3,200})\]\]/gi, (_, c, t) => { notes.push({ cat: c.toLowerCase(), text: t.trim() }); return ''; })
    .replace(/\[\[[^\]]*$/, '').trim();
  return { clean, notes };
}
