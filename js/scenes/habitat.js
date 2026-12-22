// The partner's home: autonomous wandering, reactions, feeding, play, sleep.
import { W, H, GROUND_Y, background, drawAmbient, timeOfDay } from './world.js';
import { drawSprite, Particles, bubble, moveBubble, floatText } from './engine.js';
import { spriteHeight as formHeight } from '../sprites/provider.js';
import { homeForm } from '../systems/care.js';
import { ensureTeam } from '../systems/team.js';

const FLOOR0 = GROUND_Y + 14, FLOOR1 = H - 10;
const rand = (a, b) => a + Math.random() * (b - a);

export class HabitatScene {
  constructor(game) {
    this.g = game; this.parts = new Particles();
    this.pet = { x: W / 2, y: (FLOOR0 + FLOOR1) / 2 + 6, dir: 1, anim: 'idle', state: 'idle', until: 0, tx: 0, ty: 0, t0: 0 };
    this.items = []; this.queue = []; this.nextChat = performance.now() + rand(12000, 22000); this.zT = 0;
  }
  get s() { return this.g.s; }
  get formId() { return homeForm(this.s); }
  enter() { this.tod = timeOfDay(); }

  setAnim(a, now = performance.now()) { if (this.pet.anim !== a) { this.pet.anim = a; this.pet.t0 = now; } }
  headY() { return this.pet.y - formHeight(this.formId) - 8; }
  say(text, ms) { bubble(text, this.pet.x, this.headY(), ms); }

  // ---- behaviours -------------------------------------------------------
  walkTo(x, y, then) { const p = this.pet; p.state = 'walk'; p.tx = Math.max(20, Math.min(W - 20, x)); p.ty = Math.max(FLOOR0, Math.min(FLOOR1, y)); p.then = then; }
  act(anim, ms, then) { const p = this.pet; p.state = 'act'; this.setAnim(anim); p.until = performance.now() + ms; p.then = then; }

  feed(itemId) {
    const x = Math.max(30, Math.min(W - 30, this.pet.x + (this.pet.x > W / 2 ? -26 : 26)));
    const it = { kind: itemId, x, y: -10, vy: 0, ground: this.pet.y };
    this.items.push(it);
    this.walkTo(x - 10 * Math.sign(x - this.pet.x || 1), this.pet.y, () => {
      this.pet.dir = Math.sign(it.x - this.pet.x) || 1;
      this.act('eat', 1400, () => { this.items = this.items.filter((i) => i !== it); this.parts.burst('heart', this.pet.x, this.headY() + 6, 3, { speed: 20, g: -10 }); this.act('happy', 900); });
      for (let i = 0; i < 6; i++) setTimeout(() => this.parts.add('spark', it.x, it.y - 2, { col: '#e6b070', g: 60, vy: -30, life: 0.6 }), i * 200);
    });
  }
  play() {
    const ball = { kind: 'ball', x: this.pet.x < W / 2 ? W - 20 : 20, y: GROUND_Y - 20, vx: 0, vy: -40, ground: this.pet.y, bounce: true };
    ball.vx = (this.pet.x - ball.x) * 0.9;
    this.items.push(ball);
    setTimeout(() => this.walkTo(ball.x + ball.vx * 0.9, this.pet.y, () => { this.items = this.items.filter((i) => i !== ball); this.parts.burst('note', this.pet.x, this.headY() + 4, 4, { speed: 25, g: -5 }); this.act('happy', 1500); }), 350);
  }
  celebrate(text) { this.act('happy', 1500); this.parts.burst('spark', this.pet.x, this.headY() + 10, 14, { col: '#ffd23f', speed: 50, size: 2 }); if (text) this.say(text); }
  hearts() { this.parts.burst('heart', this.pet.x, this.headY() + 8, 4, { speed: 22, g: -12 }); }
  trainPose(anim) { this.pet.state = 'act'; this.setAnim(anim); this.pet.until = Infinity; this.pet.then = null; }
  release() { this.pet.state = 'idle'; this.pet.until = performance.now() + 500; this.setAnim('idle'); }

