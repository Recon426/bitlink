// First-run partner selection + naming.
import { SPECIES as ALL, STAGE_NAMES } from '../data/species.js';
import { LORE } from '../data/lore.js';
// Only the creator's own families (the ones with written canon) are offered as partners.
const SPECIES = ALL.filter((s) => LORE[s.id]);
import { ELEMENTS } from '../data/types.js';
import { elIcon } from './icons.js';
import { setScene, drawSprite, Particles } from '../scenes/engine.js';
import { background, drawAmbient, timeOfDay, W, H } from '../scenes/world.js';
import { icon } from './icons.js';
import { esc, openSheet, closeSheet } from './dom.js';
import { sfx } from '../core/audio.js';

export function runSelect(game) {
  return new Promise((resolve) => {
    let i = 0, anim = 'idle', t0 = performance.now();
    const parts = new Particles(), tod = timeOfDay();
    const scene = {
      update(dt) { parts.update(dt); },
      draw(x, now) {
        x.drawImage(background('meadow', tod), 0, 0); drawAmbient(x, 'meadow', tod, now);
        x.fillStyle = '#ffffff33'; x.beginPath(); x.ellipse(W / 2, 142, 40, 9, 0, 0, Math.PI * 2); x.fill();
        drawSprite(x, SPECIES[i].id, anim, now - t0, W / 2, 142, { scale: 2 });
        parts.draw(x);
        x.fillStyle = '#0e1320cc'; x.fillRect(0, 0, W, 16);
        x.fillStyle = '#ffd23f'; x.font = '10px "Pixelify Sans", monospace'; x.textAlign = 'center'; x.fillText('CHOOSE YOUR PARTNER', W / 2, 11);
      },
      tap() { anim = 'happy'; t0 = performance.now(); parts.burst('heart', W / 2, 100, 4, { speed: 25, g: -10 }); sfx.tap(); setTimeout(() => (anim = 'idle'), 700); },
    };
    setScene(scene);
    document.getElementById('pname').textContent = 'New partner';
    document.getElementById('plv').textContent = `${SPECIES.length} to choose`;
    document.getElementById('bits').textContent = '—';
    const render = () => {
      const s = SPECIES[i], L = LORE[s.id], b = s.base, max = { hp: 72, atk: 16, spa: 16, def: 16, spd: 17 };
      const st = (k, n) => `<div class="meter"><b>${n}<em>${b[k]}</em></b><div class="bar"><i style="width:${(b[k] / max[k]) * 100}%;background:var(--acc)"></i></div></div>`;
      document.getElementById('meters').innerHTML = `<div style="grid-column:1/-1"><div class="row" style="justify-content:space-between"><b class="pix" style="font-size:22px">${esc(s.name)}</b><span class="row"><span class="tag el-tag" style="background:${ELEMENTS[s.el].color}">${elIcon(s.el, '#1b1d24')}${ELEMENTS[s.el].name}</span></span></div>${L ? `<div class="sel-title">${esc(L.title)}</div>` : ''}<div style="font-size:13px;margin-top:2px">${esc(s.blurb)}</div>${L ? `<button class="cta ghost sel-bio" data-a="bio">${icon('book', 'var(--acc)')} Read ${esc(s.name)}'s bio</button>` : ''}</div>${st('hp', 'Health')}${st('atk', 'Attack')}${st('spa', 'Sp. Atk')}${st('def', 'Defense')}${st('spd', 'Speed')}`;
    };
    document.getElementById('meters').onclick = (e) => { if (e.target.closest('[data-a=bio]')) { sfx.open(); openBio(SPECIES[i]); } };
    const d = document.getElementById('dock');
    d.innerHTML = `<button class="btn" data-a="prev">${icon('run')}<span>Prev</span></button><button class="btn hot" data-a="pick">${icon('heart')}<span>Choose</span></button><button class="btn" data-a="next" style="transform:scaleX(1)">${icon('run')}<span>Next</span></button>`;
    d.querySelector('[data-a=prev] svg').style.transform = 'scaleX(-1)';
    d.onclick = (e) => {
      const a = e.target.closest('[data-a]')?.dataset.a; if (!a) return; sfx.tap();
      if (a === 'prev') { i = (i + SPECIES.length - 1) % SPECIES.length; anim = 'walk'; t0 = performance.now(); setTimeout(() => (anim = 'idle'), 600); render(); }
      if (a === 'next') { i = (i + 1) % SPECIES.length; anim = 'walk'; t0 = performance.now(); setTimeout(() => (anim = 'idle'), 600); render(); }
      if (a === 'bio') { openBio(SPECIES[i]); return; }
      if (a === 'pick') {
        const s = SPECIES[i];
        openSheet(`Name your ${s.name}`, `<p>You can change it later.</p><input id="nm" type="text" maxlength="14" value="${esc(s.name)}" aria-label="Partner name" autocomplete="off"><div style="height:12px"></div><button class="cta" data-a="go">Begin our journey</button>`, (b) => {
          const inp = b.querySelector('#nm');
          b.querySelector('[data-a=go]').onclick = () => { const name = inp.value.trim() || s.name; sfx.ok(); closeSheet(); document.getElementById('meters').innerHTML = ''; game_rebuild(); resolve({ speciesId: s.id, name }); };
        });
      }
    };
    // swipe on the screen to browse
    let sx = null; const scr = document.getElementById('screen');
    scr.ontouchstart = (e) => (sx = e.touches[0].clientX);
    scr.ontouchend = (e) => { if (sx === null) return; const dx = e.changedTouches[0].clientX - sx; sx = null; if (Math.abs(dx) > 40) d.querySelector(`[data-a=${dx < 0 ? 'next' : 'prev'}]`).click(); };
    const game_rebuild = () => { scr.ontouchstart = scr.ontouchend = null; game.rebuildMeters?.(); };
    render();
  });
}

