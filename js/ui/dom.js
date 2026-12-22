export const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const el = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; };
let onClose = null;
export function openSheet(title, html, bind, closeCb) {
  const sh = document.getElementById('sheet');
  document.getElementById('sheet-title').textContent = title;
  const body = document.getElementById('sheet-body');
  body.onclick = null; // a new sheet never inherits the previous sheet's tap handler
  body.innerHTML = html; body.scrollTop = 0;
  sh.classList.add('open'); sh.setAttribute('aria-hidden', 'false');
  onClose = closeCb || null;
  bind?.(body);
  return body;
}
export function closeSheet() {
  const sh = document.getElementById('sheet');
  if (!sh.classList.contains('open')) return;
  sh.classList.remove('open'); sh.setAttribute('aria-hidden', 'true');
  const cb = onClose; onClose = null; cb?.();
}
let tt = 0;
export function toast(msg) {
  const t = document.getElementById('toast'); t.textContent = msg; t.classList.add('on');
  clearTimeout(tt); tt = setTimeout(() => t.classList.remove('on'), 2600);
}
