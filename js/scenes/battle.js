// Battle presentation: plays engine events as animations.
import { W, H, GROUND_Y, background, drawAmbient, timeOfDay } from './world.js';
import { drawZone } from './net.js';
import { drawSprite, drawMoveFrame, Particles, floatText, banner, flash, sleep, getOverlay } from './engine.js';
import { spriteHeight as formHeight, moveAnim } from '../sprites/provider.js';
import { getFormEntry } from '../data/species.js';
import { playEvoCutscene } from '../ui/evoscene.js';
import * as Music from '../core/music.js';
import { ELEMENTS, STATUS } from '../data/types.js';
import { getMove } from '../data/moves.js';
import { sfx } from '../core/audio.js';
import { moveLook, shot, impact, drawEfx } from './movefx.js';

export const POS = { e: { x: 148, y: 108 }, p: { x: 50, y: 156 } };
// team battles: my partner up front, my friend's partner just behind
const POS_TEAM = { e: { x: 150, y: 108 }, p: { x: 62, y: 158 }, a: { x: 24, y: 134 } };
const SIDES = (b) => (b.a ? ['e', 'a', 'p'] : ['e', 'p']);
const facing = (side) => (side === 'e' ? -1 : 1);
const opp = (side) => (side === 'e' ? 'p' : 'e');

export class BattleScene {
  constructor(game, b, theme) {
    this.g = game; this.b = b; this.theme = theme; this.tod = timeOfDay();
    this.parts = new Particles();
    this.fx = { p: this.blank('p'), e: this.blank('e'), a: this.blank('a') };
    this.pos = b.a ? POS_TEAM : POS;
    this.proj = []; this.efx = [];
    this.shake = 0;
    this.dim = 0; this.pillar = null;
  }
  blank(side) { return { anim: 'idle', t0: 0, dx: 0, dy: 0, alpha: 1, tint: null, tintAmt: 0, form: null, guard: false, aura: 0 }; }
  formOf(side) { return this.fx[side].form || this.b[side].formId; }
  setAnim(side, a) { this.fx[side].anim = a; this.fx[side].t0 = performance.now(); }
  center(side) { const f = this.formOf(side); return { x: this.pos[side].x, y: this.pos[side].y - formHeight(f) * 0.45 }; }
  top(side) { return this.pos[side].y - formHeight(this.formOf(side)) - 4; }

