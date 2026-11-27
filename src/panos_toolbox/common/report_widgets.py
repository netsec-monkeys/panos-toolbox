"""Widgets shared by the interactive HTML reports: series picker and movable panels.

Standard library only: imported by the offline report tools (runtime, tsf). The JavaScript is
self-contained (it uses no function of the pages that include it) and builds text nodes only.
Put ``WIDGETS_CSS`` in the style element and ``JS_WIDGETS`` before the code that calls it.
The CSS expects the page variables ``--ink``, ``--mute``, ``--line``, ``--card`` and ``--acc``
and the classes ``bar``, ``hint`` and ``sechead``.
"""
from __future__ import annotations

WIDGETS_CSS = r""".picker{margin:0 0 6px}
.picklist{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:1px 14px;max-height:220px;overflow:auto;border:1px solid var(--line);padding:6px 10px;font-size:12.5px}
.picklist label{color:var(--ink);overflow-wrap:anywhere}
.picked{display:flex;flex-wrap:wrap;gap:4px;margin:0 0 8px}
.picked .pk{font-size:12px;padding:1px 8px;border-radius:10px;background:#f7f9fb}
.dpgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 14px;align-items:start}
.dppanel{grid-column:span 1;min-width:0}
.dppanel.full{grid-column:1 / -1}
.dppanel[hidden]{display:none}
.dppanel.dragging{opacity:.45}
.dppanel.over-before{box-shadow:0 -4px 0 var(--acc)}
.dppanel.over-after{box-shadow:0 4px 0 var(--acc)}
.dppanel>.subpanel{overflow-x:auto}
.dptools{margin-left:auto;display:inline-flex;gap:3px;align-items:center}
.dptools button{font-size:12px;padding:1px 8px}
.dptools .grip{cursor:grab;user-select:none;border:1px dashed var(--line);border-radius:3px;padding:0 8px;color:var(--mute);font-size:12px}
.dpbar{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line);padding:6px 0;margin:0 0 12px}
@media print{ .dptools,.dpbar,.picker,.picked{display:none!important} .dpbar{position:static} }
"""

