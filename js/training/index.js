// Registry of interactive training minigames (one per stat). Add a game by adding a module here.
import strength from './strength.js';
import defense from './defense.js';
import endurance from './endurance.js';
import agility from './agility.js';
import intellect from './intellect.js';
export const MINIGAMES = { strength, defense, endurance, agility, intellect };
export { runTraining } from './runner.js';