  update(dt) {
    this.parts.update(dt);
    for (const pr of this.proj) { pr.t += dt / pr.dur; }
    this.proj = this.proj.filter((p) => p.t < 1);
    this.shake = Math.max(0, this.shake - dt * 30);
  }
  draw(x, now) {
    const sx = this.shake ? Math.round((Math.random() - 0.5) * this.shake) : 0;
    x.save(); x.translate(sx, 0);
    if (this.theme.startsWith('net:')) drawZone(x, this.theme.slice(4), 130, now);
    else { x.drawImage(background(this.theme, this.tod), 0, 0); drawAmbient(x, this.theme, this.tod, now); }
    // platforms
    for (const side of SIDES(this.b)) { x.fillStyle = '#00000026'; x.beginPath(); x.ellipse(this.pos[side].x, this.pos[side].y + 1, side === 'e' ? 30 : side === 'a' ? 28 : 36, side === 'a' ? 6 : 7, 0, 0, Math.PI * 2); x.fill(); }
    for (const side of SIDES(this.b)) {
      const f = this.fx[side], P = this.pos[side];
      if (f.aura > 0) this.drawAura(x, side, now);
      if (f.move) {
        const fr = f.move.a.frames, i = Math.max(0, Math.min(fr.length - 1, Math.floor((now - f.move.t0) / f.move.ms)));
        drawMoveFrame(x, fr[i], f.move.a.res, P.x + f.dx, P.y + f.dy, facing(side), { alpha: f.alpha });
      } else drawSprite(x, this.formOf(side), f.anim, now - f.t0, P.x + f.dx, P.y + f.dy, { dir: facing(side), alpha: f.alpha, tint: f.tint, tintAmt: f.tintAmt, shadow: f.alpha > 0.5 });
      if (f.guard) { const c = this.center(side); x.strokeStyle = '#7fd8ffcc'; x.lineWidth = 1; x.beginPath(); x.arc(c.x + f.dx, c.y, formHeight(this.formOf(side)) * 0.6 + 2 + Math.sin(now / 120), 0, Math.PI * 2); x.stroke(); }
    }
    for (const pr of this.proj) this.drawProj(x, pr, now);
    drawEfx(this, x, now);
    if (this.pillar) this.drawPillar(x, now);
    this.parts.draw(x);
    x.restore();
    if (this.dim > 0) { x.fillStyle = `rgba(4,6,20,${this.dim})`; x.globalCompositeOperation = 'multiply'; x.fillRect(0, 0, W, H); x.globalCompositeOperation = 'source-over'; }
  }
  drawPillar(x, now) {
    const p = this.pillar, k = Math.max(0, Math.min(1, (now - p.t0) / 180)), c = this.center(p.on);
    if (k <= 0 || p.a <= 0) return;
    const w = (10 + Math.sin(now / 40) * 2) * k;
    const g = x.createLinearGradient(c.x - w, 0, c.x + w, 0);
    g.addColorStop(0, 'rgba(255,230,120,0)'); g.addColorStop(0.5, `rgba(255,250,210,${0.9 * p.a})`); g.addColorStop(1, 'rgba(255,230,120,0)');
    x.fillStyle = g; x.fillRect(c.x - w, 0, w * 2, this.pos[p.on].y + 2);
    x.fillStyle = `rgba(255,240,160,${0.5 * p.a})`; x.beginPath(); x.ellipse(c.x, this.pos[p.on].y, w * 2.2, 4, 0, 0, Math.PI * 2); x.fill();
  }
  drawAura(x, side, now) {
    const c = this.center(side), r = formHeight(this.formOf(side)) * 0.7 * this.fx[side].aura;
    for (let i = 0; i < 3; i++) { x.strokeStyle = `rgba(79,214,255,${0.5 - i * 0.15})`; x.lineWidth = 1; x.beginPath(); x.arc(c.x, c.y, r + i * 4 + Math.sin(now / 80 + i) * 2, 0, Math.PI * 2); x.stroke(); }
  }
  drawProj(x, pr) {
    const t = pr.t, a = this.center(pr.from), b = this.center(pr.to);
    const px = a.x + (b.x - a.x) * t, py = a.y + (b.y - a.y) * t - Math.sin(t * Math.PI) * 14;
    x.fillStyle = pr.col; const r = pr.size;
    x.fillRect(Math.round(px - r), Math.round(py - r), r * 2, r * 2);
    x.fillStyle = '#ffffff'; x.fillRect(Math.round(px - r / 2), Math.round(py - r / 2), r, r);
    if (Math.random() < 0.7) this.parts.add('spark', px, py, { col: pr.col, vx: (Math.random() - 0.5) * 20, vy: (Math.random() - 0.5) * 20, life: 0.35, size: 1 });
  }

  // ---- event playback -----------------------------------------------------
  async play(events, hud) {
    for (const e of events) {
      hud.view = e.view || null; // HUD shows this step's state, not the end of the turn
      switch (e.t) {
        case 'move': await this.playMove(e, hud); break;
        case 'guard': this.fx[e.who].guard = true; this.setAnim(e.who, 'guard'); hud.msg(`${this.b[e.who].name} guards!`); sfx.tap(); await sleep(650); this.setAnim(e.who, 'idle'); break;
        case 'item': {
          hud.msg(`${this.b[e.who].name} used an item!`); sfx.heal();
          const c = this.center(e.who); this.parts.burst('spark', c.x, c.y, 16, { col: '#7dff8a', speed: 40, size: 2 });
          if (e.heal) floatText('+' + e.heal, c.x, this.top(e.who), '#7dff8a');
          if (e.buffs) Object.keys(e.buffs).forEach((k, i) => setTimeout(() => floatText(`${{ atk: 'ATK', spa: 'SP.ATK', def: 'DEF', spd: 'SPD' }[k]} up`, c.x, this.top(e.who) - 6 - i * 7, '#ffd23f'), i * 250));
          hud.update(); await sleep(800); break;
        }
        case 'evolve': await this.playEvolve(e, hud); break;
        case 'revert': await this.playRevert(e, hud); break;
        case 'dot': {
          const c = this.center(e.who); this.fx[e.who].tint = STATUS[e.st].color; this.fx[e.who].tintAmt = 0.5;
          floatText('-' + e.dmg, c.x, this.top(e.who), STATUS[e.st].color); hud.msg(`${this.b[e.who].name} is hurt by ${STATUS[e.st].name.toLowerCase()}!`);
          hud.update(); await sleep(600); this.fx[e.who].tint = null; break;
        }
        case 'cure': hud.msg(`${this.b[e.who].name} recovered from ${STATUS[e.st].name.toLowerCase()}.`); hud.update(); await sleep(500); break;
        case 'text': hud.msg(e.msg); await sleep(700); break;
        case 'faint': {
          const f = this.fx[e.who]; hud.msg(`${this.b[e.who].name} is out of energy!`); this.setAnim(e.who, 'hurt');
          for (let i = 0; i <= 10; i++) { f.alpha = 1 - i / 10; f.dy = i * 1.5; await sleep(45); }
          break;
        }
        case 'run': hud.msg('Got away safely!'); await sleep(600); break;
      }
    }
    this.fx.p.guard = this.b.p.guarding; this.fx.e.guard = this.b.e.guarding; if (this.b.a) this.fx.a.guard = this.b.a.guarding;
  }

