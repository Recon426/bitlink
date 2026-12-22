// Companion "brain": turns game events into what the partner says/feels.
//
// Architecture for future AI integration:
//   - The partner's identity (name, species, personality, memories) lives in the save
//     and in companion/index.js — never inside a provider.
//   - A Brain only produces text from (event, context). ScriptedBrain is the offline default.
//   - Later, an AIBrain (OpenAI / Anthropic / Gemini / local model) can implement the same
//     `respond()` signature, receiving `context` (identity + recent memories + stats).
//     If it fails or is offline, Companion falls back to ScriptedBrain, so gameplay never
//     depends on a network or an AI provider.

export class Brain {
  /** @returns {Promise<string|null>|string|null} */
  respond(event, context) { return null; }
  get id() { return 'none'; }
}

const LINES = {
  greet:   { brave: ['Ready for anything!', "Let's get stronger today!"], loyal: ['You came back. Good.', "I'm right here."], mischievous: ['Boo! Hehe.', 'Did you bring snacks?'], stubborn: ["Hmph. Took you long enough.", "I've been guarding the place."], free: ['Wheee, you\'re back!', 'The wind told me you were coming!'], gentle: ['Welcome home!', 'I missed you so much!'], sly: ['Heh. Miss me?', "I didn't break anything. Probably."], calm: ['Mmm... hello.', 'Nice to see you.'] },
  missed:  { brave: ['You were gone ages! I trained on my own!'], loyal: ['I waited. Every minute.'], mischievous: ['I rearranged everything while you were gone!'], stubborn: ["I wasn't lonely. ...Okay, a little."], free: ['I flew all over! Let me tell you everything!'], gentle: ['I kept your spot warm!'], sly: ['I was not worried. At all.'], calm: ['Long nap. Good to see you.'] },
  pet:     { _: ['Hehe!', 'That tickles!', 'More!', '♪', 'Mmm~'] },
  fed:     { _: ['Yum!', 'Delicious!', 'So good!', 'Munch munch'] },
  full:    { _: ["I'm stuffed...", 'Maybe later?'] },
  train:   { brave: ['Again! Again!', 'I can feel it!'], stubborn: ['Not even sweating.'], gentle: ['I did my best!'], _: ['Getting stronger!', 'Phew!', 'Nice one!'] },
  trainGreat: { _: ['PERFECT!', 'Did you see that?!', 'New record!'] },
  tired:   { _: ['So sleepy...', 'Need... a nap...'] },
  sleep:   { _: ['Zzz...', 'Night night...'] },
  wake:    { _: ['*yawn* Good morning!', 'Fully charged!'] },
  play:    { _: ['Catch!', 'Again!', 'Hahaha!'] },
  levelup: { _: ['I leveled up!', 'Power surging!'] },
  win:     { brave: ['Told you we could do it!'], loyal: ['Together, always.'], _: ['We won!', 'Victory!'] },
  lose:    { _: ["We'll get them next time.", 'I need more training...'] },
  unlock:  { _: ['I feel a new power inside me!', 'Something is awakening...'] },
  idle:    { brave: ['Let\'s battle!', 'Hyah! Hyah!'], loyal: ['...', '*watches you closely*'], mischievous: ['*sneaky giggle*', 'Wanna play tag?'], stubborn: ['*plops down*', 'Hmph.'], free: ['La la la~', 'Look at the clouds!'], gentle: ['What a nice day.', 'I love it here.'], sly: ['*plotting*', 'Heh heh.'], calm: ['*basks in the sun*', 'Peaceful...'] },
  hungry:  { _: ['*tummy rumbles*', 'Snack time?'] },
};

import { LORE } from '../data/lore.js';
const pick = (a) => a[Math.floor(Math.random() * a.length)];
const FAMILY_EVENT = { greet: 'greet', missed: 'greet', train: 'train', trainGreat: 'train', win: 'win', lose: 'lose', idle: 'chat' };

// Offline conversation: a reply chosen from the creature's own dialogue pools by intent.
export function offlineChat(text, ctx) {
  const fam = LORE[ctx.speciesId]?.offline;
  const t = text.toLowerCase();
  const intent = /\b(sad|bad day|tough|hard day|tired|lonely|stress|upset|anxious|worried|scared|cry|hurt|awful)\b/.test(t) ? 'comfort'
    : /^(hi|hey|hello|yo|good (morning|evening|afternoon))\b/.test(t) ? 'greet' : 'chat';
  if (fam?.[intent]) return pick(fam[intent]);
  const set = LINES[intent === 'comfort' ? 'pet' : intent === 'greet' ? 'greet' : 'idle'];
  const pool = set[ctx.personality] || set._ || Object.values(set)[0];
  return pick(pool);
}

export class ScriptedBrain extends Brain {
  get id() { return 'scripted'; }
  respond(event, ctx) {
    // creature-specific lines from the canon database come first
    const fam = LORE[ctx.speciesId]?.offline, key = FAMILY_EVENT[event];
    if (fam?.[key] && (Math.random() < 0.6 || !LINES[event])) return pick(fam[key]);
    const set = LINES[event]; if (!set) return null;
    const pool = set[ctx.personality] || set._ || Object.values(set)[0];
    return pool[Math.floor(Math.random() * pool.length)];
  }
}
