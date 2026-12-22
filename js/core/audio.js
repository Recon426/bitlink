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
  zap: (el) => tone(el === 'water' ? 900 : el === 'fire' ? 260 : el === 'electric' ? 1200 : 500, 0.18, el === 'electric' ? 'sawtooth' : 'square', 0.04, el === 'ice' ? 400 : -150),
};

// Plays a short demo of the game's sounds (Settings -> Test sound).
export function testSound() {
  unlockAudio(); ctx?.resume?.();
  const seq = [sfx.tap, sfx.ok, sfx.eat, sfx.heal, () => sfx.zap('light'), sfx.hit, sfx.crit, sfx.level];
  seq.forEach((f, i) => setTimeout(f, 120 + i * 380));
  return !!ctx && enabled;
}