  async playMove(e, hud) {
    const att = e.who, def = e.tgt || opp(att), mv = getMove(e.move);
    const col = ELEMENTS[mv.el]?.color || '#fff';
    hud.msg(`${this.b[att].name} used ${mv.n}!`);
    const dir = facing(att);
    const anim = moveAnim(this.formOf(att), e.move);
    if (anim) return this.playSignature(e, hud, anim, mv, col, dir);
    this.setAnim(att, mv.anim || 'attack'); // e.g. defensive techniques use the guard pose
    if (mv.k === 'x') {
      const c = this.center(att); this.parts.burst('spark', c.x, c.y, 18, { col, speed: 35, size: 2 }); sfx.heal();
      await sleep(500);
      if (e.heal) floatText('+' + e.heal, c.x, this.top(att), '#7dff8a');
      if (e.buff) floatText(`${e.buff.stat.toUpperCase()} up`, c.x, this.top(att) + 10, '#ffd23f', 12);
      hud.update(); await sleep(550); this.setAnim(att, 'idle'); return;
    }
    const look = moveLook(e.move, mv);
    if (mv.k === 'p') {
      shot(this, { ...look, shot: 'dash' }, att, def, 200); sfx.cast(mv.el, mv.p / 100, true);
      for (let i = 0; i <= 6; i++) { this.fx[att].dx = dir * i * 7; this.fx[att].dy = -dir * i * 3.5; await sleep(18); }
    } else {
      sfx.cast(mv.el, mv.p / 100);
      if (look.shot === 'dash' || look.shot === 'none') this.proj.push({ from: att, to: def, t: 0, dur: 0.35, col, size: 2 + Math.min(3, Math.floor(mv.p / 30)) });
      else shot(this, look, att, def, 350);
      await sleep(360);
    }
    const c = this.center(def);
    if (e.miss) { floatText('Miss', c.x, this.top(def), '#c9ced6'); sfx.miss(); this.fx[def].dx = -dir * 8; await sleep(250); this.fx[def].dx = 0; }
    else {
      sfx.impact(mv.el, e.crit);
      this.shake = e.crit ? 6 : 3;
      this.setAnim(def, 'hurt'); this.fx[def].tint = '#ffffff'; this.fx[def].tintAmt = 0.85;
      impact(this, look, def, e.crit);
      floatText((e.crit ? 'CRIT ' : '') + e.dmg, c.x, this.top(def), e.crit ? '#ffd23f' : '#ffffff', e.crit ? 20 : 16);
      hud.update();
      await sleep(90); this.fx[def].tint = null; await sleep(90); this.fx[def].tint = '#ffffff'; await sleep(70); this.fx[def].tint = null;
      const notes = [];
      if (e.eff > 1) notes.push(['SUPER EFFECTIVE!', '#ffd23f']); else if (e.eff < 1) notes.push(['NOT VERY EFFECTIVE', '#9aa6bd']);
      if (e.guarded) notes.push(['Guarded', '#7fd8ff']);
      if (e.inflict) notes.push([STATUS[e.inflict].name + '!', STATUS[e.inflict].color]);
      if (e.debuff) notes.push([`${e.debuff.stat.toUpperCase()} down`, '#ff8a8a']);
      if (e.heal) floatText('+' + e.heal, this.center(att).x, this.top(att), '#7dff8a');
      if (notes.length) hud.msg(notes.map((n) => n[0]).join(' · '));
      notes.forEach((n, i) => setTimeout(() => floatText(n[0], c.x, this.top(def) + 14, n[1], 11), 150 + i * 220));
    }
    if (mv.k === 'p') for (let i = 6; i >= 0; i--) { this.fx[att].dx = dir * i * 7; this.fx[att].dy = -dir * i * 3.5; await sleep(16); }
    await sleep(380);
    this.setAnim(att, 'idle'); if (this.b[def].hp > 0) this.setAnim(def, 'idle');
  }

