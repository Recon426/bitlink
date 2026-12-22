// Play with friends: connect by code, see each other's partner, battle.
// Adventure together and train together come in later rounds.
import { openSheet, closeSheet, toast, esc } from './dom.js';
import { icon } from './icons.js';
import { portrait } from '../sprites/provider.js';
import { getFormEntry } from '../data/species.js';
import { ELEMENTS } from '../data/types.js';
import { homeForm, addXp, clamp } from '../systems/care.js';
import { checkUnlocks } from '../systems/evolution.js';
import { startFriendBattle, resolveTurn, playerEvoOptions } from '../systems/battle.js';
import { hostGame, joinGame, leave, send, onLink, linkState, cleanCode, PROTO } from '../core/link.js';
import { sfx } from '../core/audio.js';

// PLACEHOLDER rewards for a friendly battle (no bits or items, so it can't be farmed).
export const FRIENDLY = { winXp: 0.6, bondWin: 8, bondLose: 5 };

const F = { phase: 'idle', code: '', friend: null, game: null, waitingAnswer: false, ctl: null, err: '' };
const LOST = { lost: true }, FORFEIT = { forfeit: true }, QUIT = { quit: true };

// ---- what my game tells my friend's game about my partner ----
function mySnap(s) {
  return { name: s.p.name, formId: homeForm(s), level: s.p.level, perm: { ...s.p.stats }, bond: s.p.bond, link: Math.floor(s.p.link), sleeping: !!s.p.sleeping };
}
// a friend's snapshot is checked before it is used: known form, sane numbers
function checkSnap(x) {
  if (!x || typeof x !== 'object' || !getFormEntry(x.formId)) return null;
  const num = (v, lo, hi) => (Number.isFinite(+v) ? clamp(Math.round(+v), lo, hi) : lo);
  const perm = {}; for (const k of ['hp', 'atk', 'spa', 'def', 'spd']) perm[k] = num(x.perm?.[k], 1, 9999);
  return { name: String(x.name || 'Friend').slice(0, 16), formId: x.formId, level: num(x.level, 1, 99), perm, bond: num(x.bond, 0, 1000), link: num(x.link, 0, 100), sleeping: !!x.sleeping };
}

// ---- connection events ----
function wireLink(game) {
  onLink('open', () => { send('hello', { v: PROTO, p: mySnap(game.s) }); });
  onLink('error', (msg) => toast(msg));
  onLink('lost', () => {
    const name = F.friend?.name;
    F.phase = 'idle'; F.friend = null; F.waitingAnswer = false;
    if (F.ctl) F.ctl.lost();
    else { toast(name ? `Lost the connection to ${name}.` : 'Connection lost.'); if (sheetIsMine()) render(); }
  });
  onLink('msg', (m) => {
    switch (m.t) {
      case 'hello': {
        if (m.v !== PROTO) { toast('Your friend has a different version of the game. Both of you: close and reopen the app to update.'); leave(); F.phase = 'idle'; return render(); }
        F.friend = checkSnap(m.p); if (!F.friend) return;
        F.phase = 'lobby'; sfx.tap?.();
        toast(`Connected! ${F.friend.name} is here.`);
        if (game.mode === 'home' && (sheetIsMine() || !document.querySelector('#sheet.open'))) render();
        break;
      }
      case 'snap': { const f = checkSnap(m.p); if (f) { F.friend = f; if (sheetIsMine() && F.phase === 'lobby') render(); } break; }
      case 'challenge': {
        const f = checkSnap(m.p); if (f) F.friend = f;
        const s = game.s;
        if (game.mode !== 'home' || game.locked || F.ctl) return send('answer', { ok: false, why: 'busy' });
        if (s.p.sleeping) return send('answer', { ok: false, why: 'asleep' });
        challengeSheet(game);
        break;
      }
      case 'answer': {
        if (!F.waitingAnswer) return; F.waitingAnswer = false;
        if (!m.ok) { toast(m.why === 'asleep' ? `${F.friend?.name || 'Their partner'} is asleep right now.` : m.why === 'busy' ? 'Your friend is busy. Try again in a moment.' : 'Your friend said not right now.'); return render(); }
        const f = checkSnap(m.p); if (f) F.friend = f;
        startPvp(game);
        break;
      }
      case 'cancel': { if (sheetIsMine('challenge')) { toast('Your friend cancelled the battle.'); render(); } break; }
      case 'bye': break;
      default: F.ctl?.onMsg(m);
    }
  });
}

// our sheets carry a hidden marker, so we never redraw over someone else's sheet (like a battle result)
const mark = (tag) => `<i data-fr="${tag}" hidden></i>`;
const sheetIsMine = (tag) => !!document.querySelector(`#sheet.open #sheet-body [data-fr${tag ? `="${tag}"` : ''}]`);

// ---- sheets ----
export function friendsSheet(game) { F.game = game; wireLink(game); render(); }

