// Tiny WebAudio chiptune SFX. Starts only after a user gesture.
let ctx = null, out = null, enabled = true;
const MASTER = 2.6; // overall loudness (a limiter keeps it from distorting)
export function setSound(on) { enabled = on; }
export const soundOn = () => enabled;
const unlockCbs = [];
export const onAudioUnlock = (f) => { if (ctx) f(); else unlockCbs.push(f); };
export const getAudio = () => ({ ctx, out });
// Interface sounds: Kenney "Interface Sounds" (CC0, kenney.nl). Synth tones are the fallback.
const SAMPLES = ['tap', 'ok', 'no', 'eat', 'heal', 'open', 'close'];
const VOL = { tap: 0.8, ok: 0.85, no: 0.7, eat: 0.9, heal: 0.85, open: 0.75, close: 0.75 };
const buf = {};
export function unlockAudio() {
  if (ctx) { if (ctx.state === 'suspended') ctx.resume?.(); return; }
  // iOS 17+: play game audio even when the ring/silent switch is on silent
  try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch {}
  try { ctx = new (window.AudioContext || window.webkitAudioContext)(); } catch { ctx = null; return; }
  // master volume -> limiter -> speakers
  const comp = ctx.createDynamicsCompressor();
  comp.threshold.value = -8; comp.knee.value = 6; comp.ratio.value = 12; comp.attack.value = 0.002; comp.release.value = 0.12;
  out = ctx.createGain(); out.gain.value = MASTER; out.connect(comp).connect(ctx.destination);
  // iOS needs a sound started inside the first touch to unlock audio
  try { const b = ctx.createBuffer(1, 1, 22050), src = ctx.createBufferSource(); src.buffer = b; src.connect(ctx.destination); src.start(0); } catch {}
  ctx.resume?.();
  unlockCbs.splice(0).forEach((f) => { try { f(); } catch {} });
  for (const k of SAMPLES) {
    fetch(`assets/sfx/${k}.wav`).then((r) => r.arrayBuffer())
      .then((a) => new Promise((res, rej) => ctx.decodeAudioData(a, res, rej)))
      .then((b) => { buf[k] = b; }).catch(() => {});
  }
}
function sample(k) {
  if (!enabled || !ctx || !buf[k]) return false;
  try {
    const src = ctx.createBufferSource(), g = ctx.createGain();
    src.buffer = buf[k]; g.gain.value = VOL[k] ?? 0.6;
    src.connect(g).connect(out || ctx.destination); src.start(); return true;
  } catch { return false; }
}
function tone(freq, dur, type = 'square', vol = 0.06, slide = 0, delay = 0) {
  if (!enabled || !ctx) return;
  try {
    const t = ctx.currentTime + delay, o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type; o.frequency.setValueAtTime(freq, t);
    if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(30, freq + slide), t + dur);
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(out || ctx.destination); o.start(t); o.stop(t + dur + 0.02);
  } catch {}
}
// ---- element attack sounds (synthesised: noise + tones, no files) ----
let noiseBuf = null;
function noiseBuffer() {
  if (!noiseBuf) { noiseBuf = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate); const d = noiseBuf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; }
  return noiseBuf;
}
// filtered noise: type lowpass/highpass/bandpass, frequency sweeps f0 -> f1
function noise(dur, { type = 'bandpass', f0 = 1000, f1 = f0, q = 1, vol = 0.1, delay = 0, attack = 0.005, trem = 0 } = {}) {
  if (!enabled || !ctx) return;
  try {
    const t = ctx.currentTime + delay, src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    src.buffer = noiseBuffer(); src.loop = true; f.type = type; f.Q.value = q;
    f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(Math.max(40, f1), t + dur);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + attack); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    let node = src.connect(f).connect(g);
    if (trem) { const lfo = ctx.createOscillator(), lg = ctx.createGain(), tg = ctx.createGain(); lfo.frequency.value = trem; lg.gain.value = 0.5; tg.gain.value = 0.5; lfo.connect(lg).connect(tg.gain); node = node.connect(tg); lfo.start(t); lfo.stop(t + dur + 0.05); }
    node.connect(out || ctx.destination); src.start(t, Math.random() * 0.5); src.stop(t + dur + 0.05);
  } catch {}
}
// tone with vibrato (for bubbles, buzz, eerie wobble)
function wob(freq, dur, { type = 'sine', vol = 0.05, slide = 0, rate = 20, depth = 0, delay = 0 } = {}) {
  if (!enabled || !ctx) return;
  try {
    const t = ctx.currentTime + delay, o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type; o.frequency.setValueAtTime(freq, t);
    if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(30, freq + slide), t + dur);
    if (depth) { const l = ctx.createOscillator(), lg = ctx.createGain(); l.frequency.value = rate; lg.gain.value = depth; l.connect(lg).connect(o.frequency); l.start(t); l.stop(t + dur + 0.05); }
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(out || ctx.destination); o.start(t); o.stop(t + dur + 0.05);
  } catch {}
}
const rnd = (a, b) => a + Math.random() * (b - a);
// launch sounds: big = 0..1 (move strength); physical moves get a shorter swing
const CAST = {
  fire: (b) => { noise(0.35 + b * 0.2, { type: 'bandpass', f0: 300, f1: 1800, q: 0.8, vol: 0.12 }); for (let i = 0; i < 4 + b * 4; i++) noise(0.03, { type: 'highpass', f0: 2500, vol: 0.06, delay: rnd(0, 0.35) }); },
  water: (b) => { for (let i = 0; i < 3 + b * 3; i++) wob(rnd(300, 500), 0.09, { slide: rnd(400, 900), vol: 0.07, delay: i * 0.06 }); noise(0.3, { type: 'bandpass', f0: 1200, f1: 600, q: 2, vol: 0.04 }); },
  nature: (b) => { noise(0.4, { type: 'bandpass', f0: 2500, f1: 1800, q: 3, vol: 0.1, trem: 18 }); [1318, 1568, 1976].forEach((f, i) => tone(f, 0.12, 'triangle', 0.03, 0, i * 0.06)); },
  electric: (b) => { wob(110, 0.3 + b * 0.15, { type: 'sawtooth', vol: 0.05, rate: 55, depth: 60, slide: 200 }); for (let i = 0; i < 5; i++) noise(0.025, { type: 'highpass', f0: 4000, vol: 0.07, delay: rnd(0, 0.3) }); tone(1600, 0.15, 'square', 0.025, -900, 0.05); },
  earth: (b) => { noise(0.4 + b * 0.2, { type: 'lowpass', f0: 300, f1: 120, q: 1, vol: 0.16, attack: 0.04 }); tone(110, 0.25, 'square', 0.04, -50); },
  wind: (b) => { noise(0.45 + b * 0.2, { type: 'bandpass', f0: 600, f1: 3200, q: 4, vol: 0.22, attack: 0.08 }); noise(0.35, { type: 'bandpass', f0: 3000, f1: 900, q: 6, vol: 0.05, delay: 0.15 }); },
  light: (b) => { [1046, 1318, 1568, 2093].forEach((f, i) => tone(f, 0.18, 'triangle', 0.04, 0, i * 0.05)); noise(0.3, { type: 'highpass', f0: 6000, vol: 0.03, trem: 25 }); },
  dark: (b) => { wob(180, 0.5, { type: 'sawtooth', vol: 0.04, slide: -110, rate: 6, depth: 8 }); wob(186, 0.5, { type: 'sawtooth', vol: 0.03, slide: -115 }); noise(0.5, { type: 'lowpass', f0: 600, f1: 150, vol: 0.06, attack: 0.15 }); },
};
// impact sounds
const HIT = {
  fire: (c) => { noise(0.35, { type: 'lowpass', f0: 1800, f1: 200, vol: 0.2 }); tone(90, 0.2, 'sine', 0.12, -40); for (let i = 0; i < 6; i++) noise(0.02, { type: 'highpass', f0: 3000, vol: 0.05, delay: rnd(0.05, 0.4) }); },
  water: (c) => { noise(0.3, { type: 'highpass', f0: 1500, f1: 700, vol: 0.11 }); wob(600, 0.15, { slide: -400, vol: 0.07 }); for (let i = 0; i < 3; i++) wob(rnd(700, 1100), 0.06, { slide: 500, vol: 0.04, delay: 0.1 + i * 0.05 }); },
  nature: (c) => { noise(0.18, { type: 'bandpass', f0: 3000, f1: 1200, q: 2, vol: 0.2 }); tone(160, 0.12, 'triangle', 0.08, -60); noise(0.3, { type: 'bandpass', f0: 2200, q: 3, vol: 0.04, trem: 22, delay: 0.08 }); },
  electric: (c) => { noise(0.12, { type: 'highpass', f0: 2500, vol: 0.1 }); tone(900, 0.2, 'sawtooth', 0.045, -800); wob(70, 0.25, { type: 'square', vol: 0.05, rate: 40, depth: 30, delay: 0.03 }); },
  earth: (c) => { tone(80, 0.3, 'sine', 0.2, -45); noise(0.35, { type: 'lowpass', f0: 900, f1: 120, vol: 0.2 }); for (let i = 0; i < 5; i++) noise(0.03, { type: 'bandpass', f0: rnd(800, 1600), q: 3, vol: 0.06, delay: rnd(0.08, 0.35) }); },
  wind: (c) => { noise(0.22, { type: 'bandpass', f0: 4000, f1: 700, q: 3, vol: 0.26 }); tone(150, 0.12, 'triangle', 0.07, -60); },
  light: (c) => { tone(1568, 0.35, 'triangle', 0.06); tone(2093, 0.3, 'triangle', 0.04, 0, 0.04); noise(0.15, { type: 'highpass', f0: 5000, vol: 0.08 }); tone(140, 0.12, 'sine', 0.08, -60); },
  dark: (c) => { noise(0.3, { type: 'lowpass', f0: 200, f1: 1200, vol: 0.12, attack: 0.12 }); tone(60, 0.35, 'sine', 0.16, -25, 0.1); wob(300, 0.3, { type: 'sawtooth', vol: 0.03, slide: -220, delay: 0.1 }); },
};
export const sfx = {
  tap: () => sample('tap') || tone(660, 0.05, 'square', 0.035),
  ok: () => sample('ok') || (tone(660, 0.07), tone(990, 0.09, 'square', 0.05, 0, 0.07)),
  no: () => sample('no') || tone(180, 0.15, 'square', 0.05, -60),
  eat: () => sample('eat') || (tone(300, 0.06, 'triangle', 0.08), tone(420, 0.06, 'triangle', 0.08, 0, 0.1)),
  open: () => sample('open') || tone(880, 0.05, 'square', 0.03),
  close: () => sample('close') || tone(440, 0.05, 'square', 0.03),
  hit: () => tone(140, 0.12, 'sawtooth', 0.07, -80),
  crit: () => { tone(200, 0.1, 'sawtooth', 0.08, -120); tone(900, 0.12, 'square', 0.04, 0, 0.05); },
  miss: () => tone(500, 0.1, 'triangle', 0.04, -300),
  heal: () => { if (!sample('heal')) [523, 659, 784].forEach((f, i) => tone(f, 0.1, 'triangle', 0.06, 0, i * 0.07)); },
  level: () => { [523, 659, 784, 1046].forEach((f, i) => tone(f, 0.12, 'square', 0.05, 0, i * 0.09)); },
  evolve: () => { for (let i = 0; i < 10; i++) tone(220 + i * 70, 0.12, 'square', 0.04, 40, i * 0.08); tone(1046, 0.5, 'triangle', 0.07, 0, 0.85); },
  win: () => { [784, 784, 784, 1046].forEach((f, i) => tone(f, i === 3 ? 0.4 : 0.1, 'square', 0.05, 0, i * 0.12)); },
  lose: () => { [392, 330, 262].forEach((f, i) => tone(f, 0.2, 'triangle', 0.06, 0, i * 0.18)); },
  // element attack sounds; Typeless moves keep the plain sounds
  cast: (el, big = 0.5, phys = false) => { if (!CAST[el]) return sfx.zap(el); if (phys) noise(0.18, { type: 'bandpass', f0: 800, f1: 2400, q: 2, vol: 0.06 }); else CAST[el](big); },
  impact: (el, crit = false) => { if (!HIT[el]) return crit ? sfx.crit() : sfx.hit(); HIT[el](crit); if (crit) tone(900, 0.12, 'square', 0.04, 0, 0.05); },
  zap: (el) => tone(el === 'water' ? 900 : el === 'fire' ? 260 : el === 'electric' ? 1200 : 500, 0.18, el === 'electric' ? 'sawtooth' : 'square', 0.04, el === 'ice' ? 400 : -150),
};

// Plays a short demo of the game's sounds (Settings -> Test sound).
export function testSound() {
  unlockAudio(); ctx?.resume?.();
  const seq = [sfx.tap, sfx.ok, sfx.eat, sfx.heal, () => sfx.cast('fire'), () => sfx.impact('water'), () => sfx.cast('electric'), sfx.crit, sfx.level];
  seq.forEach((f, i) => setTimeout(f, 120 + i * 380));
  return !!ctx && enabled;
}
