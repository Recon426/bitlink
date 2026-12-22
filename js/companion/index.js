// Companion: the partner's persistent identity + memory, independent of any AI provider.
import { ScriptedBrain } from './brain.js';
import { getSpecies } from '../data/species.js';

const MAX_MEMORY = 60;

export class Companion {
  constructor(state) { this.s = state; this.brain = new ScriptedBrain(); this.fallback = this.brain; }
  setBrain(brain) { this.brain = brain || this.fallback; } // future: AI providers plug in here

  identity() {
    const p = this.s.p, sp = getSpecies(p.species);
    return { name: p.name, speciesId: sp.id, species: sp.name, personality: sp.personality, level: p.level, bond: Math.floor(p.bond), born: this.s.created };
  }
  context() {
    const p = this.s.p;
    return { ...this.identity(), mood: { happy: p.happy, hunger: p.hunger, energy: p.energy }, memories: this.s.memory.slice(-12) };
  }
  remember(type, detail = '') {
    this.s.memory.push({ t: Date.now(), type, detail });
    if (this.s.memory.length > MAX_MEMORY) this.s.memory.splice(0, this.s.memory.length - MAX_MEMORY);
  }
  async say(event) {
    const ctx = this.context();
    try { const r = await this.brain.respond(event, ctx); if (r) return r; } catch {}
    return this.fallback.respond(event, ctx);
  }
}
