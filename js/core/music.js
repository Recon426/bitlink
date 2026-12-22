// Original chiptune music for Bitlink, synthesised live with WebAudio (no files).
// Tracks are written as bars of eighth notes: note names, '.' = rest, '-' = hold.
import { getAudio, onAudioUnlock } from './audio.js';

const TRACKS = {
  // Habitat: relaxed and bright (C major)
  home: { bpm: 104, swing: 0.08, leadType: 'square', leadVol: 0.05, padVol: 0.022,
    chords: ['C', 'Am', 'F', 'G', 'C', 'Em', 'F', 'G', 'Am', 'F', 'C', 'G', 'F', 'G', 'C', 'C'],
    lead: [
      'E5 . G5 E5 D5 . C5 .', 'E5 . A5 G5 E5 - - .', 'F5 . A5 C6 A5 . G5 F5', 'D5 . G5 . B4 . D5 .',
      'E5 G5 C6 . B5 G5 E5 .', 'G5 . B5 . G5 E5 - .', 'A5 . F5 . A5 C6 A5 F5', 'G5 - - . D5 . G5 .',
      'A5 . C6 . B5 A5 E5 .', 'F5 . A5 . C6 . A5 .', 'G5 . E5 . C5 . E5 G5', 'D5 - - . B4 . D5 .',
      'C6 . A5 . F5 . A5 .', 'B5 . G5 . D5 . G5 .', 'C6 - - . G5 . E5 .', 'C5 - - - . . . .'],
    drums: 'k . h . s . h . k k h . s . h h' },
  // Battle: driving (A minor)
  battle: { bpm: 152, swing: 0, leadType: 'square', leadVol: 0.05, padVol: 0.02, pump: true,
    chords: ['Am', 'F', 'G', 'E', 'Am', 'F', 'D', 'E', 'F', 'G', 'Em', 'Am', 'F', 'G', 'E', 'E'],
    lead: [
      'A4 . C5 E5 A5 . G5 E5', 'F5 . E5 C5 A4 . C5 .', 'D5 . G5 . B5 . A5 G5', 'E5 . G#5 . B5 . E5 .',
      'A5 . E5 A5 C6 . B5 A5', 'F5 . A5 F5 C5 . F5 .', 'D5 . F#5 . A5 . D6 .', 'E5 G#5 B5 E6 B5 G#5 E5 .',
      'C6 . A5 . F5 . A5 C6', 'D6 . B5 . G5 . B5 D6', 'E6 . B5 . G5 . E5 G5', 'A5 - - . E5 . A5 .',
      'F5 A5 C6 A5 F5 A5 C6 F6', 'G5 B5 D6 B5 G5 B5 D6 G6', 'E6 . D6 . B5 . G#5 .', 'E5 . . . E6 . . .'],
    drums: 'k h s h k k s h k h s h k k s s' },
  // Evolution: rising and heroic (D major)
  evo: { bpm: 132, swing: 0, leadType: 'square', leadVol: 0.055, padVol: 0.028,
    chords: ['D', 'Bm', 'G', 'A', 'D', 'F#m', 'G', 'A'],
    lead: [
      'D5 F#5 A5 D6 A5 F#5 D5 F#5', 'B4 D5 F#5 B5 F#5 D5 B4 D5', 'G5 B5 D6 G6 D6 B5 G5 B5', 'A5 C#6 E6 A6 E6 C#6 A5 .',
      'D6 - - . A5 . D6 .', 'F#6 - - . E6 . C#6 .', 'D6 . B5 . G5 . B5 D6', 'E6 - - - A6 - - -'],
    drums: 'k . h . s . h . k . h k s . s s' },
  // Victory (post-battle screen): a one-time fanfare, then a bright, proud loop (F major)
  victory: { bpm: 144, swing: 0, leadType: 'square', leadVol: 0.055, padVol: 0.026,
    introChords: ['F', 'Bb', 'C', 'C'],
    intro: ['C5 F5 A5 C6 - . C6 .', 'D6 - - . C6 . D6 .', 'E6 - - . G5 . C6 .', 'F6 - - - - - . .'],
    chords: ['F', 'Dm', 'Bb', 'C', 'F', 'Am', 'Bb', 'C', 'Dm', 'Bb', 'Gm', 'C', 'Bb', 'C', 'F', 'F'],
    lead: [
      'A5 . C6 . F5 . A5 C6', 'D6 - A5 . F5 . D5 F5', 'D6 . C6 A#5 A5 . F5 .', 'G5 - - . E5 . G5 .',
      'C6 . A5 . F6 . C6 A5', 'E6 - C6 . A5 . E5 A5', 'F5 A#5 D6 F6 D6 A#5 F5 D6', 'C6 - - . E6 - - .',
      'D6 . F6 . A5 . D6 .', 'A#5 . D6 . F5 . A#5 .', 'G5 . A#5 . D6 . A#5 G5', 'C6 - - . A#5 A5 G5 .',
      'D6 - A#5 . F5 . A#5 D6', 'E6 - C6 . G5 . C6 E6', 'F6 - - . C6 . A5 .', 'F5 - - - . . . .'],
    drums: 'k . h . s . h k k . h . s . h h' },
  // Defeat (post-battle screen): slow and gentle, but not hopeless (A minor -> ends on C)
  defeat: { bpm: 84, swing: 0.06, leadType: 'triangle', leadVol: 0.09, padVol: 0.022,
    introChords: ['Am', 'E'],
    intro: ['A5 - - . G5 - E5 -', 'G#4 - - - - - . .'],
    chords: ['Am', 'F', 'Dm', 'E', 'Am', 'F', 'G', 'C'],
    lead: [
      'E5 - - . D5 - C5 -', 'C5 - - . A4 - C5 -', 'D5 - - . F5 - E5 D5', 'B4 - - - G#4 - - .',
      'C5 - - . E5 - A5 -', 'A5 - G5 - F5 - C5 -', 'D5 - - . G5 - F5 D5', 'E5 - - - - - . .'],
    drums: 'k . . . h . . . k . . . h . . .' },
};
const CH = { Bb: [10, 14, 17], Dm: [2, 5, 9], Gm: [7, 10, 14], C: [0, 4, 7], Am: [9, 12, 16], F: [5, 9, 12], G: [7, 11, 14], Em: [4, 7, 11], E: [4, 8, 11], D: [2, 6, 9], Bm: [11, 14, 18], A: [9, 13, 16], 'F#m': [6, 9, 13] };
const NOTE = { C: 0, 'C#': 1, D: 2, 'D#': 3, E: 4, F: 5, 'F#': 6, G: 7, 'G#': 8, A: 9, 'A#': 10, B: 11 };
const midi = (n) => { const m = n.match(/^([A-G]#?)(\d)$/); return m ? NOTE[m[1]] + (+m[2] + 1) * 12 : null; };
const hz = (m) => 440 * Math.pow(2, (m - 69) / 12);

// The player's battle song, played through WebAudio (like the sound effects), so it starts in every
// battle on iPhone too, including adventure battles that begin without a tap. Synth version is the fallback.
// It has a 16-bit console version (the same recording through SNES-style sound) and the original.
const FILE_SETS = { retro: 'assets/music/battle16.mp3', original: 'assets/music/battle.mp3' };
const FILES = { battle: FILE_SETS.retro };
const FILE_VOL = 0.3;
let fileFailed = {}, fsrc = null, fgain = null, fileTok = 0;
const bufs = {}, loading = {};
export function setRetro(v) {
  const f = v ? FILE_SETS.retro : FILE_SETS.original; if (FILES.battle === f) return;
  FILES.battle = f; fileFailed = {};
  const { ctx } = getAudio(); if (ctx) loadFile(f, ctx).catch(() => {});
  if (cur === 'battle' && fsrc) { cur = null; start('battle'); }
}
function loadFile(url, ctx) {
  if (bufs[url]) return Promise.resolve(bufs[url]);
  if (!loading[url]) loading[url] = fetch(url).then((r) => { if (!r.ok) throw new Error('http ' + r.status); return r.arrayBuffer(); })
    .then((a) => new Promise((res, rej) => ctx.decodeAudioData(a, res, rej)))
    .then((b) => (bufs[url] = toMono(ctx, b)))
    .catch((e) => { delete loading[url]; throw e; });
  return loading[url];
}
function toMono(ctx, b) { // half the memory on the phone
  if (b.numberOfChannels < 2) return b;
  const m = ctx.createBuffer(1, b.length, b.sampleRate), d = m.getChannelData(0), l = b.getChannelData(0), r = b.getChannelData(1);
  for (let i = 0; i < d.length; i++) d[i] = (l[i] + r[i]) * 0.5;
  return m;
}
// fetch and decode the song as soon as sound is unlocked, so the first battle starts with it
onAudioUnlock(() => { const { ctx } = getAudio(); if (ctx) loadFile(FILES.battle, ctx).catch(() => {}); });

let on = true, want = null, cur = null, gain = null, timer = 0, step = 0, nextT = 0, noise = null;
export function setMusic(v) { on = v; if (!on) stop(); else if (want) play(want); }
export function play(name) {
  // the battle song keeps going through the evolution scene
  if (name === 'evo' && cur === 'battle' && fsrc) return;
  want = name;
  if (!on) return;
  onAudioUnlock(() => start(want));
}
export function stop() { stopFile(); clearInterval(timer); timer = 0; cur = null; if (gain) { const { ctx } = getAudio(); gain.gain.setTargetAtTime(0, ctx.currentTime, 0.08); const g = gain; setTimeout(() => g.disconnect(), 600); gain = null; } }
export function pause(p) {
  const { ctx } = getAudio(); if (!ctx) return;
  if (p) ctx.suspend?.(); else ctx.resume?.();
}
function stopFile() {
  fileTok++;
  if (!fsrc) return;
  const { ctx } = getAudio(), s = fsrc, g = fgain; fsrc = null; fgain = null;
  g.gain.setTargetAtTime(0, ctx.currentTime, 0.12);
  setTimeout(() => { try { s.stop(); } catch {} s.disconnect(); g.disconnect(); }, 600);
}
function startFile(name, ctx, out) {
  const tok = ++fileTok;
  loadFile(FILES[name], ctx).then((b) => {
    if (tok !== fileTok || cur !== name) return;
    fgain = ctx.createGain(); fgain.gain.setValueAtTime(0, ctx.currentTime); fgain.gain.setTargetAtTime(FILE_VOL, ctx.currentTime, 0.25);
    fgain.connect(out || ctx.destination);
    fsrc = ctx.createBufferSource(); fsrc.buffer = b; fsrc.loop = true; fsrc.connect(fgain); fsrc.start();
  }).catch(() => { if (tok !== fileTok || cur !== name) return; fileFailed[name] = true; cur = null; start(name); });
}

function start(name) {
  const { ctx, out } = getAudio(); if (!ctx || !on || !TRACKS[name]) return;
  if (cur === name && (timer || fsrc || (FILES[name] && !fileFailed[name]))) return;
  stop();
  if (FILES[name] && !fileFailed[name]) { cur = name; startFile(name, ctx, out); return; }
  cur = name; gain = ctx.createGain(); gain.gain.value = 0; gain.gain.setTargetAtTime(0.32, ctx.currentTime, 0.3); gain.connect(out || ctx.destination);
  if (!noise) { noise = ctx.createBuffer(1, ctx.sampleRate * 0.5, ctx.sampleRate); const d = noise.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; }
  step = 0; nextT = ctx.currentTime + 0.12;
  // tracks with an intro play it once, then loop the main part
  const tr = TRACKS[name], intro = (tr.intro || []).map((b) => b.split(/\s+/)), bars = tr.lead.map((b) => b.split(/\s+/)), drums = tr.drums.split(/\s+/);
  const eighth = 60 / tr.bpm / 2;
  timer = setInterval(() => {
    while (nextT < ctx.currentTime + 0.25) {
      const bi = Math.floor(step / 8), inIntro = bi < intro.length, i = step % 8;
      const bar = inIntro ? bi : (bi - intro.length) % bars.length, B = inIntro ? intro : bars;
      const t = nextT + (i % 2 ? eighth * tr.swing : 0);
      // lead
      const n = B[bar][i];
      if (n && n !== '.' && n !== '-') {
        let len = 1; while (B[bar][i + len] === '-') len++;
        voice(ctx, tr.leadType, hz(midi(n)), t, eighth * len * 0.92, tr.leadVol, 0.004);
        voice(ctx, 'triangle', hz(midi(n)) * 1.004, t + 0.012, eighth * len * 0.9, tr.leadVol * 0.35, 0.01); // soft echo
      }
      // bass + pad from the chord
      const ch = CH[inIntro ? tr.introChords[bar] : tr.chords[bar % tr.chords.length]], root = 36 + ch[0];
      if (tr.pump) voice(ctx, 'square', hz(i % 2 ? root + 12 : root), t, eighth * 0.8, 0.05, 0.003);
      else if (i % 2 === 0) voice(ctx, 'triangle', hz(i === 4 ? root + 7 : root), t, eighth * 1.8, 0.11, 0.005);
      if (i === 0) for (const c of ch) voice(ctx, 'sawtooth', hz(60 + c), t, eighth * 7.6, tr.padVol, 0.08, 1800);
      // arpeggio sparkle on home/evo
      if (!tr.pump && i % 2 === 1) voice(ctx, 'square', hz(72 + ch[(i >> 1) % 3]), t, eighth * 0.4, 0.014, 0.002);
      // drums (16-step pattern over two bars of eighths)
      const d = inIntro ? (i === 0 ? 'k' : i === 4 ? 's' : '.') : drums[(step - intro.length * 8) % drums.length];
      if (d === 'k') kick(ctx, t); else if (d === 's') snare(ctx, t); else if (d === 'h') hat(ctx, t);
      step++; nextT += eighth;
    }
  }, 40);
}
function voice(ctx, type, f, t, dur, vol, atk, lp) {
  const o = ctx.createOscillator(), g = ctx.createGain(); o.type = type; o.frequency.value = f;
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + atk); g.gain.setTargetAtTime(0, t + dur * 0.7, dur * 0.25);
  let node = o.connect(g);
  if (lp) { const fl = ctx.createBiquadFilter(); fl.type = 'lowpass'; fl.frequency.value = lp; g.connect(fl); node = fl; }
  node.connect(gain); o.start(t); o.stop(t + dur + 0.3);
}
function kick(ctx, t) {
  const o = ctx.createOscillator(), g = ctx.createGain();
  o.frequency.setValueAtTime(150, t); o.frequency.exponentialRampToValueAtTime(40, t + 0.12);
  g.gain.setValueAtTime(0.32, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.15);
  o.connect(g).connect(gain); o.start(t); o.stop(t + 0.16);
}
function noiseHit(ctx, t, dur, vol, hp) {
  const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  s.buffer = noise; f.type = 'highpass'; f.frequency.value = hp;
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur);
  s.connect(f).connect(g).connect(gain); s.start(t); s.stop(t + dur + 0.02);
}
const snare = (ctx, t) => noiseHit(ctx, t, 0.12, 0.14, 1500);
const hat = (ctx, t) => noiseHit(ctx, t, 0.04, 0.05, 7000);