  swipe(dir) { this.g.swapPartner?.(dir); }
  tap(x, y) {
    if (this.g.locked) return;
    const p = this.pet, h = formHeight(this.formId);
    if (Math.abs(x - p.x) < Math.max(14, h * 0.45) && y < p.y + 4 && y > p.y - h - 6) {
      this.g.onPet();
    } else if (!this.s.p.sleeping && p.state !== 'act') {
      this.walkTo(x, y);
      this.parts.add('spark', x, y, { vx: 0, vy: -10, life: 0.5, col: '#ffffff', size: 2 });
    }
  }

  update(dt, now) {
    const p = this.pet, s = this.s;
    this.parts.update(dt);
    for (const it of this.items) {
      if (it.bounce) { it.x += it.vx * dt; it.vy += 160 * dt; it.y += it.vy * dt; if (it.y > it.ground) { it.y = it.ground; it.vy = -Math.abs(it.vy) * 0.6; it.vx *= 0.8; } }
      else if (it.y < it.ground) { it.vy += 220 * dt; it.y = Math.min(it.ground, it.y + it.vy * dt); }
    }
    if (s.p.sleeping) {
      if (p.state !== 'sleep') { p.state = 'sleep'; this.setAnim('sleep', now); }
      if ((this.zT -= dt) <= 0) { this.zT = 1.4; this.parts.add('z', p.x + 6 * p.dir, this.headY() + 10, { vx: 6, vy: -10, life: 2.2 }); }
      return;
    }
    if (p.state === 'sleep') { p.state = 'idle'; p.until = now + 1500; this.setAnim('happy', now); }
    if (p.state === 'walk') {
      const dx = p.tx - p.x, dy = p.ty - p.y, d = Math.hypot(dx, dy), sp = s.p.energy < 15 ? 14 : 26;
      this.setAnim('walk', now);
      if (Math.abs(dx) > 0.5) p.dir = Math.sign(dx);
      if (d < 1.5) { p.state = 'idle'; p.until = now + rand(1200, 3500); this.setAnim('idle', now); const t = p.then; p.then = null; t?.(); }
      else { p.x += (dx / d) * sp * dt; p.y += (dy / d) * sp * dt; }
    } else if (p.state === 'act') {
      if (now > p.until) { p.state = 'idle'; p.until = now + rand(1000, 2500); this.setAnim(this.restAnim(), now); const t = p.then; p.then = null; t?.(); }
    } else if (now > p.until) {
      const r = Math.random();
      if (s.p.energy < 15 && r < 0.6) { this.act('tired', 3000); if (Math.random() < 0.4) this.parts.add('sweat', p.x + 6, this.headY() + 8, { vy: 10, vx: 0, life: 0.8 }); }
      else if (s.p.happy >= 80 && r < 0.25) this.act('happy', 900);
      else if (r < 0.75) this.walkTo(rand(24, W - 24), rand(FLOOR0, FLOOR1));
      else { p.until = now + rand(1500, 3000); if (Math.random() < 0.5) p.dir *= -1; }
      if (p.state === 'idle') this.setAnim(this.restAnim(), now);
    }
    if (now > this.nextChat && !this.g.locked) {
      this.nextChat = now + rand(20000, 40000);
      const ev = s.p.energy < 15 ? 'tired' : s.p.hunger < 30 ? 'hungry' : 'idle';
      this.g.companion.say(ev).then((t) => this.say(t, 2600));
    }
  }
  restAnim() { return this.s.p.energy < 15 ? 'tired' : 'idle'; }

  // Team page dots along the bottom, plus a slide-in when arriving from a swipe.
  drawTeam(x, now) {
    const t = this._team || [], n = t.length; if (n < 2) return;
    const cur = t.indexOf(this.s.p.species), w = n * 7 - 3, x0 = Math.round(W / 2 - w / 2), y = H - 5;
    for (let i = 0; i < n; i++) { x.fillStyle = i === cur ? '#ffffff' : 'rgba(255,255,255,.4)'; x.fillRect(x0 + i * 7, y, 4, 2); }
    if (this.slide && now - this.slide.t < 260) { const k = 1 - (now - this.slide.t) / 260; x.fillStyle = `rgba(0,0,0,${0.6 * k})`; x.fillRect(0, 0, W, H); }
  }
  draw(x, now) {
    if (now % 60000 < 20) this.tod = timeOfDay();
    x.drawImage(background(this.s.habitat, this.tod), 0, 0);
    drawAmbient(x, this.s.habitat, this.tod, now);
    this._team = ensureTeam(this.s);
    // bed pod
    const bx = 178, by = H - 20;
    x.fillStyle = '#00000033'; x.fillRect(bx - 12, by + 2, 24, 3);
    x.fillStyle = '#3a4a6a'; x.fillRect(bx - 12, by - 6, 24, 8); x.fillStyle = '#4fd6ff'; x.fillRect(bx - 10, by - 5, 20, 2);
    // items
    for (const it of this.items) drawItem(x, it);
    const p = this.pet;
    drawSprite(x, this.formId, p.anim, now - p.t0, p.x, p.y, { dir: p.dir });
    this.parts.draw(x);
    moveBubble(p.x, this.headY());
    if (this.s.p.sleeping) { x.fillStyle = '#06081888'; x.fillRect(0, 0, W, H); }
    this.drawTeam(x, now);
  }
}