function render() {
  const game = F.game; if (!game) return;
  if (F.phase === 'lobby' && F.friend) return lobby(game);
  if (F.phase === 'hosting') {
    openSheet('Play with friends', `${mark('host')}
      <p>Tell your friend this code. They open <b>Play with friends</b> in their game, tap <b>Join</b> and type it in.</p>
      <div style="font:700 40px 'Pixelify Sans',monospace;letter-spacing:8px;text-align:center;margin:14px 0;color:var(--acc)">${esc(F.code)}</div>
      <p style="text-align:center;color:var(--mut)">Waiting for your friend…</p>
      <div class="grid2"><button class="tile" data-a="share"><div class="ic">${icon('send', 'var(--acc)')}</div><div><b>Send code</b><span>Text it to a friend</span></div></button>
      <button class="tile" data-a="stop"><div class="ic">${icon('close', 'var(--acc)')}</div><div><b>Cancel</b></div></button></div>`, (b) => {
      b.onclick = async (e) => {
        const a = e.target.closest('[data-a]')?.dataset.a; if (!a) return;
        if (a === 'stop') { await leave(); F.phase = 'idle'; render(); }
        if (a === 'share') {
          const text = `Play Bitlink with me! Open the game → Menu → Play with friends → Join, and enter code ${F.code}. Don't have it? https://recon426.github.io/bitlink/`;
          if (navigator.share) navigator.share({ text }).catch(() => {}); else navigator.clipboard?.writeText(text).then(() => toast('Copied!'));
        }
      };
    });
    return;
  }
  openSheet('Play with friends', `${mark('start')}
    <p>Battle a friend's Bitlink, phone to phone. Both of you need the game open.</p>
    ${F.err ? `<p style="color:#ff8a8a">${esc(F.err)}</p>` : ''}
    <button class="tile" data-a="host" style="width:100%;margin-bottom:10px"><div class="ic">${icon('net', 'var(--acc)')}</div><div><b>Host a game</b><span>Get a code to give your friend</span></div></button>
    <div class="tile" style="flex-direction:column;align-items:stretch;gap:8px">
      <b>Join a friend</b>
      <input type="text" id="fcode" maxlength="6" autocapitalize="characters" autocomplete="off" spellcheck="false" placeholder="6-letter code" style="text-transform:uppercase;letter-spacing:4px;font-size:22px;text-align:center">
      <button class="cta" data-a="join">Join</button>
    </div>
    <p style="color:var(--mut);font-size:12px;margin-top:12px">Works best on Wi-Fi. Coming soon: adventure together and train together.</p>`, (b) => {
    b.onclick = async (e) => {
      const a = e.target.closest('[data-a]')?.dataset.a; if (!a) return;
      F.err = '';
      if (a === 'host') {
        b.querySelector('[data-a=host] span').textContent = 'Getting a code…';
        try { F.code = await hostGame(); F.phase = 'hosting'; } catch (err) { F.err = String(err); }
        render();
      }
      if (a === 'join') {
        const code = cleanCode(b.querySelector('#fcode').value);
        if (code.length !== 6) { F.err = 'Codes are 6 letters and numbers.'; return render(); }
        const btn = b.querySelector('[data-a=join]'); btn.disabled = true; btn.textContent = 'Connecting…';
        try { await joinGame(code); F.phase = 'joining'; } catch (err) { F.err = String(err); render(); }
      }
    };
  });
}

function lobby(game) {
  const f = F.friend, { form, species } = getFormEntry(f.formId);
  openSheet('Play with friends', `${mark('lobby')}
    <div class="row" style="gap:12px;align-items:center"><span id="fport"></span>
      <div><b style="font-size:18px">${esc(f.name)}</b><div style="color:var(--mut)">${esc(game.formName(f.formId))} · ${esc(ELEMENTS[species.el]?.name || '')} · Lv ${f.level}${f.sleeping ? ' · asleep' : ''}</div>
      <div style="color:var(--mut);font-size:12px">Connected</div></div></div>
    <div class="grid2" style="margin-top:14px">
      <button class="tile" data-a="battle" ${F.waitingAnswer ? 'disabled' : ''}><div class="ic">${icon('battle', 'var(--acc)')}</div><div><b>${F.waitingAnswer ? 'Waiting…' : 'Battle'}</b><span>${F.waitingAnswer ? `Asking ${esc(f.name)}` : 'Partner vs partner'}</span></div></button>
      <button class="tile" disabled><div class="ic">${icon('net', 'var(--acc)')}</div><div><b>Adventure</b><span>Coming soon</span></div></button>
      <button class="tile" disabled><div class="ic">${icon('train', 'var(--acc)')}</div><div><b>Train</b><span>Coming soon</span></div></button>
      <button class="tile" data-a="leave"><div class="ic">${icon('close', 'var(--acc)')}</div><div><b>Leave</b><span>Disconnect</span></div></button>
    </div>
    <p style="color:var(--mut);font-size:12px;margin-top:12px">Friendly battles give experience and bond, not bits or items. Mastery bonuses are off so it's a fair fight.</p>`, (b) => {
    b.querySelector('#fport').replaceWith(portrait(f.formId, 72));
    b.onclick = async (e) => {
      const a = e.target.closest('[data-a]')?.dataset.a; if (!a || e.target.closest('[disabled]')) return;
      if (a === 'leave') { await leave(); F.phase = 'idle'; F.friend = null; render(); }
      if (a === 'battle') {
        if (game.s.p.sleeping) return toast('Your partner is asleep.');
        F.waitingAnswer = true; send('challenge', { p: mySnap(game.s) }); render();
      }
    };
  }, () => { if (F.waitingAnswer) { F.waitingAnswer = false; send('cancel'); } });
}

