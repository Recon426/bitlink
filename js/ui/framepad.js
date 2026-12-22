// Framed device mode: the game screen sits inside a player-chosen device image
// and the buttons drawn on that image become the controls. The regular #dock
// stays in the DOM (hidden) and is driven as a carousel, so every game mode
// (home, battle, menus, training) keeps working without special cases.
import { FRAMES } from '../data/frames.js';
import { closeSheet } from './dom.js';
import { sfx } from '../core/audio.js';

const $ = (id) => document.getElementById(id);
let F = null, box, stage, fscreen, strip, game, handlers;
const REF = 340;
let dockSel = 0, dockKey = null, sheetSel = 0, mo = null, sheetMo = null;

export function initFramepad(g, h) { game = g; handlers = h; window.addEventListener('resize', layout); }

export function applyFrame(id) {
  const f = FRAMES[id];
  if (!f || !f.src) return unframe();
  if (F === f) return layout();
  unframe(); F = f;
  document.body.classList.add('framed');
  document.documentElement.style.setProperty('--fbg', f.bg);
  box = document.createElement('div'); box.id = 'framebox'; box.className = 'framebox';
  box.innerHTML = `<div class="fstage"><img class="fimg" alt="" draggable="false"><div class="fscreen"></div></div>`;
  stage = box.firstElementChild; fscreen = stage.querySelector('.fscreen');
  const img = stage.querySelector('img'); img.src = f.src; img.onload = layout;
  const [x0, y0, x1, y1] = f.screen;
  Object.assign(fscreen.style, { left: x0 * 100 + '%', top: y0 * 100 + '%', width: (x1 - x0) * 100 + '%', height: (y1 - y0) * 100 + '%' });
  for (const [x, y, r, act] of f.hot) {
    const b = document.createElement('button');
    b.className = 'fhot'; b.dataset.f = act; b.setAttribute('aria-label', act);
    Object.assign(b.style, { left: (x - r) * 100 + '%', width: r * 200 + '%' }); // top/height set in layout()
    b.dataset.cy = y;
    stage.appendChild(b);
  }
  $('dock').before(box);
  fscreen.appendChild($('screen'));
  strip = document.createElement('div'); strip.className = 'fstrip';
  strip.innerHTML = `<div class="fmsg"></div><div class="frow"><button class="fa" data-f="prev" aria-label="Previous">‹</button><button class="fcur" data-f="ok"></button><button class="fa" data-f="next" aria-label="Next">›</button></div>`;
  fscreen.appendChild(strip);
  stage.addEventListener('click', onPress);
  let sx = null;
  strip.addEventListener('touchstart', (e) => (sx = e.touches[0].clientX), { passive: true });
  strip.addEventListener('touchend', (e) => { if (sx === null) return; const dx = e.changedTouches[0].clientX - sx; sx = null; if (Math.abs(dx) > 30) { e.preventDefault(); press(dx < 0 ? 'next' : 'prev'); } });
  mo = new MutationObserver(sync); mo.observe($('dock'), { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['disabled'] });
  sheetMo = new MutationObserver(() => { sheetSel = 0; sync(); }); sheetMo.observe($('sheet'), { attributes: true, attributeFilter: ['class'] });
  $('sheet-body').addEventListener('click', () => setTimeout(sync, 0));
  layout(); sync();
}

function unframe() {
  if (!F) return;
  mo?.disconnect(); sheetMo?.disconnect();
  document.querySelector('.bezel').prepend($('screen'));
  Object.assign($('screen').style, { width: '', height: '' });
  Object.assign($('overlay').style, { width: '', height: '', right: '', bottom: '', transformOrigin: '', transform: '' });
  box.remove(); F = null; strip = null;
  document.body.classList.remove('framed');
  document.querySelectorAll('.fpick').forEach((n) => n.classList.remove('fpick'));
}

function layout() {
  if (!F) return;
  const aw = box.clientWidth, ah = box.clientHeight;
  let w = Math.min(aw, ah * F.aspect); const h = w / F.aspect;
  Object.assign(stage.style, { width: w + 'px', height: h + 'px' });
  stage.querySelectorAll('.fhot').forEach((b) => { const d = b.offsetWidth; b.style.height = d + 'px'; b.style.top = (+b.dataset.cy * h - d / 2) + 'px'; });
  const [x0, y0, x1, y1] = F.screen, sw = (x1 - x0) * w, sh = (y1 - y0) * h;
  const fs = Math.max(11, Math.min(15, sw / 24)), rows = strip.classList.contains('has-msg') ? 2 : 1;
  const stripH = rows * fs * 2.3 + 4;
  strip.style.height = stripH + 'px'; fscreen.style.setProperty('--fs', fs + 'px');
  const ch = sh - stripH - 4, cw = Math.min(sw - 4, (ch * 200) / 170);
  Object.assign($('screen').style, { width: cw + 'px', height: (cw * 170) / 200 + 'px' });
  // the overlay (HUD, bubbles, minigame) is laid out at the classic size, then scaled to fit
  Object.assign($('overlay').style, { width: REF + 'px', height: (REF * 170) / 200 + 'px', right: 'auto', bottom: 'auto', transformOrigin: '0 0', transform: `scale(${cw / REF})` });
  // menus open from the top and stop above the device's control buttons
  const ctrl = [...stage.querySelectorAll('.fhot')].filter((b) => ['prev', 'next', 'ok', 'back'].includes(b.dataset.f));
  const top = Math.min(...ctrl.map((b) => b.getBoundingClientRect().top));
  document.body.classList.toggle('fsheet-top', !F.sheetOver);
  document.documentElement.style.setProperty('--fsheet-h', Math.max(260, top - 6) + 'px');
}