  // Signature attack: plays the hand-drawn frames, hit lands on the impact frame.
  async playSignature(e, hud, anim, mv, col, dir) {
    const att = e.who, def = e.tgt || opp(att), F = this.fx[att];
    const stage = getFormEntry(this.formOf(att))?.form.stage || 1;
    const ms = 1000 / 12, ultimate = e.move === 'heavens_ascension';
    banner(mv.n); sfx.cast(mv.el, mv.p / 100);
    F.move = { a: anim, t0: performance.now(), ms };
    if (ultimate) for (let i = 0; i <= 8; i++) { this.dim = i * 0.06; await sleep(25); }
    // charge sparkles grow with the evolution stage
    const c0 = this.center(att);
    this.parts.burst('spark', c0.x, c0.y, 6 + stage * 4, { col, speed: 20 + stage * 8, size: 1 + (stage > 2 ? 1 : 0), life: 0.5 });
    await sleep(Math.max(0, anim.impact * ms - (ultimate ? 220 : 0)));
    const look = moveLook(e.move, mv);
    if (look.shot !== 'dash' && look.shot !== 'none' && !ultimate) { shot(this, look, att, def, 240); await sleep(mv.k === 'p' ? 120 : 240); }
    if (mv.k === 'p') { shot(this, { ...look, shot: 'dash' }, att, def, 160); for (let i = 0; i <= 4; i++) { F.dx = dir * i * 6; await sleep(14); } }
    if (ultimate) { this.pillar = { on: def, t0: performance.now(), a: 1 }; await sleep(200); }
    const c = this.center(def);
    if (e.miss) { floatText('Miss', c.x, this.top(def), '#c9ced6'); sfx.miss(); this.fx[def].dx = -dir * 8; await sleep(250); this.fx[def].dx = 0; }
    else {
      sfx.impact(mv.el, e.crit);
      this.shake = (e.crit ? 6 : 3) + stage;
      if (stage >= 4) flash();
      this.setAnim(def, 'hurt'); this.fx[def].tint = '#ffffff'; this.fx[def].tintAmt = 0.85;
      impact(this, look, def, e.crit || stage >= 4);
      floatText((e.crit ? 'CRIT ' : '') + e.dmg, c.x, this.top(def), e.crit ? '#ffd23f' : '#ffffff', e.crit ? 20 : 16);
      hud.update();
      await sleep(90); this.fx[def].tint = null; await sleep(90); this.fx[def].tint = '#ffffff'; await sleep(70); this.fx[def].tint = null;
      const notes = [];
      if (e.eff > 1) notes.push(['SUPER EFFECTIVE!', '#ffd23f']); else if (e.eff < 1) notes.push(['NOT VERY EFFECTIVE', '#9aa6bd']);
      if (e.guarded) notes.push(['Guarded', '#7fd8ff']);
      if (e.inflict) notes.push([STATUS[e.inflict].name + '!', STATUS[e.inflict].color]);
      if (e.debuff) notes.push([`${e.debuff.stat.toUpperCase()} down`, '#ff8a8a']);
      if (notes.length) hud.msg(notes.map((n) => n[0]).join(' · '));
      notes.forEach((n, i) => setTimeout(() => floatText(n[0], c.x, this.top(def) + 14, n[1], 11), 150 + i * 220));
      if (e.heal) {
        const ca = this.center(att); sfx.heal();
        for (let i = 0; i < 14; i++) this.parts.add('spark', ca.x + (Math.random() - 0.5) * 30, this.pos[att].y - Math.random() * 10, { col: i % 2 ? '#7dff8a' : '#fff6b0', vx: 0, vy: -30 - Math.random() * 30, life: 0.9, size: 2 });
        floatText('+' + e.heal, ca.x, this.top(att), '#7dff8a');
      }
    }
    if (mv.k === 'p') for (let i = 4; i >= 0; i--) { F.dx = dir * i * 6; await sleep(14); }
    // let the remaining frames finish, then settle
    const left = anim.frames.length * ms - (performance.now() - F.move.t0);
    if (left > 0) await sleep(left);
    if (this.pillar) { for (let i = 10; i >= 0; i--) { this.pillar.a = i / 10; this.dim = Math.min(this.dim, i * 0.05); await sleep(25); } this.pillar = null; }
    this.dim = 0; F.move = null; F.dx = 0;
    await sleep(200);
    this.setAnim(att, 'idle'); if (this.b[def].hp > 0) this.setAnim(def, 'idle');
  }