export function drawItem(x, it) {
  const X = Math.round(it.x), Y = Math.round(it.y);
  x.fillStyle = '#00000033'; x.fillRect(X - 4, Math.round(it.ground ?? Y) + 1, 8, 2);
  if (it.kind === 'ball') { x.fillStyle = '#ff5a5a'; x.fillRect(X - 3, Y - 6, 6, 6); x.fillStyle = '#ffffff'; x.fillRect(X - 3, Y - 4, 6, 2); x.fillRect(X - 2, Y - 6, 1, 1); return; }
  if (it.kind === 'berry') { x.fillStyle = '#c03aa0'; x.fillRect(X - 3, Y - 5, 6, 5); x.fillStyle = '#ff7ad0'; x.fillRect(X - 2, Y - 4, 2, 2); x.fillStyle = '#3aa04a'; x.fillRect(X - 1, Y - 7, 3, 2); return; }
  if (it.kind === 'cookie') { x.fillStyle = '#c8904a'; x.fillRect(X - 4, Y - 6, 8, 6); x.fillRect(X - 3, Y - 7, 6, 8); x.fillStyle = '#4a2a14'; x.fillRect(X - 2, Y - 5, 1, 1); x.fillRect(X + 1, Y - 3, 1, 1); x.fillRect(X - 1, Y - 2, 1, 1); return; }
  if (it.kind === 'exp_shard') { x.fillStyle = '#4fd6ff'; x.fillRect(X - 2, Y - 9, 4, 9); x.fillRect(X - 3, Y - 6, 6, 4); x.fillStyle = '#ffffff'; x.fillRect(X - 1, Y - 8, 1, 4); return; }
  if (it.kind === 'turbo_patch') { x.fillStyle = '#2a2f3a'; x.fillRect(X - 4, Y - 6, 8, 6); x.fillStyle = '#ffd23f'; x.fillRect(X - 1, Y - 6, 2, 3); x.fillRect(X - 2, Y - 3, 3, 1); x.fillRect(X, Y - 2, 1, 2); return; }
  if (it.kind === 'tonic') { x.fillStyle = '#4fd6ff'; x.fillRect(X - 2, Y - 8, 5, 8); x.fillStyle = '#ffffff'; x.fillRect(X - 1, Y - 10, 3, 2); return; }
  if (it.kind === 'feast') { x.fillStyle = '#e8e8f0'; x.fillRect(X - 7, Y - 2, 14, 2); x.fillStyle = '#c86a2a'; x.fillRect(X - 5, Y - 7, 10, 5); x.fillStyle = '#ffd23f'; x.fillRect(X - 3, Y - 8, 6, 2); return; }
  if (it.kind === 'link_chip') { x.fillStyle = '#2ad08a'; x.fillRect(X - 4, Y - 6, 8, 6); x.fillStyle = '#ffd23f'; x.fillRect(X - 3, Y - 7, 1, 1); x.fillRect(X + 2, Y - 7, 1, 1); return; }
  // meat
  x.fillStyle = '#b0502a'; x.fillRect(X - 4, Y - 6, 7, 6); x.fillStyle = '#e07a4a'; x.fillRect(X - 3, Y - 5, 4, 2);
  x.fillStyle = '#f4ecd8'; x.fillRect(X + 3, Y - 4, 4, 2); x.fillRect(X + 6, Y - 5, 2, 4);
}
