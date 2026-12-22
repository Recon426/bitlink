// Adventure together: the team battle between two phones.
// The host's game is the referee, as in friend battles: both players pick at the same time, the host
// works out the turn (its partner p, my partner a, the foe e) and sends the events and the result.
// The guest's game swaps p and a so each player sees their own partner up front.
import { startCoopBattle, resolveTurn, playerEvoOptions } from '../systems/battle.js';
import { settleBattle } from '../systems/encounters.js';

const LOST = { lost: true }, FORFEIT = { forfeit: true }, QUIT = { quit: true };
const sw = (x) => (x === 'p' ? 'a' : x === 'a' ? 'p' : x);
const mirrorEv = (e) => ({ ...e, who: sw(e.who), tgt: e.tgt && sw(e.tgt), view: e.view ? { p: e.view.a, a: e.view.p, e: e.view.e } : undefined });

export function coopBattle(game, { host, friend, spec, send, onDone }) {
  const s = game.s, B = startCoopBattle(s, friend, spec);
  let theirs = null, waiter = null;
  const wake = (v) => { const w = waiter; waiter = null; if (w) w(v); else theirs = v; };
  return {
    B, friendName: friend.name, glitch: !!spec.glitch, coop: true,
    onMsg(m) {
      if (m.t === 'co_act' && host) wake(m.act);
      else if (m.t === 'co_turn' && !host) wake(m);
      else if (m.t === 'forfeit') { if (waiter) wake(FORFEIT); else game.pvpInterrupt?.('forfeit'); }
    },
    lost() { if (waiter) wake(LOST); else game.pvpInterrupt?.('lost'); },
    async turn(act) {
      if (act.type === 'evolve') { const o = playerEvoOptions(B, s).find((x) => x.id === act.to); act = { ...act, cost: o?.cost, warp: !!o?.warp }; }
      if (!host && act.type !== 'none') send('co_act', { act });
      let got;
      if (host && B.a.hp <= 0) got = { type: 'none' }; // my friend's partner is knocked out: nothing to wait for
      else { got = theirs ?? await new Promise((r) => (waiter = r)); theirs = null; }
      if (got === LOST || got === FORFEIT || got === QUIT) return got;
      if (host) {
        const ev = resolveTurn(B, s, act, Math.random, null, got);
        send('co_turn', { ev: JSON.parse(JSON.stringify([...ev])), st: { p: B.p, a: B.a, e: B.e, over: B.over, winner: B.winner, turn: B.turn, fa: B.formTurnsA } });
        return ev;
      }
      const st = got.st;
      Object.assign(B.p, st.a, { side: 'p' }); Object.assign(B.a, st.p, { side: 'a' }); Object.assign(B.e, st.e, { side: 'e' });
      B.over = st.over; B.winner = st.winner; B.turn = st.turn; B.formTurns = st.fa || {};
      const ev = got.ev.map(mirrorEv);
      for (const e of ev) {
        if (e.t === 'evolve' && e.who === 'p') B.evolved = true;
        if (e.t === 'item' && e.who === 'p' && s.inventory[e.item] > 0) { s.inventory[e.item]--; B.items++; } // my item, spent here
      }
      return ev;
    },
    forfeit() { send('forfeit'); },
    quit() { if (waiter) wake(QUIT); },
    settle: (s, b) => settleBattle(s, b), // normal adventure rewards for each player
    done() { onDone?.(); },
  };
}