JS_WIDGETS = r'''
// ---- shared report widgets (panos_toolbox.common.report_widgets)
function wgEl(tag, a, ...kids){
  const e = document.createElement(tag);
  for(const n in a || {}){ const v = a[n]; if(v == null || v === false) continue;
    if(n === 'text') e.textContent = v; else if(n === 'class') e.className = v; else e.setAttribute(n, v === true ? '' : String(v)); }
  for(const c of kids){ if(c != null && c !== false) e.appendChild(typeof c === 'object' ? c : document.createTextNode(String(c))); }
  return e;
}
function wgClear(e){ while(e.firstChild) e.removeChild(e.firstChild); return e; }
// Per-viewer preferences in the browser. Every access may fail (private windows, file pages): then nothing is remembered.
function wgLoad(key){ try{ const v = JSON.parse(localStorage.getItem(key) || '{}'); return v && typeof v === 'object' ? v : {}; }catch(e){ return {}; } }
function wgStore(key, v){ try{ localStorage.setItem(key, JSON.stringify(v)); }catch(e){} }
function wgForget(key){ try{ localStorage.removeItem(key); }catch(e){} }
const wgStrings = v => Array.isArray(v) ? v.filter(x => typeof x === 'string') : null;

// Search, category filter and chips to choose series. items: [{id, name, group}]; sel: a Set of ids, changed in place;
// changed() redraws the caller. o: {what, buttons:[[text, () => ids]]}. Returns {el, refresh}.
function seriesPicker(items, sel, changed, o){
  o = o || {};
  const what = o.what || 'series';
  const byId = new Map(items.map(it => [it.id, it])), groups = Array.from(new Set(items.map(it => it.group).filter(Boolean)));
  const chips = wgEl('div', {class:'picked'}), list = wgEl('div', {class:'picklist'}), note = wgEl('p', {class:'hint'});
  const count = wgEl('summary'), det = wgEl('details', {class:'picker'}, count);
  let q = '', grp = '';
  const MAX = 300;
  const matches = () => items.filter(it => (!grp || it.group === grp) && (!q || (it.name + ' ' + (it.group || '')).toLowerCase().includes(q)));
  function update(){ refresh(); changed(); }
  function refresh(){
    wgClear(chips); wgClear(list);
    for(const id of sel){ const it = byId.get(id); if(!it) continue;
      const b = wgEl('button', {type:'button', class:'pk', title:'Remove from the chart', 'aria-label':'Remove ' + it.name}, it.name + ' ×');
      b.addEventListener('click', () => { sel.delete(id); update(); }); chips.appendChild(b); }
    count.textContent = 'Add or remove ' + what + ' (' + sel.size + ' of ' + items.length + ' selected)';
    const m = matches();
    m.slice(0, MAX).forEach(it => { const cb = wgEl('input', {type:'checkbox', checked:sel.has(it.id)});
      cb.addEventListener('change', () => { if(cb.checked) sel.add(it.id); else sel.delete(it.id); update(); });
      list.appendChild(wgEl('label', null, cb, ' ' + it.name)); });
    note.textContent = m.length > MAX ? 'Listing the first ' + MAX + ' of ' + m.length + ' matches: search to narrow them down.' : m.length + ' match(es).';
  }
  const inp = wgEl('input', {type:'search', size:'30', placeholder:'Search ' + what, 'aria-label':'Search ' + what});
  inp.addEventListener('input', () => { q = inp.value.trim().toLowerCase(); refresh(); });
  const bar = wgEl('div', {class:'bar'}, inp);
  if(groups.length > 1){
    const s = wgEl('select', {'aria-label':'Category'}, wgEl('option', {value:'', text:'(all)'}), ...groups.map(g => wgEl('option', {value:g, text:g})));
    s.addEventListener('change', () => { grp = s.value; refresh(); });
    bar.appendChild(wgEl('label', null, 'Category ', s));
  }
  const btn = (text, fn) => { const b = wgEl('button', {type:'button', text}); b.addEventListener('click', () => { fn(); update(); }); bar.appendChild(b); };
  btn('Add all matching', () => matches().forEach(it => sel.add(it.id)));
  (o.buttons || []).forEach(([text, ids]) => btn(text, () => { sel.clear(); ids().forEach(id => sel.add(id)); }));
  btn('Clear', () => sel.clear());
  det.appendChild(bar); det.appendChild(list); det.appendChild(note);
  refresh();
  return {el:wgEl('div', null, det, chips), refresh};
}

// Panels that can be reordered (arrows or drag by the grip), resized (half or full width) and hidden.
// o: {grid, defs:[{id, title, off}], box(def) -> the panel content (an element holding a ".sechead"), saved:{order, hidden, half},
//     changed() the viewer changed the layout, shown() panels were shown, hidden or resized (redraw the charts)}.
// Returns {hiddenBar, panels, apply(), reset(), state() -> {order, hidden, half}, isHidden(id)}.
function panelBoard(o){
  const defs = o.defs, ids = defs.map(d => d.id), saved = o.saved || {};
  const order = (wgStrings(saved.order) || []).filter(id => ids.includes(id));
  ids.forEach((id, i) => { if(!order.includes(id)) order.splice(Math.min(i, order.length), 0, id); });
  // a saved layout may come from a report with other panels: unknown ones are kept, new ones get their default
  const savedOrder = wgStrings(saved.order) || [], savedHidden = wgStrings(saved.hidden), savedHalf = wgStrings(saved.half) || [];
  const hidden = new Set((savedHidden || []).filter(id => ids.includes(id)));
  defs.forEach(d => { if(d.off && (!savedHidden || !savedOrder.includes(d.id))) hidden.add(d.id); });
  const half = new Set(savedHalf.filter(id => ids.includes(id)));
  const grid = o.grid, panels = new Map(), hiddenBar = wgEl('span', {class:'picked', style:'margin:0'});
  let dragId = null;
  const place = () => { order.forEach(id => grid.appendChild(panels.get(id))); };
  const commit = () => { if(o.changed) o.changed(); };
  function apply(){
    wgClear(hiddenBar);
    if(hidden.size) hiddenBar.appendChild(wgEl('span', {class:'hint', text:'Hidden panels (click to show):'}));
    order.forEach(id => {
      const p = panels.get(id), d = defs.find(x => x.id === id), off = hidden.has(id);
      p.hidden = off; p.classList.toggle('full', !half.has(id));
      p.querySelector('.wd').textContent = half.has(id) ? 'Full width' : 'Half width';
      if(off){ const b = wgEl('button', {type:'button', class:'pk', text:'+ ' + d.title});
        b.addEventListener('click', () => { hidden.delete(id); apply(); commit(); p.scrollIntoView({block:'nearest'}); }); hiddenBar.appendChild(b); }
    });
    if(o.shown) o.shown();
  }
  const move = (id, step) => {
    const shown = order.filter(x => !hidden.has(x)), other = shown[shown.indexOf(id) + step];
    if(!other) return;
    order.splice(order.indexOf(id), 1); order.splice(order.indexOf(other) + (step > 0 ? 1 : 0), 0, id);
    place(); apply(); commit();
  };
  defs.forEach(d => {
    const box = o.box(d), head = box.querySelector('.sechead');
    const p = wgEl('div', {class:'dppanel', 'data-panel':d.id}, box);
    const grip = wgEl('span', {class:'grip', title:'Drag to move the panel', text:'☰ move'});
    const btn = (text, label, fn, cls) => { const b = wgEl('button', {type:'button', class:cls, title:label, 'aria-label':label + ': ' + d.title, text}); b.addEventListener('click', fn); return b; };
    head.appendChild(wgEl('span', {class:'dptools'}, grip, btn('↑', 'Move up', () => move(d.id, -1)), btn('↓', 'Move down', () => move(d.id, 1)),
      btn('Half width', 'Change width', () => { if(half.has(d.id)) half.delete(d.id); else half.add(d.id); apply(); commit(); }, 'wd'),
      btn('Hide', 'Hide panel', () => { hidden.add(d.id); apply(); commit(); })));
    // draggable only while the grip is held, so that dragging on a chart zooms instead
    grip.addEventListener('mousedown', () => { p.draggable = true; });
    grip.addEventListener('mouseup', () => { p.draggable = false; });
    p.addEventListener('dragstart', ev => { dragId = d.id; p.classList.add('dragging'); ev.dataTransfer.effectAllowed = 'move'; ev.dataTransfer.setData('text/plain', d.id); });
    p.addEventListener('dragend', () => { dragId = null; p.draggable = false; panels.forEach(x => x.classList.remove('dragging', 'over-before', 'over-after')); });
    const after = ev => { const r = p.getBoundingClientRect(); return half.has(d.id) && half.has(dragId) ? ev.clientX > r.left + r.width / 2 : ev.clientY > r.top + r.height / 2; };
    p.addEventListener('dragover', ev => { if(!dragId || dragId === d.id) return; ev.preventDefault(); const a = after(ev); p.classList.toggle('over-after', a); p.classList.toggle('over-before', !a); });
    p.addEventListener('dragleave', () => p.classList.remove('over-before', 'over-after'));
    p.addEventListener('drop', ev => {
      if(!dragId || dragId === d.id) return; ev.preventDefault();
      const a = after(ev); order.splice(order.indexOf(dragId), 1); order.splice(order.indexOf(d.id) + (a ? 1 : 0), 0, dragId);
      p.classList.remove('over-before', 'over-after'); place(); apply(); commit();
    });
    panels.set(d.id, p);
  });
  place();
  order.forEach(id => { const p = panels.get(id); p.hidden = hidden.has(id); p.classList.toggle('full', !half.has(id)); });
  function reset(){
    order.splice(0, order.length, ...ids); hidden.clear(); half.clear();
    defs.forEach(d => { if(d.off) hidden.add(d.id); });
    savedOrder.length = 0; savedHalf.length = 0; if(savedHidden) savedHidden.length = 0;
    place(); apply();
  }
  function state(){
    const all = order.slice(), extra = list => (list || []).filter(id => !ids.includes(id));
    savedOrder.forEach((id, i) => { if(!ids.includes(id)) all.splice(i ? all.indexOf(savedOrder[i - 1]) + 1 : 0, 0, id); });
    return {order:all, hidden:Array.from(hidden).concat(extra(savedHidden)), half:Array.from(half).concat(extra(savedHalf))};
  }
  return {hiddenBar, panels, apply, reset, state, isHidden:id => hidden.has(id)};
}
'''