const sheetOpen = () => $('sheet').classList.contains('open');
function targets() {
  if (sheetOpen()) {
    const t = [...$('sheet-body').querySelectorAll('button, input, [data-k]')].filter((n, i, a) => !n.disabled && n.offsetParent !== null && !a.some((p) => p !== n && p.contains(n)));
    return [...t, $('sheet-close')];
  }
  return [...$('dock').querySelectorAll('button')].filter((b) => !b.disabled);
}
const keyOf = (b) => b && (b.dataset.a || b.dataset.m || b.dataset.e || b.dataset.i || b.textContent.trim());

function sync() {
  if (!F || !strip) return;
  const d = $('dock'), msg = d.querySelector('.msg');
  const t = targets(); const inSheet = sheetOpen();
  document.querySelectorAll('.fpick').forEach((n) => n.classList.remove('fpick'));
  let i;
  if (inSheet) { sheetSel = Math.min(sheetSel, t.length - 1); i = sheetSel; }
  else {
    const k = t.findIndex((b) => keyOf(b) === dockKey);
    dockSel = k >= 0 ? k : 0; i = dockSel; dockKey = keyOf(t[i]);
  }
  const cur = t[i];
  strip.querySelector('.fmsg').textContent = msg?.textContent || '';
  if (strip.classList.contains('has-msg') !== !!msg) { strip.classList.toggle('has-msg', !!msg); layout(); }
  const fc = strip.querySelector('.fcur');
  if (!cur) { fc.innerHTML = `<span class="fl">${game.locked ? 'Busy…' : '…'}</span>`; return; }
  if (inSheet) { cur.classList.add('fpick'); cur.scrollIntoView?.({ block: 'nearest' }); }
  const svg = cur.querySelector('svg')?.outerHTML || '';
  const label = (cur.matches('input') ? 'Type name' : (cur.querySelector('b, span')?.textContent || cur.textContent)).trim().slice(0, 28);
  const sub = cur.querySelector('small')?.textContent || '';
  fc.innerHTML = `${svg}<span class="fl">${escapeHtml(label)}</span>${sub ? `<small>${escapeHtml(sub)}</small>` : ''}`;
  fc.classList.toggle('hot', cur.classList.contains('hot'));
}
const escapeHtml = (s) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function onPress(e) {
  const b = e.target.closest('[data-f]'); if (!b) return;
  e.preventDefault(); press(b.dataset.f);
  if (b.classList.contains('fhot')) { b.classList.remove('fpress'); void b.offsetWidth; b.classList.add('fpress'); }
}

export function press(act) {
  if (!F) return;
  const d = $('dock'), inSheet = sheetOpen();
  // partner-select screen: arrows browse species directly
  const sel = !inSheet && d.querySelector('[data-a=pick]');
  if (sel && (act === 'prev' || act === 'next')) return d.querySelector(`[data-a=${act}]`).click();
  const t = targets();
  if (act === 'prev' || act === 'next') {
    if (!t.length) return;
    const step = act === 'next' ? 1 : -1;
    if (inSheet) sheetSel = (sheetSel + step + t.length) % t.length;
    else { dockSel = (dockSel + step + t.length) % t.length; dockKey = keyOf(t[dockSel]); }
    sfx.tap(); return sync();
  }
  if (act === 'ok') {
    const cur = t[inSheet ? sheetSel : dockSel]; if (!cur) return;
    if (cur.matches('input')) { cur.focus(); return; }
    cur.click(); return setTimeout(sync, 0);
  }
  if (act === 'back') {
    if (inSheet) { sfx.close(); return closeSheet(); }
    const bk = d.querySelector('[data-a=back]'); if (bk && !bk.disabled) return bk.click();
    return;
  }
  if (act === 'menu') {
    if (inSheet) { sfx.close(); return closeSheet(); }
    if (game.mode === 'home' && !game.locked && game.s) { sfx.open(); handlers.menu(); }
    return;
  }
  if (act === 'status') {
    if (game.mode === 'home' && !game.locked && game.s && !inSheet) { sfx.tap(); handlers.status(); }
  }
}
