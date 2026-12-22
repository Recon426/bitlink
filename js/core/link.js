// Friend play: links two phones directly with PeerJS (WebRTC).
// The public PeerJS matchmaking server only introduces the two phones (it sees a random game code,
// never the save); after that, game messages go phone-to-phone, or through PeerJS's relay servers
// when a network blocks direct links. EXTERNAL SERVICE: 0.peerjs.com (free, no account or key).

export const PROTO = 3;                      // bump when friend-play messages change (checked on hello)
const PREFIX = 'bitlink-p1-';                // fixed, so different versions still meet and can say "please update"
const ALPHA = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';

let lib = null, peer = null, conn = null, role = null, closing = false;
const handlers = {};
const emit = (type, data) => handlers[type]?.(data);

export const linkState = () => ({ connected: !!conn?.open, role });
export function onLink(type, fn) { handlers[type] = fn; }
export function offLink(type) { delete handlers[type]; }

function loadLib() {
  if (lib) return lib;
  lib = new Promise((res, rej) => {
    if (window.Peer) return res(window.Peer);
    const sc = document.createElement('script');
    sc.src = new URL('../lib/peerjs.min.js', import.meta.url).href;
    sc.onload = () => (window.Peer ? res(window.Peer) : rej(new Error('lib')));
    sc.onerror = () => { lib = null; rej(new Error('lib')); };
    document.head.appendChild(sc);
  });
  return lib;
}

// Tests can point at a local matchmaking server: ?peerhost=localhost:9000 (local addresses only).
function serverOpts() {
  const h = new URLSearchParams(location.search).get('peerhost');
  if (h && /^(localhost|127\.0\.0\.1):\d+$/.test(h)) { const [host, port] = h.split(':'); return { host, port: +port, path: '/', secure: false }; }
  return {};
}

const newCode = () => Array.from(crypto.getRandomValues(new Uint8Array(6)), (b) => ALPHA[b % ALPHA.length]).join('');
export const cleanCode = (t) => String(t || '').toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 6);

function explain(err) {
  const t = err?.type || '';
  if (t === 'peer-unavailable') return 'No game with that code. Check the code, and make sure your friend is still on the hosting screen.';
  if (t === 'unavailable-id') return 'That code is taken. Try again.';
  if (t === 'browser-incompatible') return 'This browser can’t do friend play. Use Safari or Chrome.';
  return 'Couldn’t reach the friend-play service. Check your internet connection. (Friend play works in the installed app, not inside Claude.)';
}

function wire(c) {
  conn = c;
  c.on('data', (m) => { if (m && typeof m === 'object' && typeof m.t === 'string') emit('msg', m); });
  c.on('close', () => { if (conn === c) { conn = null; if (!closing) emit('lost'); } });
  c.on('error', () => {});
}

function makePeer(Peer, id) {
  return new Promise((res, rej) => {
    const p = id ? new Peer(id, serverOpts()) : new Peer(serverOpts());
    const t = setTimeout(() => { p.destroy(); rej({ type: 'network' }); }, 12000);
    p.on('open', () => { clearTimeout(t); res(p); });
    p.on('error', (e) => { clearTimeout(t); if (!p.open) { p.destroy(); rej(e); } else emit('error', explain(e)); });
  });
}

// Host: make a code and wait for a friend. Resolves with the code; 'open' fires when they join.
export async function hostGame() {
  await leave(); closing = false;
  const Peer = await loadLib().catch(() => { throw explain({}); });
  for (let i = 0; i < 3; i++) {
    const code = newCode();
    try { peer = await makePeer(Peer, PREFIX + code); }
    catch (e) { if (e?.type === 'unavailable-id') continue; throw explain(e); }
    role = 'host';
    peer.on('connection', (c) => {
      if (conn?.open) { c.on('open', () => { c.send({ t: 'busy' }); setTimeout(() => c.close(), 300); }); return; }
      c.on('open', () => { wire(c); emit('open'); });
    });
    peer.on('disconnected', () => { if (!closing && peer && !peer.destroyed) peer.reconnect(); });
    return code;
  }
  throw explain({ type: 'unavailable-id' });
}

// Join a friend's code.
export async function joinGame(code) {
  await leave(); closing = false;
  const Peer = await loadLib().catch(() => { throw explain({}); });
  try { peer = await makePeer(Peer); } catch (e) { throw explain(e); }
  role = 'guest';
  return new Promise((res, rej) => {
    const c = peer.connect(PREFIX + cleanCode(code), { reliable: true });
    const t = setTimeout(() => { rej(explain({ type: 'peer-unavailable' })); leave(); }, 15000);
    peer.on('error', (e) => { clearTimeout(t); rej(explain(e)); leave(); });
    c.on('data', (m) => { if (m?.t === 'busy') { clearTimeout(t); rej('Your friend is already playing with someone else.'); leave(); } });
    c.on('open', () => { clearTimeout(t); wire(c); emit('open'); res(); });
  });
}

export function send(t, data = {}) { if (conn?.open) { conn.send({ t, ...data }); return true; } return false; }

export async function leave() {
  closing = true;
  try { if (conn?.open) conn.send({ t: 'bye' }); } catch {}
  await new Promise((r) => setTimeout(r, conn?.open ? 150 : 0));
  try { conn?.close(); } catch {}
  try { peer?.destroy(); } catch {}
  conn = null; peer = null; role = null;
}
