// Foldable and large-screen layout detection.
// Sets classes on <html> that css/style.css uses, and keeps them current while the phone folds or unfolds:
//   lay-wide    unfolded inner screen held sideways, tablet or landscape -> two-pane layout
//   lay-big     unfolded inner screen held upright (near-square portrait) -> wider single column, bigger game screen
//   lay-narrow  narrow cover screens (Galaxy Fold cover, Flip cover) -> tighter spacing
//   fold-book   half-folded with a vertical hinge (book posture) -> panes on either side of the fold
//   fold-table  half-folded with a horizontal hinge (tabletop / flex mode) -> screen on top, controls below
// Fold detection uses the browser's Viewport Segments API (window.viewport.segments and the
// horizontal/vertical-viewport-segments media features) and the Device Posture API where the phone's
// browser supports them; everything else falls back to the screen's size and shape.
const root = document.documentElement;
const mq = (q) => (window.matchMedia ? window.matchMedia(q) : null);
const MQS = ['(horizontal-viewport-segments: 2)', '(vertical-viewport-segments: 2)', '(device-posture: folded)'].map(mq).filter(Boolean);

function segments() {
  const s = window.viewport && window.viewport.segments;
  if (s && s.length === 2) return s;
  // older Chrome builds exposed the env() variables only: read them through a probe element
  if (!(MQS[0]?.matches || MQS[1]?.matches)) return null;
  const p = document.createElement('div');
  p.style.cssText = 'position:fixed;visibility:hidden;pointer-events:none;'
    + 'left:env(viewport-segment-left 0 0,0px);top:env(viewport-segment-top 0 0,0px);'
    + 'width:env(viewport-segment-width 0 0,0px);height:env(viewport-segment-height 0 0,0px)';
  const q = p.cloneNode(); q.style.cssText = p.style.cssText.replace(/ 0 0/g, MQS[0]?.matches ? ' 1 0' : ' 0 1');
  document.body.append(p, q);
  const a = p.getBoundingClientRect(), b = q.getBoundingClientRect(); p.remove(); q.remove();
  return a.width && b.width ? [a, b] : null;
}

// Single-column layouts: give the game screen exactly the height left after the header, status meters and
// controls, so nothing is pushed off the bottom on short or unusually shaped screens (e.g. the Galaxy Z Fold 8's
// wide 10:16 cover screen) and the screen grows to use spare room. Re-measured whenever any of those change size.
const $ = (id) => document.getElementById(id);
function fitScreen() {
  const dev = $('app'), scr = $('screen');
  const columns = root.classList.contains('lay-wide') || root.classList.contains('fold-book') || root.classList.contains('fold-table');
  if (!dev || !scr || columns || document.body.classList.contains('framed')) { root.style.removeProperty('--screen-max'); return; }
  const cs = getComputedStyle(dev), gap = parseFloat(cs.rowGap) || 8;
  const bezel = scr.closest('.bezel'), parts = [dev.querySelector('.top'), $('meters'), $('dock')].filter((e) => e && e.offsetParent !== null);
  const used = parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom) + parts.reduce((a, e) => a + e.offsetHeight, 0)
    + (bezel ? bezel.offsetHeight - scr.offsetHeight : 0) + gap * parts.length + 4;
  const avail = Math.max(110, Math.floor(dev.clientHeight - used));
  if (root.style.getPropertyValue('--screen-max') !== avail + 'px') root.style.setProperty('--screen-max', avail + 'px');
}

let last = '';
export function updateLayout() {
  const w = window.innerWidth, h = window.innerHeight, seg = segments();
  let mode = 'normal';
  const vars = {};
  if (seg) {
    const [a, b] = seg;
    if (Math.abs(a.top - b.top) < 2) {          // side by side: vertical hinge, book posture
      mode = 'book';
      vars['--seg-l'] = a.width + 'px'; vars['--seg-r'] = b.width + 'px'; vars['--hinge'] = Math.max(0, b.left - (a.left + a.width)) + 'px';
    } else {                                     // stacked: horizontal hinge, tabletop posture
      mode = 'table';
      vars['--seg-t'] = a.height + 'px'; vars['--seg-b'] = b.height + 'px'; vars['--hinge'] = Math.max(0, b.top - (a.top + a.height)) + 'px';
    }
  }
  const roomy = mode === 'normal' && w >= 600 && h >= 360;
  const wide = roomy && w / h >= 1.0, big = roomy && !wide && w / h >= 0.62;
  const narrow = mode === 'normal' && w < 360;
  for (const [k, v] of Object.entries(vars)) root.style.setProperty(k, v);
  root.classList.toggle('fold-book', mode === 'book');
  root.classList.toggle('fold-table', mode === 'table');
  root.classList.toggle('lay-wide', wide);
  root.classList.toggle('lay-big', big);
  root.classList.toggle('lay-narrow', narrow);
  const key = [mode, wide, big, narrow, w, h].join();
  if (key !== last) { last = key; window.dispatchEvent(new CustomEvent('bitlink-layout', { detail: { mode, wide, big, narrow } })); }
  fitScreen();
}

export function initFold() {
  updateLayout();
  let t = 0;
  const soon = () => { cancelAnimationFrame(t); t = requestAnimationFrame(updateLayout); };
  window.addEventListener('resize', soon);
  window.addEventListener('orientationchange', soon);
  window.visualViewport?.addEventListener('resize', soon);
  for (const m of MQS) m.addEventListener?.('change', soon);
  navigator.devicePosture?.addEventListener?.('change', soon);
  // the dock and meters change height between modes (home, battle, menus): refit when they do
  if (window.ResizeObserver) {
    const ro = new ResizeObserver(() => requestAnimationFrame(fitScreen));
    for (const e of [$('app'), $('meters'), $('dock'), document.querySelector('#app .top')]) if (e) ro.observe(e);
  }
}
