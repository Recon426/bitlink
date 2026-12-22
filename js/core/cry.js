// Unique creature cries, synthesised (no audio files). Each Bitlink family gets its own voice from a
// hash of its id: pitch, waveform, syllables, contour, vibrato and breath. Higher stages sound deeper
// and longer. Corrupted-data enemies get a bit-crushed glitch screech. (PLACEHOLDER voices.)
import { getAudio, soundOn } from './audio.js';
import { getFormEntry } from '../data/species.js';

function hash(str) { let h = 2166136261; for (const c of str) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }
function rng(seed) { let a = seed; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const WAVES = ['square', 'triangle', 'sawtooth', 'sine'];
const EL_TONE = { nature: 1.05, water: 1.1, fire: 0.95, electric: 1.2, earth: 0.75, wind: 1.15, light: 1.25, dark: 0.7 };

export function cryVoice(formId) {
  const e = getFormEntry(formId); if (!e) return null;
  const sp = e.species, stage = e.form.stage || 1, glitch = !!sp.glitch;
  const fam = glitch ? sp.id.split('@')[0] : sp.id;
  const R = rng(hash('cry:' + fam));
  const v = {
    glitch, stage,
    base: (260 + R() * 520) * (EL_TONE[sp.el] || 1) * Math.pow(0.84, stage - 1),
    wave: WAVES[Math.floor(R() * (glitch ? 3 : 4))],
    syl: 1 + Math.floor(R() * 3) + (stage >= 3 ? 1 : 0),
    len: (0.11 + R() * 0.12) * (1 + (stage - 1) * 0.18),
    gap: 0.03 + R() * 0.05,
    contour: Math.floor(R() * 4), // 0 rise, 1 fall, 2 rise-fall, 3 warble
    span: 0.25 + R() * 0.6,
    vib: 4 + R() * 18, vibD: R() * 0.06,
    breath: R() * 0.35 + (sp.el === 'wind' ? 0.25 : 0),
    step: [1, 1.12, 0.89, 1.26, 0.8][Math.floor(R() * 5)],
  };
  return v;
}

let noiseBuf = null;
function noise(ctx) {
  if (noiseBuf) return noiseBuf;
  noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 0.6, ctx.sampleRate);
  const d = noiseBuf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  return noiseBuf;
}
const crush = (ctx) => { const ws = ctx.createWaveShaper(), n = 1024, c = new Float32Array(n); for (let i = 0; i < n; i++) { const x = (i / (n - 1)) * 2 - 1; c[i] = Math.round(x * 4) / 4; } ws.curve = c; return ws; };

export function playCry(formId, { vol = 0.11, delay = 0 } = {}) {
  const { ctx, out } = getAudio(); if (!ctx || !soundOn()) return 0;
  const v = cryVoice(formId); if (!v) return 0;
  let t = ctx.currentTime + delay + 0.02;
  const start = t;
  try {
  for (let i = 0; i < v.syl; i++) {
    const f0 = v.base * Math.pow(v.step, i), d = v.len * (i === v.syl - 1 ? 1.5 : 1);
    const o = ctx.createOscillator(), g = ctx.createGain(); o.type = v.wave;
    const fr = o.frequency; fr.setValueAtTime(f0, t);
    const hi = f0 * (1 + v.span), lo = f0 * (1 - v.span * 0.5);
    if (v.contour === 0) fr.exponentialRampToValueAtTime(hi, t + d);
    else if (v.contour === 1) fr.exponentialRampToValueAtTime(lo, t + d);
    else if (v.contour === 2) { fr.exponentialRampToValueAtTime(hi, t + d * 0.45); fr.exponentialRampToValueAtTime(lo, t + d); }
    else for (let k = 1; k <= 4; k++) fr.exponentialRampToValueAtTime(k % 2 ? hi : f0, t + (d * k) / 4);
    // vibrato
    const lfo = ctx.createOscillator(), lg = ctx.createGain(); lfo.frequency.value = v.vib; lg.gain.value = f0 * v.vibD; lfo.connect(lg).connect(fr);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + 0.015); g.gain.exponentialRampToValueAtTime(0.0001, t + d);
    let node = o;
    if (v.glitch) { const c = crush(ctx); o.connect(c); node = c; for (let k = 0; k < 6; k++) fr.setValueAtTime(f0 * (0.5 + Math.random() * 1.6), t + d * (0.08 + k * 0.15)); }
    const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = v.wave === 'sine' ? 4000 : 2400 + v.base * 2;
    node.connect(lp).connect(g).connect(out);
    o.start(t); lfo.start(t); o.stop(t + d + 0.02); lfo.stop(t + d + 0.02);
    // breath / static
    if (v.breath > 0.05 || v.glitch) {
      const n = ctx.createBufferSource(), ng = ctx.createGain(), bp = ctx.createBiquadFilter();
      n.buffer = noise(ctx); bp.type = 'bandpass'; bp.frequency.value = v.glitch ? 3000 : f0 * 2.5; bp.Q.value = v.glitch ? 0.7 : 1.5;
      const nv = vol * (v.glitch ? 0.5 : v.breath);
      ng.gain.setValueAtTime(0.0001, t); ng.gain.exponentialRampToValueAtTime(nv, t + 0.02); ng.gain.exponentialRampToValueAtTime(0.0001, t + d);
      n.connect(bp).connect(ng).connect(out); n.start(t); n.stop(t + d + 0.02);
    }
    t += d + v.gap;
  }
  } catch (e) { console.warn('cry', e); }
  return (t - start) * 1000;
}
