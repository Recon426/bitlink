// LinkDex — the in-game creature encyclopedia. Reads everything from the centralized
// creature database (data/creatures.js); stores nothing of its own except discovery in the save.
import { creature, families, allFormIds, isDiscovered, dexProgress, family } from '../data/creatures.js';
import { ELEMENTS, ELEMENT_IDS, COMBAT } from '../data/types.js';
import { STAGE_NAMES } from '../data/species.js';
import { TRAININGS, DIFFS } from '../systems/care.js';
import { frameAt } from '../sprites/provider.js';
import { sfx } from '../core/audio.js';
import { icon, elIcon } from './icons.js';
import { esc } from './dom.js';

const STAT_COL = { hp: '#5ef08a', atk: '#ff8a5a', spa: '#c99bff', def: '#4fc3ff', spd: '#ffd23f' };
const STAT_SHORT = { hp: 'HP', atk: 'ATK', spa: 'SP.A', def: 'DEF', spd: 'SPD' };
const tagH = (t, c) => `<span class="tag" style="background:${c}">${esc(t)}</span>`;
const elTag = (el) => `<span class="tag el-tag" style="background:${ELEMENTS[el].color}">${elIcon(el, '#1b1d24')}${esc(ELEMENTS[el].name)}</span>`;
const fmtDate = (t) => (t ? new Date(t).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }) : 'Before the LinkDex was installed');