// Full bio sheet, written from the family's canon (lore.js).
function openBio(sp) {
  const L = LORE[sp.id]; if (!L) return;
  const chips = (xs) => `<div class="ldx-tags">${xs.map((x) => `<span>${esc(x)}</span>`).join('')}</div>`;
  const line = [sp, ...sp.forms].map((f, k) => `<b>${esc(f.name)}</b> <small>${esc(STAGE_NAMES[f.stage || 1])}</small>`).join(' → ');
  const sec = (t, h) => `<div class="section">${t}</div>${h}`;
  openSheet(`${sp.name}`, `
    <div class="sel-bio-head"><span class="tag el-tag" style="background:${ELEMENTS[sp.el].color}">${elIcon(sp.el, '#1b1d24')}${ELEMENTS[sp.el].name}</span> <i>${esc(L.title)}</i> · Family ${String(L.family).padStart(3, '0')}</div>
    <p class="sel-line">${line}</p>
    ${L.motto ? `<p class="sel-motto">“${esc(L.motto)}”</p>` : ''}
    ${sec('Origin', `<p>${esc(L.origin)}</p>`)}
    ${L.lore ? `<p>${esc(L.lore)}</p>` : ''}
    ${sec('Personality', chips(L.traits || []))}
    ${L.speakingStyle ? `<p>${esc(L.speakingStyle)}</p>` : ''}
    ${L.likes?.length ? sec('Likes', chips(L.likes)) : ''}
    ${L.dislikes?.length ? sec('Dislikes', chips(L.dislikes)) : ''}
    ${L.values?.length ? sec('Values', chips(L.values)) : ''}
    ${L.specialty ? sec('In battle', `<p>${esc(L.specialty)}</p>`) : ''}
    <div style="height:10px"></div><button class="cta" data-a="x">Back</button>`, (b) => { b.querySelector('[data-a=x]').onclick = () => { sfx.close(); closeSheet(); }; });
}
