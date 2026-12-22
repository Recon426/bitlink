// Talk: chat with your companion by text or voice.
// Who the companion is comes from the creature database (persona.js); what it remembers
// comes from the companion memory (memory.js); which AI writes the words comes from
// providers.js. Voice in: Claude dictation -> browser speech recognition -> the phone
// keyboard's mic. Voice out: Claude TTS -> browser speech synthesis.
import { frameAt } from '../sprites/provider.js';
import { homeForm } from '../systems/care.js';
import { getFormEntry } from '../data/species.js';
import { LORE } from '../data/lore.js';
import { sfx } from '../core/audio.js';
import { icon } from '../ui/icons.js';
import { buildPersona, voiceFor, MOODS } from './persona.js';
import { pickProvider } from './providers.js';
import { offlineChat } from './brain.js';
import { addFact, facts, updateFact, deleteFact, clearFacts, extractNotes, CATEGORIES } from './memory.js';

const MAX_LOG = 80, SEND_TURNS = 8;
const use = (n) => (window.claude?.use ? window.claude.use(n).catch(() => null) : Promise.resolve(null));
const stageOf = (s) => getFormEntry(s.p.species)?.form?.stage || 1;

function parse(raw) {
  const m = /^\s*\[(\w+)\]\s*/.exec(raw);
  const mood = m && MOODS.includes(m[1].toLowerCase()) ? m[1].toLowerCase() : null;
  let text = m ? raw.slice(m[0].length) : raw.replace(/^\s*\[[^\]]*$/, '');
  const { clean, notes } = extractNotes(text);
  text = clean.replace(/\*\*|__|`/g, '').replace(/^#+\s*/gm, '').trim();
  return { mood, text, notes };
}

export function openTalk(game, { onClose } = {}) {
  const s = game.s, p = s.p;
  s.chat ||= [];
  s.settings.voice ??= true;
  const root = document.createElement('div');
  root.className = 'talk';
  root.innerHTML = `
    <div class="talk-top">
      <canvas class="talk-pet" width="96" height="96"></canvas>
      <div class="talk-who"><b></b><span class="talk-status">Connecting…</span></div>
      <button class="talk-ic talk-mem" aria-label="Memories">${icon('book')}</button>
      <button class="talk-ic talk-voice" aria-label="Read replies aloud">${icon('sound')}</button>
      <button class="talk-ic talk-x" aria-label="Close">${icon('close')}</button>
    </div>
    <div class="talk-log" role="log" aria-live="polite"></div>
    <form class="talk-bar">
      <button type="button" class="talk-ic talk-mic" aria-label="Speak">${icon('mic')}</button>
      <input class="talk-in" type="text" enterkeyhint="send" autocomplete="off" maxlength="600" placeholder="Say something to ${p.name.replace(/"/g, '')}…" aria-label="Message">
      <button type="submit" class="talk-ic talk-send" aria-label="Send">${icon('send')}</button>
    </form>
    <div class="talk-panel" hidden></div>`;
  document.body.appendChild(root);
  const $ = (q) => root.querySelector(q);
  const log = $('.talk-log'), input = $('.talk-in'), status = $('.talk-status'), mic = $('.talk-mic'), voiceBtn = $('.talk-voice'), panel = $('.talk-panel');
  $('.talk-who b').textContent = p.name;
  voiceBtn.classList.toggle('off', !s.settings.voice);

  // partner portrait animation
  const cv = $('.talk-pet'), g = cv.getContext('2d');
  let anim = p.sleeping ? 'sleep' : 'idle', animUntil = 0, raf = 0, t0 = performance.now(), talking = false;
  const setAnim = (a, ms = 1600) => { anim = a; animUntil = performance.now() + ms; };
  const draw = (now) => {
    if (now > animUntil) anim = p.sleeping ? 'sleep' : 'idle';
    const { frame, flip } = frameAt(homeForm(s), anim, now - t0);
    g.clearRect(0, 0, 96, 96); g.imageSmoothingEnabled = false;
    const sc = Math.min(84 / frame.width, 84 / frame.height), w = frame.width * sc, h = frame.height * sc;
    const bob = talking ? Math.round(Math.sin(now / 90) * 2) : 0;
    g.save(); g.translate(48, 92 + bob); if (flip) g.scale(-1, 1);
    g.drawImage(frame, -w / 2, -h, w, h); g.restore();
    raf = requestAnimationFrame(draw);
  };
  raf = requestAnimationFrame(draw);

  // messages
  const scroll = () => { log.scrollTop = log.scrollHeight; };
  const bubble = (role, text, meta = {}) => {
    const b = document.createElement('div'); b.className = 'talk-msg ' + (role === 'user' ? 'me' : 'pet');
    const tx = document.createElement('span'); tx.textContent = text; b.appendChild(tx);
    if (meta.offline) { const t = document.createElement('small'); t.className = 'talk-tag'; t.textContent = 'offline reply'; b.appendChild(t); }
    if (meta.sources?.length) addSources(b, meta.sources);
    log.appendChild(b); scroll(); return b;
  };
  const addSources = (b, src) => {
    const box = document.createElement('div'); box.className = 'talk-src';
    for (const x of src.slice(0, 4)) { const a = document.createElement('a'); a.href = x.url; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.textContent = x.title || new URL(x.url).hostname; box.appendChild(a); }
    b.appendChild(box);
  };
  const note = (text) => { const b = document.createElement('div'); b.className = 'talk-note'; b.textContent = text; log.appendChild(b); scroll(); };
  for (const m of s.chat.slice(-30)) bubble(m.role, m.content, m);
  if (!s.chat.length) note(`Talk to ${p.name} by typing or with the mic. ${p.name} remembers what matters — tap the book icon to review those memories.`);

  // ---- voice out
  let tts = null;
  const speakLocal = (text) => {
    try {
      const u = new SpeechSynthesisUtterance(text); const st = stageOf(s);
      u.pitch = [1, 1.55, 1.25, 1.0, 0.8][st] || 1; u.rate = st === 1 ? 1.08 : 1;
      speechSynthesis.cancel(); speechSynthesis.speak(u);
      talking = true; u.onend = u.onerror = () => { talking = false; };
    } catch {}
  };
  const speak = (text) => {
    if (!s.settings.voice || !text) return;
    if (tts) tts.speak(text.slice(0, 2000), { voice: voiceFor(game) }).catch((e) => { if (e?.code === 'not_granted') { tts = null; speakLocal(text); } });
    else if ('speechSynthesis' in window) speakLocal(text);
  };
  const stopSpeaking = () => { try { tts?.stop(); } catch {} try { speechSynthesis.cancel(); } catch {} talking = false; };
  voiceBtn.onclick = () => { s.settings.voice = !s.settings.voice; voiceBtn.classList.toggle('off', !s.settings.voice); if (!s.settings.voice) stopSpeaking(); game.persist(); sfx.tap(); };

  // ---- provider
  let prov = null, busy = false, ctrl = null, dict = null;
  const label = () => (prov?.id === 'claude' ? 'Online · Claude' : prov?.id === 'endpoint' ? 'Online · custom AI' : 'Offline · scripted replies');
  Promise.all([pickProvider(s.settings), use('tts'), use('dictation')]).then(([pv, t, d]) => {
    prov = pv; tts = t; dict = d;
    tts?.onState?.(({ state }) => { talking = state === 'speaking'; });
    status.textContent = label();
    if (prov.id === 'offline' && (s.settings.ai || 'auto') !== 'offline') note('Live AI chat works when Bitlink is opened from its Claude link (or with a custom endpoint in Settings). For now replies come from ' + p.name + '\'s offline dialogue.');
    setupMic();
  });
  setTimeout(() => { if (!prov) status.textContent = 'Offline · scripted replies'; }, 8000);

  async function send(text) {
    text = text.trim(); if (!text || busy) return;
    busy = true; input.value = ''; stopSpeaking(); sfx.tap();
    bubble('user', text);
    s.chat.push({ role: 'user', content: text, t: Date.now() });
    if (p.sleeping) setAnim('idle', 1200);
    const out = bubble('assistant', '…'); out.classList.add('typing'); const outTx = out.firstChild;
    let reply = '', mood = null, sources = [], offline = false;
    const live = LORE[s.p.species]?.live;
    if (prov && prov.id !== 'offline') {
      status.textContent = `${p.name} is thinking…`;
      const wantsLive = !!(live && live.pattern.test(text));
      const canSearch = wantsLive && (await prov.canSearch());
      const messages = [{ role: 'system', content: buildPersona(game, { query: text, live: wantsLive, liveAvailable: canSearch }) },
        ...s.chat.slice(-SEND_TURNS).map((m) => ({ role: m.role, content: m.content }))];
      if (canSearch) status.textContent = `${p.name} is checking the latest…`;
      ctrl = new AbortController();
      try {
        const r = await prov.reply({ messages, search: canSearch, signal: ctrl.signal,
          onText: (whole) => { const pr = parse(whole); if (pr.text) { out.classList.remove('typing'); outTx.textContent = pr.text; scroll(); } if (pr.mood && !mood) { mood = pr.mood; setAnim(mood, 2400); } talking = true; } });
        const pr = parse(r.text); reply = pr.text; mood = pr.mood || mood; sources = r.sources || [];
        for (const n of pr.notes.slice(0, 1)) addFact(s, n.cat, n.text, 'chat');
      } catch (e) {
        if (e?.name === 'AbortError') { busy = false; return; }
        note(e?.code === 'rate_limited' ? 'Too many messages right now — try again in a moment.' : e?.code === 'not_granted' ? 'AI chat was not allowed. Using offline replies.' : 'Could not reach the AI. Using an offline reply.');
        if (e?.code === 'not_granted') { prov = { id: 'offline' }; }
      }
      talking = false; status.textContent = label();
    }
    if (!reply) { reply = offlineChat(text, game.companion.context()); mood = 'happy'; offline = true; }
    out.classList.remove('typing'); outTx.textContent = reply;
    if (offline) { const t = document.createElement('small'); t.className = 'talk-tag'; t.textContent = 'offline reply'; out.appendChild(t); }
    if (sources.length) addSources(out, sources);
    scroll(); setAnim(mood || 'happy', 2400);
    s.chat.push({ role: 'assistant', content: reply, t: Date.now(), ...(offline ? { offline: true } : {}), ...(sources.length ? { sources: sources.slice(0, 4) } : {}) });
    if (s.chat.length > MAX_LOG) s.chat.splice(0, s.chat.length - MAX_LOG);
    // talking together is good for the bond (small, capped per day) — a validated game action
    const day = new Date().toDateString();
    if (s.flags.talkDay !== day) { s.flags.talkDay = day; s.flags.talkN = 0; }
    if (s.flags.talkN < 10) { s.flags.talkN++; p.happy = Math.min(100, p.happy + 1); p.bond = Math.min(1000, p.bond + 1); }
    if (s.flags.talkN === 1) game.companion.remember('talked', text.slice(0, 40));
    game.persist();
    busy = false;
    speak(reply);
  }
  $('.talk-bar').addEventListener('submit', (e) => { e.preventDefault(); send(input.value); });

  // ---- memories panel: review, correct, delete
  function renderMem() {
    const list = facts(s).slice().reverse();
    panel.innerHTML = `<div class="tp-head"><b>${p.name.replace(/</g, '')}'s memories</b><button class="talk-ic" data-m="close" aria-label="Close memories">${icon('close')}</button></div>
      <p class="tp-note">What ${p.name.replace(/</g, '')} remembers about you. Species lore can't be changed here — only your shared memories.</p>
      <div class="tp-list"></div>
      <div class="tp-actions"><button class="cta ghost" data-m="chat">Clear chat history</button><button class="cta ghost" data-m="all">Forget all memories</button></div>`;
    const box = panel.querySelector('.tp-list');
    if (!list.length) box.innerHTML = '<p class="tp-note">No memories yet. Tell your partner about your favorites!</p>';
    for (const f of list) {
      const row = document.createElement('div'); row.className = 'tp-row'; row.dataset.id = f.id;
      const tag = document.createElement('small'); tag.textContent = CATEGORIES[f.cat] || f.cat;
      const tx = document.createElement('span'); tx.textContent = f.text;
      const ed = document.createElement('button'); ed.className = 'tp-btn'; ed.dataset.m = 'edit'; ed.textContent = 'Edit';
      const del = document.createElement('button'); del.className = 'tp-btn'; del.dataset.m = 'del'; del.textContent = 'Delete';
      row.append(tag, tx, ed, del); box.appendChild(row);
    }
  }
  $('.talk-mem').onclick = () => { renderMem(); panel.hidden = false; sfx.open?.(); };
  panel.addEventListener('click', (e) => {
    const b = e.target.closest('[data-m]'); if (!b) return;
    const id = +b.closest('.tp-row')?.dataset.id, m = b.dataset.m;
    if (m === 'close') { panel.hidden = true; return; }
    if (m === 'del') { deleteFact(s, id); game.persist(); renderMem(); }
    if (m === 'edit') {
      const row = b.closest('.tp-row'), span = row.querySelector('span');
      const inp = document.createElement('input'); inp.className = 'tp-edit'; inp.value = span.textContent; inp.maxLength = 160;
      span.replaceWith(inp); inp.focus(); b.textContent = 'Save'; b.dataset.m = 'save';
    } else if (m === 'save') { updateFact(s, id, b.closest('.tp-row').querySelector('input').value); game.persist(); renderMem(); }
    if ((m === 'all' || m === 'chat') && !b.dataset.sure) { b.dataset.sure = '1'; b.textContent = 'Tap again to confirm'; return; }
    if (m === 'all') { clearFacts(s); game.persist(); renderMem(); }
    if (m === 'chat') { s.chat = []; log.innerHTML = ''; game.persist(); panel.hidden = true; note('Chat history cleared. Memories are kept.'); }
  });

  // ---- voice in
  let rec = null, listening = false;
  function setupMic() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!dict && !SR) { mic.hidden = true; return; }
    let base = '';
    const finish = () => { listening = false; mic.classList.remove('on'); if (input.value.trim()) send(input.value); };
    if (dict) {
      dict.onPartial(({ text }) => { input.value = (base + ' ' + text).trim(); });
      dict.onFinal(({ text }) => { base = (base + ' ' + text).trim(); input.value = base; });
      dict.onState(({ state }) => { if (state === 'idle' && listening) finish(); });
    }
    mic.onclick = () => {
      if (listening) { dict ? dict.stop().catch(() => {}) : rec?.stop(); return; }
      stopSpeaking(); base = input.value.trim(); listening = true; mic.classList.add('on'); sfx.tap();
      if (dict) { dict.start().catch((e) => { listening = false; mic.classList.remove('on'); if (e?.code === 'not_granted') { dict = null; useSR(); } else note('Voice input is unavailable here — use your keyboard\'s mic instead.'); }); return; }
      useSR(true);
    };
    function useSR(now) {
      if (!SR) { mic.hidden = true; return; }
      if (!now) return;
      rec = new SR(); rec.lang = navigator.language || 'en-US'; rec.interimResults = true; rec.continuous = false;
      rec.onresult = (ev) => { let txt = ''; for (const r of ev.results) txt += r[0].transcript; input.value = (base + ' ' + txt).trim(); };
      rec.onerror = (ev) => { if (['not-allowed', 'service-not-allowed', 'audio-capture'].includes(ev.error)) { note('Voice input is unavailable here — tap the text bar and use your keyboard\'s mic instead.'); mic.hidden = true; } };
      rec.onend = () => { if (listening) finish(); };
      try { rec.start(); } catch { listening = false; mic.classList.remove('on'); }
    }
  }

  // ---- close
  const close = () => {
    ctrl?.abort(); stopSpeaking(); if (listening) { try { dict?.stop(); rec?.abort(); } catch {} }
    cancelAnimationFrame(raf); removeEventListener('keydown', esc);
    root.classList.add('out'); setTimeout(() => root.remove(), 220); sfx.close?.();
    game.persist(); onClose?.();
  };
  const esc = (e) => { if (e.key === 'Escape') { if (!panel.hidden) panel.hidden = true; else close(); } };
  addEventListener('keydown', esc);
  $('.talk-x').onclick = close;
  return { close, send };
}
