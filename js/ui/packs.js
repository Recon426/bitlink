// Sprite packs: skin any of your partner's forms with sprite sheets you already have on
// this device. Pick a PNG, the sheet is sliced automatically, then tap frames to assign
// them to animations. Nothing is uploaded anywhere.
import { openSheet, closeSheet, toast, esc } from './dom.js';
import { getSpecies, STAGE_NAMES, getFormEntry } from '../data/species.js';
import { fileToImage, sliceSheet, savePack, deletePack, loadPackFrames } from '../sprites/importer.js';
import { setPack, hasPack, portrait } from '../sprites/provider.js';
import { sfx } from '../core/audio.js';

const ANIMS = ['idle', 'walk', 'attack', 'hurt', 'happy', 'sleep', 'eat'];

export function packsSheet(game) {
  const s = game.s, sp = getSpecies(s.p.species);
  const forms = [sp.id, ...sp.forms.map((f) => f.id)];
  openSheet('Sprite packs', `<p>Use sprite sheets you already have on this device to restyle your partner's forms. Sheets are sliced automatically on your phone; nothing is uploaded.</p>
    <div class="grid2">${forms.map((id) => `<button class="tile" data-f="${id}"><div class="ic"><span data-p="${id}"></span></div><div><b>${esc(game.formName(id))}</b><span>${STAGE_NAMES[getFormEntry(id).form.stage]} · ${hasPack(id) ? 'Custom sprites' : 'Default'}</span></div></button>`).join('')}</div>`, (b) => {
    b.querySelectorAll('[data-p]').forEach((n) => n.replaceWith(portrait(n.dataset.p, 40)));
    b.onclick = (e) => { const t = e.target.closest('[data-f]'); if (t) editor(game, t.dataset.f); };
  });
}

function editor(game, formId) {
  const s = game.s, meta = { name: s.packs[formId]?.name || '', flip: !!s.packs[formId]?.flip, anims: Object.fromEntries(ANIMS.map((a) => [a, []])) };
  let frames = [], cur = 'idle', prevT = 0, raf = 0;
  const body = openSheet(`Skin: ${getFormEntry(formId).form.name}`, `
    <p>1. Choose a sprite sheet image. 2. Pick an animation below. 3. Tap frames in order. Idle is required; others fall back to idle.</p>
    <label class="cta" style="display:grid;place-items:center">Choose sprite sheet<input id="file" type="file" accept="image/png,image/gif,image/webp,image/jpeg" hidden></label>
    <div id="ed" hidden>
      <div class="row" style="margin-top:10px;gap:12px"><canvas id="pv" width="96" height="96" style="width:96px;height:96px;image-rendering:pixelated;background:#0f1420;border-radius:10px"></canvas>
        <div style="flex:1"><input id="nm" type="text" maxlength="16" placeholder="Display name (optional)" value="${esc(meta.name)}"><label class="row" style="margin-top:8px;font-size:14px"><input id="flip" type="checkbox" ${meta.flip ? 'checked' : ''} style="width:22px;height:22px"> Sprites face left</label></div></div>
      <div class="chips" id="chips"></div>
      <div class="frames" id="frames"></div>
      <div class="grid2" style="margin-top:12px"><button class="cta" data-a="save">Save pack</button><button class="cta ghost" data-a="clear">Clear ${'"'}<span id="cn">idle</span>${'"'}</button></div>
    </div>
    ${hasPack(formId) ? '<div style="height:10px"></div><button class="cta ghost" data-a="remove" style="color:#ff8a8a">Remove custom sprites</button>' : ''}`, (b) => {
    const chips = () => { b.querySelector('#chips').innerHTML = ANIMS.map((a) => `<button class="chip ${a === cur ? 'on' : ''}" data-c="${a}">${a} ${meta.anims[a].length || ''}</button>`).join(''); b.querySelector('#cn').textContent = cur; };
    const grid = () => {
      const fr = b.querySelector('#frames'); fr.innerHTML = '';
      frames.forEach((c, i) => {
        const bt = document.createElement('button'); bt.dataset.i = i;
        const k = meta.anims[cur].indexOf(i); if (k >= 0) { bt.className = 'sel'; bt.innerHTML = `<em>${k + 1}</em>`; }
        const cv = document.createElement('canvas'); cv.width = c.width; cv.height = c.height; cv.getContext('2d').drawImage(c, 0, 0);
        bt.prepend(cv); fr.appendChild(bt);
      });
    };
    const preview = (now) => {
      const pv = b.querySelector('#pv'); if (!pv?.isConnected) return;
      const x = pv.getContext('2d'); x.imageSmoothingEnabled = false; x.clearRect(0, 0, 96, 96);
      const list = meta.anims[cur].length ? meta.anims[cur] : meta.anims.idle;
      if (list.length) {
        const f = frames[list[Math.floor(now / 220) % list.length]];
        const sc = Math.max(1, Math.floor(Math.min(90 / f.width, 90 / f.height)));
        x.save(); if (b.querySelector('#flip').checked) { x.translate(96, 0); x.scale(-1, 1); }
        x.drawImage(f, (96 - f.width * sc) / 2, 94 - f.height * sc, f.width * sc, f.height * sc); x.restore();
      }
      raf = requestAnimationFrame(preview);
    };
    b.querySelector('#file').onchange = async (e) => {
      const file = e.target.files[0]; if (!file) return;
      try {
        const img = await fileToImage(file);
        frames = sliceSheet(img);
        if (!frames.length) { toast('No sprites found in that image.'); return; }
        b.querySelector('#ed').hidden = false; chips(); grid(); cancelAnimationFrame(raf); raf = requestAnimationFrame(preview);
        toast(`Found ${frames.length} frames.`);
      } catch { toast('Could not read that image.'); }
    };
    b.onclick = async (e) => {
      const c = e.target.closest('[data-c]'); if (c) { cur = c.dataset.c; chips(); grid(); return; }
      const f = e.target.closest('[data-i]');
      if (f) { const i = +f.dataset.i, l = meta.anims[cur], k = l.indexOf(i); k >= 0 ? l.splice(k, 1) : l.push(i); sfx.tap(); chips(); grid(); return; }
      const a = e.target.closest('[data-a]')?.dataset.a;
      if (a === 'clear') { meta.anims[cur] = []; chips(); grid(); }
      if (a === 'save') {
        if (!meta.anims.idle.length) { toast('Pick at least one idle frame.'); return; }
        meta.name = b.querySelector('#nm').value.trim(); meta.flip = b.querySelector('#flip').checked;
        try {
          s.packs[formId] = await savePack(formId, meta, frames);
          setPack(formId, await loadPackFrames(formId, s.packs[formId]));
          game.persist(); cancelAnimationFrame(raf); closeSheet(); toast('Sprite pack saved!'); sfx.ok();
        } catch (err) { console.error(err); toast('Saving failed (storage unavailable?).'); }
      }
      if (a === 'remove') { await deletePack(formId); delete s.packs[formId]; setPack(formId, null); game.persist(); cancelAnimationFrame(raf); closeSheet(); toast('Custom sprites removed.'); }
    };
  }, () => cancelAnimationFrame(raf));
}