function challengeSheet(game) {
  const f = F.friend; let answered = false;
  openSheet('Battle challenge!', `${mark('challenge')}
    <div style="text-align:center"><span id="fport"></span><p><b>${esc(f.name)}</b> (Lv ${f.level}) wants to battle!</p></div>
    <div class="grid2"><button class="cta" data-a="yes">Battle!</button><button class="tile" data-a="no" style="justify-content:center"><b>Not now</b></button></div>`, (b) => {
    b.querySelector('#fport').replaceWith(portrait(f.formId, 120));
    b.onclick = (e) => {
      const a = e.target.closest('[data-a]')?.dataset.a; if (!a) return;
      if (a === 'no') { answered = true; send('answer', { ok: false }); closeSheet(); return; }
      if (game.s.p.sleeping) { send('answer', { ok: false, why: 'asleep' }); return toast('Your partner is asleep.'); }
      answered = true; send('answer', { ok: true, p: mySnap(game.s) });
      startPvp(game);
    };
  }, () => { if (!answered) send('answer', { ok: false }); });
}

// ---- the battle itself ----
// The host's game is the referee: both players choose at the same time, the host works out the
// turn with its dice and sends both the events and the result; the guest's game shows them mirrored.
function startPvp(game) {
  const s = game.s, host = linkState().role === 'host', friend = F.friend;
  const B = startFriendBattle(s, friend);
  let theirs = null, waiter = null;
  const wake = (v) => { const w = waiter; waiter = null; if (w) w(v); else theirs = v; };
  const mirror = (x) => (x === 'p' ? 'e' : x === 'e' ? 'p' : x);
  const mirrorEv = (e) => ({ ...e, who: mirror(e.who), view: e.view ? { p: e.view.e, e: e.view.p } : undefined });
  const ctl = {
    B, friendName: friend.name,
    onMsg(m) {
      if (m.t === 'act' && host) wake(m.act);
      else if (m.t === 'turn' && !host) wake(m);
      else if (m.t === 'forfeit') { if (waiter) wake(FORFEIT); else game.pvpInterrupt?.('forfeit'); }
    },
    lost() { if (waiter) wake(LOST); else game.pvpInterrupt?.('lost'); },
    // returns this turn's events from my point of view, or a special result
    async turn(act) {
      if (act.type === 'evolve') { const o = playerEvoOptions(B, s).find((x) => x.id === act.to); act = { ...act, cost: o?.cost, warp: !!o?.warp }; }
      if (!host) send('act', { act });
      const got = theirs ?? await new Promise((r) => (waiter = r)); theirs = null;
      if (got === LOST || got === FORFEIT || got === QUIT) return got;
      if (host) {
        const ev = resolveTurn(B, s, act, Math.random, got);
        send('turn', { ev: JSON.parse(JSON.stringify([...ev])), st: { p: B.p, e: B.e, over: B.over, winner: B.winner, turn: B.turn } });
        return ev;
      }
      const st = got.st;
      Object.assign(B.p, st.e, { side: 'p' }); Object.assign(B.e, st.p, { side: 'e' });
      B.over = st.over; B.winner = mirror(st.winner); B.turn = st.turn;
      const ev = got.ev.map(mirrorEv);
      if (ev.some((e) => e.t === 'evolve' && e.who === 'p')) B.evolved = true;
      return ev;
    },
    forfeit() { send('forfeit'); },
    quit() { if (waiter) wake(QUIT); },
    settle(s, b) {
      const win = b.winner === 'p';
      const xp = win ? Math.round((14 + b.e.level * 5) * FRIENDLY.winXp) : Math.round(6 + b.e.level * 2);
      s.stats.friendBattles = (s.stats.friendBattles || 0) + 1; if (win) s.stats.friendWins = (s.stats.friendWins || 0) + 1;
      const ups = addXp(s, xp), p = s.p;
      p.bond = clamp(p.bond + (win ? FRIENDLY.bondWin : FRIENDLY.bondLose), 0, 1000);
      p.happy = clamp(p.happy + (win ? 6 : 3), 0, 100);
      p.hunger = clamp(p.hunger - 6, 0, 100);
      p.link = b.p.link;
      return { win, xp, bits: 0, ups, mastery: [], unlocked: checkUnlocks(s), arena: null, friend: b.e.name };
    },
    done() { F.ctl = null; send('snap', { p: mySnap(game.s) }); if (linkState().connected && F.friend) setTimeout(() => { if (game.mode === 'home' && !document.querySelector('#sheet.open')) render(); }, 400); },
  };
  F.ctl = ctl; closeSheet();
  game.startBattle('friend', null, { pvp: ctl, theme: 'arena', intro: `${friend.name} sends out ${game.formName(friend.formId)}!` });
}