export function openLinkDex(game, { onClose, start } = {}) {
  const s = game.s;
  const st = { view: 'grid', q: '', el: 'all', stage: 0, open: null, tab: 'profile', anim: 'idle' };
  const root = document.createElement('div');
  root.className = 'ldx';
  root.innerHTML = `<div class="ldx-top"><button class="talk-ic ldx-back" aria-label="Back" hidden>${icon('send')}</button><b>LinkDex</b><span class="ldx-prog"></span><button class="talk-ic ldx-x" aria-label="Close">${icon('close')}</button></div>
    <div class="ldx-bar"><i></i></div><div class="ldx-body"></div>`;
  document.body.appendChild(root);
  const body = root.querySelector('.ldx-body'), back = root.querySelector('.ldx-back');
  const prog = dexProgress(s);
  root.querySelector('.ldx-prog').textContent = `${prog.found} / ${prog.total} discovered`;
  root.querySelector('.ldx-bar i').style.width = (prog.found / prog.total) * 100 + '%';

  // ---- sprite canvases (animated when discovered, silhouettes when not) ----------
  let canv = [], raf = 0, t0 = performance.now();
  const sprite = (id, size, anim = 'idle', big = false) => {
    const c = document.createElement('canvas'); c.width = c.height = size * 2; c.style.width = c.style.height = size + 'px';
    c.className = 'ldx-spr'; canv.push({ c, id, anim, known: isDiscovered(s, id), big }); return c;
  };
  const paint = (o, t) => {
    const g = o.c.getContext('2d'), S = o.c.width; g.clearRect(0, 0, S, S); g.imageSmoothingEnabled = false;
    const { frame, flip } = frameAt(o.id, o.known ? (o.big ? st.anim : o.anim) : 'idle', o.known ? t : 0);
    const k = Math.min((S * 0.92) / frame.width, (S * 0.92) / frame.height), w = frame.width * k, h = frame.height * k;
    g.save(); g.translate(S / 2, S - S * 0.04); if (flip) g.scale(-1, 1); g.drawImage(frame, -w / 2, -h, w, h); g.restore();
    if (!o.known) { g.globalCompositeOperation = 'source-in'; g.fillStyle = '#3a4a7a'; g.fillRect(0, 0, S, S); g.globalCompositeOperation = 'source-over'; }
  };
  let last = 0;
  const loop = (now) => { if (now - last > 120) { last = now; canv = canv.filter((o) => o.c.isConnected || !o.drawn); for (const o of canv) { if (!o.known && o.drawn) continue; paint(o, now - t0); o.drawn = true; } } raf = requestAnimationFrame(loop); };
  raf = requestAnimationFrame(loop);

  // ---- list views ---------------------------------------------------------------
  const ELS = ELEMENT_IDS.filter((e) => allFormIds().some((id) => creature(id).el === e));
  function matches(c) {
    const known = isDiscovered(s, c.id), q = st.q.trim().toLowerCase();
    if (st.el !== 'all' && c.el !== st.el) return false;
    if (st.stage && c.stage !== st.stage) return false;
    if (!q) return true;
    if (c.no.includes(q.replace('#', ''))) return true;
    if (!known) return false;
    return [c.name, c.family.name, c.family.title || '', c.element.name, c.stageName].some((x) => x.toLowerCase().includes(q));
  }
  function list() {
    st.open = null; back.hidden = true; canv = [];
    body.innerHTML = `<input class="ldx-search" type="search" placeholder="Search name, number, element…" aria-label="Search the LinkDex" value="${esc(st.q)}">
      <div class="ldx-chips" data-g="view"><button data-v="grid">All creatures</button><button data-v="fam">Families</button></div>
      <div class="ldx-chips" data-g="el"><button data-v="all">All types</button>${ELS.map((e) => `<button data-v="${e}" style="--c:${ELEMENTS[e].color}">${elIcon(e)}${ELEMENTS[e].name}</button>`).join('')}</div>
      <div class="ldx-chips" data-g="stage"><button data-v="0">All stages</button>${[1, 2, 3, 4].map((n) => `<button data-v="${n}">${STAGE_NAMES[n]}</button>`).join('')}</div>
      <div class="ldx-list"></div>`;
    const sel = () => body.querySelectorAll('.ldx-chips button').forEach((b) => { const g = b.parentElement.dataset.g; b.classList.toggle('on', String(g === 'view' ? st.view : g === 'el' ? st.el : st.stage) === b.dataset.v); });
    sel();
    const inp = body.querySelector('.ldx-search');
    inp.oninput = () => { st.q = inp.value; fill(); };
    body.querySelectorAll('.ldx-chips').forEach((row) => row.onclick = (e) => {
      const b = e.target.closest('button'); if (!b) return; sfx.tap();
      const g = row.dataset.g; if (g === 'view') st.view = b.dataset.v; if (g === 'el') st.el = b.dataset.v; if (g === 'stage') st.stage = +b.dataset.v;
      sel(); fill();
    });
    fill();
  }
  function card(id) {
    const c = creature(id), known = isDiscovered(s, id);
    const b = document.createElement('button'); b.className = 'ldx-card' + (known ? '' : ' unk'); b.dataset.id = id;
    b.appendChild(sprite(id, 56));
    const t = document.createElement('div'); t.innerHTML = `<small>#${c.no}</small><b>${known ? esc(c.name) : '???'}</b><span>${c.stageName}${known ? ' · ' + c.element.name : ''}</span>`;
    b.appendChild(t); return b;
  }
  function fill() {
    const box = body.querySelector('.ldx-list'); box.innerHTML = ''; canv = canv.filter((o) => o.c.isConnected);
    if (st.view === 'grid') {
      box.className = 'ldx-list ldx-grid';
      const ids = allFormIds().filter((id) => matches(creature(id)));
      for (const id of ids) box.appendChild(card(id));
      if (!ids.length) box.innerHTML = '<p class="ldx-empty">No matching creatures recorded.</p>';
    } else {
      box.className = 'ldx-list';
      for (const f of families()) {
        const ids = f.forms.filter((id) => matches(creature(id))); if (!ids.length) continue;
        const knownFam = f.forms.some((id) => isDiscovered(s, id));
        const sec = document.createElement('section'); sec.className = 'ldx-fam';
        sec.innerHTML = `<header><small>FAMILY ${f.no}</small><b>${knownFam ? esc(f.name) + ' family' : '???'}</b>${knownFam && f.title ? `<span>${esc(f.title)}</span>` : ''}${knownFam ? elTag(f.el) : ''}<em>${f.forms.filter((id) => isDiscovered(s, id)).length}/${f.forms.length}</em></header>`;
        sec.appendChild(tree(f.id)); box.appendChild(sec);
      }
    }
    box.onclick = (e) => { const b = e.target.closest('[data-id]'); if (b) { sfx.tap(); profile(b.dataset.id); } };
  }
  // visual evolution tree: one column per stage, connector lines between parent and child
  function tree(speciesId, current) {
    const f = family(speciesId), wrap = document.createElement('div'); wrap.className = 'ldx-tree';
    const cols = [1, 2, 3, 4].map((n) => f.forms.filter((id) => creature(id).stage === n));
    for (const col of cols) {
      const d = document.createElement('div'); d.className = 'ldx-col';
      for (const id of col) { const known = isDiscovered(s, id), b = document.createElement('button'); b.className = 'ldx-node' + (id === current ? ' cur' : '') + (known ? '' : ' unk'); b.dataset.id = id;
        b.appendChild(sprite(id, 40)); const l = document.createElement('small'); l.textContent = known ? creature(id).name : '???'; b.appendChild(l); d.appendChild(b); }
      wrap.appendChild(d);
    }
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); svg.classList.add('ldx-lines'); wrap.prepend(svg);
    requestAnimationFrame(() => {
      const R = wrap.getBoundingClientRect(); svg.setAttribute('width', R.width); svg.setAttribute('height', R.height);
      for (const id of f.forms) for (const par of creature(id).prev) {
        const a = wrap.querySelector(`[data-id="${par}"] canvas`)?.getBoundingClientRect(), b = wrap.querySelector(`[data-id="${id}"] canvas`)?.getBoundingClientRect(); if (!a || !b) continue;
        const ln = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        const x1 = a.right - R.left, y1 = a.top + a.height / 2 - R.top, x2 = b.left - R.left, y2 = b.top + b.height / 2 - R.top, mx = (x1 + x2) / 2;
        ln.setAttribute('d', `M${x1} ${y1} C${mx} ${y1} ${mx} ${y2} ${x2} ${y2}`); svg.appendChild(ln);
      }
    });
    return wrap;
  }

  // ---- profile --------------------------------------------------------------------
  function profile(id) {
    st.open = id; back.hidden = false; canv = []; st.anim = 'idle';
    const c = creature(id), known = isDiscovered(s, id);
    body.innerHTML = '';
    const head = document.createElement('div'); head.className = 'ldx-head';
    head.appendChild(sprite(id, 128, 'idle', true));
    const info = document.createElement('div');
    info.innerHTML = known
      ? `<small>#${c.no} · FAMILY ${c.family.no}</small><h2>${esc(c.name)}</h2><div class="row">${tagH(c.stageName, '#9fb2e8')}${elTag(c.el)}</div>
         <p>${esc(c.family.name)} family${c.family.title ? ` — <i>${esc(c.family.title)}</i>` : ''}</p>`
      : `<small>#${c.no}</small><h2>???</h2><div class="row">${tagH(c.stageName, '#9fb2e8')}</div><p>Not yet discovered. Meet it in battle or unlock it to record its data.</p>`;
    head.appendChild(info); body.appendChild(head);
    if (!known) { const t = tree(c.speciesId, id); body.appendChild(t); return; }
    const anims = document.createElement('div'); anims.className = 'ldx-chips ldx-anims';
    anims.innerHTML = ['idle', 'walk', 'attack', 'happy', 'hurt', 'sleep'].map((a) => `<button data-a="${a}" class="${a === 'idle' ? 'on' : ''}">${a[0].toUpperCase() + a.slice(1)}</button>`).join('');
    anims.onclick = (e) => { const b = e.target.closest('[data-a]'); if (!b) return; st.anim = b.dataset.a; anims.querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b)); };
    body.appendChild(anims);
    const tabs = document.createElement('div'); tabs.className = 'ldx-tabs';
    tabs.innerHTML = [['profile', 'Profile'], ['combat', 'Combat'], ['personality', 'Personality'], ['records', 'Records']].map(([k, n]) => `<button data-t="${k}">${n}</button>`).join('');
    const pane = document.createElement('div'); pane.className = 'ldx-pane';
    body.append(tabs, pane);
    const show = (k) => { st.tab = k; tabs.querySelectorAll('button').forEach((b) => b.classList.toggle('on', b.dataset.t === k)); pane.innerHTML = ''; canv = canv.filter((o) => o.c.isConnected); ({ profile: tProfile, combat: tCombat, personality: tPers, records: tRec })[k](c, pane); };
    tabs.onclick = (e) => { const b = e.target.closest('[data-t]'); if (b) { sfx.tap(); show(b.dataset.t); } };
    pane.onclick = (e) => { const b = e.target.closest('[data-id]'); if (b && b.dataset.id !== id) { sfx.tap(); profile(b.dataset.id); } };
    show(st.tab);
    body.scrollTop = 0;
  }
  const sec = (title, html) => `<div class="section">${esc(title)}</div>${html}`;
  const chips = (a) => `<div class="ldx-tags">${(a || []).map((x) => `<span>${esc(x)}</span>`).join('')}</div>`;
  function tProfile(c, pane) {
    const L = c.lore;
    pane.innerHTML = sec('Appearance', `<p>${esc(c.physical)}</p>`)
      + (L ? sec('Origin', `<p>${esc(L.origin)}</p>`) + sec('Lore', `<p>${esc(L.lore)}</p>`) : sec('Lore', `<p>${esc(c.blurb)}</p><p class="ldx-pending">Full origin and lore not yet recorded in the archives.</p>`))
      + sec('Evolution tree', '');
    pane.appendChild(tree(c.speciesId, c.id));
  }
  function tCombat(c, pane) {
    const max = Math.max(...Object.values(c.potential));
    const req = c.req ? fmtReq(c.req) : 'Base form — always available.';
    const link = (ids) => ids.length ? ids.map((x) => `<button class="ldx-link" data-id="${x}">${isDiscovered(s, x) ? esc(creature(x).name) : '???'}</button>`).join(' ') : '—';
    const M = c.matchups, row = (label, els, note) => `<div class="ldx-mu"><span>${label}<small>${note}</small></span><div>${els.map(elTag).join(' ') || '<em>none</em>'}</div></div>`;
    pane.innerHTML = sec('Element', `<p>${elTag(c.el)} ${esc(c.element.identity)}</p>`)
      + sec(`${c.element.name} attacks`, row('Super effective on', M.attacksStrong, `×${COMBAT.super}`) + row('Not very effective on', M.attacksWeak, `×${COMBAT.resist}`))
      + sec(`Defending as ${c.element.name}`, row('Weak to', M.weakTo, `takes ×${COMBAT.super}`) + row('Resists', M.resists, `takes ×${COMBAT.resist}`))
      + `<p class="ldx-pending">${c.element.name} attacks used by ${esc(c.name)} also get a ×${COMBAT.sameElement} same-element bonus.</p>`
      + sec('Combat specialty', `<p>${esc(c.specialty)}</p>`)
      + sec('Attribute potential', Object.entries(c.potential).map(([k, v]) => `<div class="stat"><span>${STAT_SHORT[k]}</span><div class="bar"><i style="width:${(v / max) * 100}%;background:${STAT_COL[k]}"></i></div><b>${v}</b></div>`).join(''))
      + sec('Signature attacks', c.signature.length ? c.signature.map((m) => `<div class="ldx-move" style="--c:${ELEMENTS[m.el].color}"><b>${elIcon(m.el)}${esc(m.n)}</b><span>${m.k === 'x' ? 'Support' : `Power ${m.p}`} · ${m.c} SP · ${Math.round(m.acc * 100)}% · ${ELEMENTS[m.el].name}</span><p>${esc(m.desc)}</p></div>`).join('') : '<p>None recorded.</p>')
      + sec('Evolution', `<p>${esc(req)}</p><p>Evolves from: ${link(c.prev)}</p><p>Evolves into: ${link(c.next)}</p>`);
  }
  function tPers(c, pane) {
    const P = c.personality;
    if (!c.hasLore) { pane.innerHTML = sec('Temperament', chips(P.traits)) + '<p class="ldx-pending">A full personality profile for this family has not been recorded yet.</p>'; return; }
    pane.innerHTML = (P.theme ? sec(`${c.stageName} expression — ${P.theme}`, `<p>${esc(P.expression)}</p>`) : '')
      + sec('Personality traits', chips(P.traits)) + sec('Values and virtues', chips(P.values)) + sec('Interests', chips(P.interests))
      + sec('Likes', chips(P.likes)) + sec('Dislikes', chips(P.dislikes)) + sec('Specialized knowledge', chips(P.knowledge))
      + sec('Speaking style', `<p>${esc(P.speakingStyle)}</p>`) + sec('Behavior', chips(P.behaviors))
      + sec('Philosophy', `<p>${esc(P.philosophy)}</p>`) + sec('Motto', `<p class="ldx-quote">“${esc(P.motto)}”</p>`)
      + (P.example ? sec('Example dialogue', `<p class="ldx-quote">“${esc(P.example)}”</p>`) : '');
  }
  function tRec(c, pane) {
    const d = s.dex?.[c.id], mine = c.speciesId === s.p.species;
    const fam = c.family.forms, unlocked = fam.filter((x) => s.unlocked.includes(x));
    const how = { partner: 'Your partner', battle: 'Met in battle', unlocked: 'Unlocked by evolution' }[d?.how] || (s.unlocked.includes(c.id) ? 'Unlocked' : s.seen[c.id] ? 'Met in battle' : 'Recorded');
    let html = sec('Discovery', `<p>Status: <b>Discovered</b> · ${esc(how)}</p><p>First encounter: ${esc(fmtDate(d?.first))}</p><p>Times defeated: ${s.defeated[c.id] || 0}</p>`)
      + sec('Forms unlocked', `<p>${mine ? `${unlocked.length} of ${fam.length}: ${unlocked.map((x) => esc(creature(x).name)).join(', ') || 'none'}` : 'Only your own partner\'s family can be unlocked.'}</p>`);
    if (mine) {
      const rows = Object.entries(TRAININGS).map(([k, t]) => { const b = s.training?.best?.[k] || {}; return `<tr><td>${esc(t.game)}</td>${DIFFS.map((x) => `<td>${b[x.id] || '—'}</td>`).join('')}</tr>`; }).join('');
      html += sec('Your training records', `<table class="ldx-table"><tr><th></th>${DIFFS.map((x) => `<th>${x.n}</th>`).join('')}</tr>${rows}</table>`)
        + sec('Your partnership', `<p>${esc(s.p.name)} · Level ${s.p.level} · Bond ${Math.floor(s.p.bond)}/1000 · ${s.stats.wins} wins in ${s.stats.battles} battles</p>`);
    }
    pane.innerHTML = html;
  }
  function fmtReq(r) {
    const out = [];
    if (r.lv) out.push(`Level ${r.lv}`); if (r.bond) out.push(`Bond ${r.bond}`); if (r.wins) out.push(`${r.wins} wins`); if (r.battles) out.push(`${r.battles} battles`);
    if (r.stat) for (const [k, v] of Object.entries(r.stat)) out.push(`${STAT_SHORT[k]} ${v}`);
    if (r.mastery) { if (r.mastery.any) out.push(`Mastery ${r.mastery.lv} in ${r.mastery.any.map((x) => (isDiscovered(s, x) ? creature(x).name : '???')).join(' or ')}`); else for (const [k, v] of Object.entries(r.mastery)) out.push(`${isDiscovered(s, k) ? creature(k).name : '???'} mastery ${v}`); }
    if (r.arena) out.push(`Arena rank ${r.arena}`);
    return 'Unlock with: ' + out.join(' · ') + '.';
  }

  // ---- navigation -------------------------------------------------------------------
  back.onclick = () => { sfx.tap(); list(); };
  const close = () => { cancelAnimationFrame(raf); removeEventListener('keydown', key); root.classList.add('out'); setTimeout(() => root.remove(), 220); sfx.close?.(); onClose?.(); };
  const key = (e) => { if (e.key === 'Escape') (st.open ? list() : close()); };
  addEventListener('keydown', key);
  root.querySelector('.ldx-x').onclick = close;
  if (start) profile(start); else list();
  return { close, profile, list };
}
