// Talk when Claude isn't built in (the installed web app, or a viewer without Claude access).
// Apps can't talk to each other on a phone, so this hands the chat over to Claude instead:
// it copies a short "be my Bitlink" message and opens Claude. The chat happens in Claude and
// does not come back into the game (it never changes stats, items or progress).
import { openSheet, closeSheet, toast, esc } from './dom.js';
import { getSpecies, getFormEntry, STAGE_NAMES } from '../data/species.js';
import { ELEMENTS } from '../data/types.js';
import { homeForm } from '../systems/care.js';

// The full game inside Claude (Talk works there with the player's own Claude account).
export const CLAUDE_GAME_URL = 'https://claude.ai/artifact/GVWkZbK8m6kJ3NghEeabdd';

function partnerPrompt(game) {
  const s = game.s, p = s.p, sp = getSpecies(p.species), f = getFormEntry(homeForm(s));
  const mood = p.happy >= 75 ? 'very happy' : p.happy >= 50 ? 'content' : 'a bit down';
  const hungry = p.hunger < 35 ? ' and quite hungry' : '';
  return `Let's play pretend. You are ${p.name}, my Bitlink partner from the game BITLINK: a ${ELEMENTS[sp.el]?.name || ''} element digital creature (${game.formName(homeForm(s))}, ${STAGE_NAMES[f?.form.stage || 1]} stage, level ${p.level}) with a ${sp.personality} personality. ${sp.blurb || ''} Right now you're feeling ${mood}${hungry}. Stay in character, talk to me like my partner would, keep replies short and friendly, and don't invent new game rules, stats, items or creature lore.`;
}

export function talkInClaudeSheet(game) {
  const name = esc(game.s.p.name);
  openSheet(`Talk to ${name}`, `
    <p>Talk needs Claude. On a phone the game can't connect to the Claude app directly, so there are two ways to chat:</p>
    <button class="cta" data-a="chat">Chat with ${name} in Claude</button>
    <p style="font-size:13px;opacity:.8;margin:6px 0 14px">Copies a message that tells Claude to be ${name}, then opens Claude. If the message isn't already filled in, paste it. This chat stays in Claude and doesn't change anything in the game.</p>
    <button class="cta ghost" data-a="full">Play the Claude version (Talk built in)</button>
    <p style="font-size:13px;opacity:.8;margin:6px 0 0">Opens Bitlink inside Claude, where Talk works with your Claude account. It has its own save: use Menu → Settings &amp; backup to move your save across.</p>`,
  (b) => {
    b.querySelector('[data-a=chat]').onclick = async () => {
      const text = partnerPrompt(game);
      try { await navigator.clipboard.writeText(text); toast('Message copied — paste it in Claude if needed.'); } catch {}
      window.open('https://claude.ai/new?q=' + encodeURIComponent(text), '_blank');
      closeSheet();
    };
    b.querySelector('[data-a=full]').onclick = () => { window.open(CLAUDE_GAME_URL, '_blank'); closeSheet(); };
  });
}