  async playEvolve(e, hud) {
    const side = e.who, f = this.fx[side], c = () => this.center(side);
    if (side === 'p') {
      // full-screen evolution scene for the partner (skippable), then a short in-battle landing
      hud.msg(`${this.g.formName(e.from)} updating...`);
      Music.play('evo');
      await playEvoCutscene(this.g, { from: e.from, to: e.to, warp: e.warp, name: this.g.formName(e.to) });
      Music.play('battle');
      f.form = null; f.tint = null; f.aura = 1.2; flash();
      this.parts.burst('spark', c().x, c().y, 30, { col: '#4fd6ff', speed: 80, size: 2 });
      this.setAnim(side, 'happy'); hud.update(); await sleep(700);
      this.setAnim(side, 'idle'); f.aura = 0.35;
      hud.msg(`${this.g.formName(e.to)} update complete!`); await sleep(400);
      return;
    }
    f.form = e.from; sfx.evolve();
    hud.msg(`${this.g.formName(e.from)} updating...`);
    f.aura = 0.6;
    for (let i = 0; i < 14; i++) {
      this.parts.add('spark', c().x + (Math.random() - 0.5) * 40, this.pos[side].y, { col: i % 2 ? '#4fd6ff' : '#ffffff', vx: 0, vy: -60 - Math.random() * 40, life: 0.8, size: 2 });
      f.tint = '#ffffff'; f.tintAmt = Math.min(1, i / 8);
      if (i > 6) f.form = i % 2 ? e.to : e.from;
      f.aura = 0.6 + i * 0.06;
      await sleep(i < 7 ? 110 : 80);
    }
    flash(); f.form = null; f.tint = null; f.aura = 1.2;
    this.parts.burst('spark', c().x, c().y, 30, { col: '#4fd6ff', speed: 80, size: 2 });
    const name = this.g.formName(e.to);
    banner(name, 'UPDATE COMPLETE!');
    this.setAnim(side, 'happy');
    hud.update(); await sleep(1500);
    this.setAnim(side, 'idle'); f.aura = side === 'e' ? 0 : 0.35;
    hud.msg(`${this.b[side].autoName ? this.g.formName(e.from) : this.b[side].name} became ${name}!`); await sleep(400);
  }
  async playRevert(e, hud) {
    const side = e.who, f = this.fx[side];
    f.form = e.from;
    for (let i = 0; i < 6; i++) { f.tint = '#ffffff'; f.tintAmt = 0.4 + i * 0.1; await sleep(70); f.tint = null; await sleep(50); }
    f.form = null; f.aura = 0; this.parts.burst('spark', this.center(side).x, this.center(side).y, 14, { col: '#9aa6bd', speed: 30 });
    hud.update();
    const who = this.b[side].autoName ? this.g.formName(e.from) : this.b[side].name;
    hud.msg(e.forced ? `${who} ran out of Link energy and reverted!` : `${who} reverted to ${this.g.formName(e.to)}.`);
    if (e.forced) this.setAnim(side, 'tired');
    await sleep(900); this.setAnim(side, 'idle');
  }
}
