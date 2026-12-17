#!/usr/bin/env python3
"""A review page in the browser where the person ticks and edits contacts. Changes no contacts.

  python3 review.py --list W/main-3.vcf --work W --name cleanup [--home 31] [--port 8791]
  python3 review.py --list W/only-in-google.vcf --work W --name google-keep --mode keep

Modes:
  edit (default)  tick a contact to delete it; press Edit to change its name, numbers or emails.
  keep            tick the contacts to keep (for a list from another place, such as old Google contacts).

The page runs only on this computer (127.0.0.1). Every click is saved to W/choices-NAME.json at once, so
closing the browser or the page loses nothing, and the choices are there when the person says "done".
A choices file is a changes file for apply.py:
  python3 apply.py --help
Run the page in the background (nohup ... &), open the address it prints, and stop it when done
(kill the process, or Ctrl-C). Started again with the same --name, it continues with the saved choices.
"""
import argparse
import http.server
import json
import os
import socketserver
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contactlib as L  # noqa: E402
import analyze  # noqa: E402

PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--line:#e3e3e3;--muted:#666;--del:#fde8e8;--keep:#e3f5e6;--edit:#1f8a4c;--badge:#eef1f6}
*{box-sizing:border-box}
body{font:16px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Tahoma,sans-serif;margin:0;color:#1d1d1f;background:#fff}
header{position:sticky;top:0;z-index:2;background:#fff;border-bottom:1px solid #ccc;padding:12px 16px 10px}
.wrap{max-width:760px;margin:0 auto}
h1{font-size:18px;margin:0 0 4px}
.help{color:var(--muted);font-size:14px;margin:0 0 8px}
.tools{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
#q{flex:1 1 220px;font:inherit;padding:7px 10px;border:1px solid #bbb;border-radius:8px}
select,button{font:inherit;font-size:14px;padding:6px 10px;border:1px solid #bbb;border-radius:8px;background:#f7f7f7;cursor:pointer}
button:hover{background:#eee}
#status{font-size:14px;color:var(--muted);margin-top:6px}
#status.bad{color:#b00020;font-weight:600}
main{padding:0 16px 80px}
.row{border-bottom:1px solid var(--line);padding:8px 6px}
.row.ticked.del{background:var(--del)}
.row.ticked.del .nm{text-decoration:line-through}
.row.ticked.keep{background:var(--keep)}
.row.edited{border-left:5px solid var(--edit);padding-left:10px}
.top{display:flex;gap:10px;align-items:flex-start}
.top input[type=checkbox]{width:20px;height:20px;margin-top:2px;flex:none;cursor:pointer}
.who{flex:1;min-width:0;cursor:pointer}
.nm{font-weight:600;unicode-bidi:plaintext}
.dt{display:block;color:var(--muted);font-size:14px;overflow-wrap:anywhere;unicode-bidi:plaintext}
.badge{display:inline-block;font-size:12px;background:var(--badge);border-radius:10px;padding:1px 8px;margin:3px 4px 0 0;color:#333}
.badge.warn{background:#fff1d6}
.sep{font-size:13px;font-weight:600;color:var(--muted);padding:14px 6px 4px;border-bottom:1px solid var(--line)}
.ed{margin:10px 0 4px 30px;display:grid;grid-template-columns:110px 1fr auto;gap:6px 8px;align-items:center}
.ed label{color:var(--muted);font-size:14px}
.ed input{font:inherit;padding:5px 8px;border:1px solid #bbb;border-radius:6px;min-width:0;unicode-bidi:plaintext}
.ed .x{padding:2px 9px}
.ed .full{grid-column:1/-1;display:flex;gap:8px}
.empty{color:var(--muted);padding:24px 6px}
</style></head>
<body>
<header><div class="wrap">
<h1 id="title"></h1>
<p class="help" id="help"></p>
<div class="tools">
<input type="search" id="q" placeholder="Search name, number or email" autocomplete="off">
<select id="filter"></select>
<span id="bulk"></span>
</div>
<div id="status">Loading...</div>
</div></header>
<main><div class="wrap" id="list"></div></main>
<script>
const DATA = __DATA__;
const MODE = DATA.mode;
const S = {delete: new Set(), keep: new Set(), edit: {}};
const $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const x = document.createElement(tag); if (cls) x.className = cls; if (text != null) x.textContent = text; return x; };
const BADGES = {
  'no-number-or-email': 'no number or email',
  'number:starts-00': 'number starts with 00', 'number:no-country-code': 'number without country code',
  'number:extra-0-after-code': 'extra 0 after country code', 'number:odd-length': 'number length looks wrong',
  'number:too-long': 'number too long', 'number:twice-on-card': 'same number twice',
  'name:no-real-name': 'no real name', 'name:lower-case': 'small letter', 'name:all-caps': 'capitals',
  'name:title-in-name': 'title in name', 'name:whole-name-in-one-field': 'whole name in one field',
  'name:symbols': 'symbols in name', 'name:extra-spaces': 'extra spaces', 'name:digits-in-name': 'digits in name'
};
const FILTERS = MODE === 'keep'
  ? [['all', 'All contacts'], ['ticked', 'Ticked to keep'], ['unticked', 'Not ticked'], ['dup', 'Possible duplicates'], ['empty', 'No number or email']]
  : [['all', 'All contacts'], ['ticked', 'Ticked to delete'], ['edited', 'Edited'], ['dup', 'Possible duplicates'],
     ['empty', 'No number or email'], ['numbers', 'Numbers to check'], ['names', 'Names to check']];

function fieldsOf(c) {
  return {prefix: c.n[3], first: c.n[1], middle: c.n[2], last: c.n[0], org: c.org, phones: c.phones.slice(), emails: c.emails.slice()};
}
function currentFields(c) { return Object.assign(fieldsOf(c), S.edit[c.id] || {}); }
function shownName(c) {
  const f = currentFields(c);
  return [f.prefix, f.first, f.middle, f.last].filter(x => x && x.trim()).join(' ') || f.org || c.name;
}
function groupOf(c) { const d = (c.flags || []).find(f => f.startsWith('dup:')); return d ? +d.slice(4) : 0; }
function matches(c, q, f) {
  const fl = c.flags || [];
  if (f === 'ticked' && !(MODE === 'keep' ? S.keep : S.delete).has(c.id)) return false;
  if (f === 'unticked' && S.keep.has(c.id)) return false;
  if (f === 'edited' && !S.edit[c.id]) return false;
  if (f === 'dup' && !groupOf(c)) return false;
  if (f === 'empty' && !fl.includes('no-number-or-email')) return false;
  if (f === 'numbers' && !fl.some(x => x.startsWith('number:'))) return false;
  if (f === 'names' && !fl.some(x => x.startsWith('name:'))) return false;
  if (!q) return true;
  const g = currentFields(c);
  const hay = [shownName(c), c.name, g.org, ...g.phones, ...g.emails, ...(c.other || [])].join(' ').toLowerCase();
  const qd = q.replace(/\D/g, '');
  return hay.includes(q) || (qd.length >= 4 && g.phones.some(p => p.replace(/\D/g, '').includes(qd)));
}

// ---------- saving
let saveTimer = null, saving = false, again = false;
function payload() {
  const out = {mode: MODE, list: DATA.list, list_hash: DATA.list_hash};
  if (MODE === 'keep') out.keep_only = [...S.keep];
  else { out.delete = [...S.delete]; out.edit = S.edit; }
  return out;
}
function setStatus(text, bad) { const s = $('status'); s.textContent = text; s.className = bad ? 'bad' : ''; }
function counts() {
  if (MODE === 'keep') return S.keep.size + ' of ' + DATA.contacts.length + ' ticked to keep';
  return S.delete.size + ' to delete, ' + Object.keys(S.edit).length + ' edited (of ' + DATA.contacts.length + ')';
}
function scheduleSave() { clearTimeout(saveTimer); setStatus(counts() + ' · saving...'); saveTimer = setTimeout(save, 350); }
async function save() {
  if (saving) { again = true; return; }
  saving = true;
  try {
    const r = await fetch('save', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload())});
    if (!r.ok) throw new Error(r.status);
    setStatus(counts() + ' · saved ✓. Nothing changes in your contacts until you tell Claude "done".');
  } catch (e) {
    setStatus('NOT SAVED: the page has stopped. Tell Claude, who can start it again; your last clicks may need repeating.', true);
  } finally {
    saving = false;
    if (again) { again = false; save(); }
  }
}

// ---------- rows
const rows = new Map();
function renderRow(c) {
  const r = rows.get(c.id);
  const ticked = MODE === 'keep' ? S.keep.has(c.id) : S.delete.has(c.id);
  r.box.checked = ticked;
  r.el.className = 'row' + (ticked ? ' ticked ' + (MODE === 'keep' ? 'keep' : 'del') : '') + (S.edit[c.id] ? ' edited' : '');
  r.nm.textContent = shownName(c);
  const f = currentFields(c);
  const bits = [...f.phones, ...f.emails];
  if (f.org && shownName(c) !== f.org) bits.push(f.org);
  if (c.other && c.other.length) bits.push(...c.other);
  r.dt.textContent = bits.join(' · ') || 'no number or email';
  r.badges.textContent = '';
  for (const fl of c.flags || []) {
    if (fl.startsWith('dup:')) { r.badges.append(el('span', 'badge warn', 'possible duplicate, group ' + fl.slice(4))); continue; }
    if (BADGES[fl]) r.badges.append(el('span', 'badge' + (fl.startsWith('name:') && !DATA.mistakes.includes(fl.slice(5)) ? '' : ' warn'), BADGES[fl]));
  }
}
function toggle(c) {
  const set = MODE === 'keep' ? S.keep : S.delete;
  set.has(c.id) ? set.delete(c.id) : set.add(c.id);
  renderRow(c); scheduleSave();
}
function makeRow(c) {
  const row = el('div', 'row'), top = el('div', 'top'), box = el('input'), who = el('div', 'who');
  box.type = 'checkbox'; box.setAttribute('aria-label', 'tick ' + c.name);
  const nm = el('span', 'nm'), dt = el('span', 'dt'), badges = el('div');
  nm.dir = 'auto'; dt.dir = 'auto';
  who.append(nm, dt, badges);
  top.append(box, who);
  row.append(top);
  row.dataset.id = c.id;
  box.addEventListener('change', () => toggle(c));
  who.addEventListener('click', () => toggle(c));
  if (MODE !== 'keep') {
    const b = el('button', 'editbtn', 'Edit');
    b.addEventListener('click', ev => { ev.stopPropagation(); openEditor(c); });
    top.append(b);
  }
  rows.set(c.id, {el: row, box, nm, dt, badges, editor: null});
  renderRow(c);
  return row;
}

// ---------- editor
function sameList(a, b) { return a.length === b.length && a.every((x, i) => x === b[i]); }
function storeEdit(c, f) {
  const o = fieldsOf(c), diff = {};
  for (const k of ['prefix', 'first', 'middle', 'last', 'org']) if ((f[k] || '').trim() !== (o[k] || '').trim()) diff[k] = (f[k] || '').trim();
  const ph = f.phones.map(x => x.trim()).filter(Boolean), em = f.emails.map(x => x.trim()).filter(Boolean);
  if (!sameList(ph, o.phones)) diff.phones = ph;
  if (!sameList(em, o.emails)) diff.emails = em;
  if (Object.keys(diff).length) S.edit[c.id] = diff; else delete S.edit[c.id];
  renderRow(c); scheduleSave();
}
function openEditor(c) {
  const r = rows.get(c.id);
  if (r.editor) { closeEditor(c); return; }
  const f = currentFields(c);
  const ed = el('div', 'ed'), foot = el('div', 'full');
  const read = () => {
    const g = {phones: [], emails: []};
    ed.querySelectorAll('input').forEach(i => { if (i.dataset.k === 'phones' || i.dataset.k === 'emails') g[i.dataset.k].push(i.value); else g[i.dataset.k] = i.value; });
    return g;
  };
  const add = (label, key, value) => {
    const lab = el('label', null, label), inp = el('input');
    inp.value = value || ''; inp.dataset.k = key; inp.dir = 'auto';
    inp.addEventListener('input', () => storeEdit(c, read()));
    let x = el('span');
    if (key === 'phones' || key === 'emails') {
      x = el('button', 'x', '×'); x.title = 'remove';
      x.addEventListener('click', () => { inp.value = ''; storeEdit(c, read()); });
    }
    for (const n of [lab, inp, x]) ed.insertBefore(n, foot);
    return inp;
  };
  ed.append(foot);
  add('Title', 'prefix', f.prefix); add('First name', 'first', f.first); add('Middle name', 'middle', f.middle);
  add('Last name', 'last', f.last); add('Company', 'org', f.org);
  f.phones.forEach((p, i) => add('Number ' + (i + 1), 'phones', p));
  f.emails.forEach((p, i) => add('Email ' + (i + 1), 'emails', p));
  const ap = el('button', null, '+ number'), ae = el('button', null, '+ email'), undo = el('button', null, 'Undo my changes'), done = el('button', null, 'Close');
  ap.addEventListener('click', () => add('New number', 'phones', '').focus());
  ae.addEventListener('click', () => add('New email', 'emails', '').focus());
  undo.addEventListener('click', () => { delete S.edit[c.id]; closeEditor(c); renderRow(c); scheduleSave(); openEditor(c); });
  done.addEventListener('click', () => closeEditor(c));
  foot.append(ap, ae, undo, done);
  r.el.append(ed); r.editor = ed;
  ed.querySelector('input').focus();
}
function closeEditor(c) { const r = rows.get(c.id); if (r.editor) { r.editor.remove(); r.editor = null; } }

// ---------- list
function draw() {
  const q = $('q').value.trim().toLowerCase(), f = $('filter').value, list = $('list');
  list.textContent = '';
  let shown = DATA.contacts.filter(c => matches(c, q, f));
  if (f === 'dup') shown = shown.slice().sort((a, b) => groupOf(a) - groupOf(b));
  let last = -1;
  for (const c of shown) {
    if (f === 'dup' && groupOf(c) !== last) { last = groupOf(c); const g = DATA.groups[last - 1]; list.append(el('div', 'sep', 'Group ' + last + ': same ' + (g ? g.why.join(' + ') : ''))); }
    list.append(rows.get(c.id).el);
  }
  if (!shown.length) list.append(el('div', 'empty', 'Nothing to show here.'));
}
function bulk(on) {
  const q = $('q').value.trim().toLowerCase(), f = $('filter').value;
  for (const c of DATA.contacts) if (matches(c, q, f)) { on ? S.keep.add(c.id) : S.keep.delete(c.id); renderRow(c); }
  scheduleSave();
}

async function start() {
  $('title').textContent = DATA.title;
  $('help').textContent = MODE === 'keep'
    ? 'Tick the contacts you want to keep; they turn green. Search helps, for example a city or a company. Your ticks are saved as you go.'
    : 'Tick a contact (or click its name) to delete it; it turns red. Press Edit to change a name, number or email. Your choices are saved as you go.';
  for (const [v, t] of FILTERS) { const o = el('option', null, t); o.value = v; $('filter').append(o); }
  if (MODE === 'keep') {
    const a = el('button', null, 'Tick all shown'), n = el('button', null, 'Untick all shown');
    a.addEventListener('click', () => bulk(true)); n.addEventListener('click', () => bulk(false));
    $('bulk').append(a, ' ', n);
  }
  try {
    const r = await fetch('choices'); const ch = await r.json();
    (ch.delete || []).forEach(i => S.delete.add(i)); (ch.keep_only || []).forEach(i => S.keep.add(i));
    Object.assign(S.edit, ch.edit || {});
  } catch (e) { setStatus('Could not load saved choices.', true); }
  DATA.contacts.forEach(makeRow);
  draw();
  setStatus(counts() + ' · saved ✓. Nothing changes in your contacts until you tell Claude "done".');
  $('q').addEventListener('input', draw);
  $('filter').addEventListener('change', draw);
}
start();
</script></body></html>
"""


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = 'contacts-review'

    def log_message(self, *args):
        pass

    def _ok_host(self):
        host = (self.headers.get('Host') or '').split(':')[0]
        if host not in ('127.0.0.1', 'localhost'):
            self.send_error(403)
            return False
        return True

    def _send(self, body, ctype='application/json'):
        b = body.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', ctype + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if not self._ok_host():
            return
        path = self.path.split('?')[0]
        if path == '/':
            self._send(self.server.page, 'text/html')
        elif path == '/choices':
            self._send(json.dumps(self.server.choices, ensure_ascii=False))
        else:
            self.send_error(404)

    def do_POST(self):
        if not self._ok_host() or self.path.split('?')[0] != '/save':
            return self.send_error(403)
        try:
            n = int(self.headers.get('Content-Length') or 0)
            data = json.loads(self.rfile.read(n).decode('utf-8'))
            ids = self.server.ids
            ch = {'mode': self.server.mode, 'list': self.server.list_path, 'list_hash': self.server.list_hash,
                  'saved': time.strftime('%Y-%m-%d %H:%M:%S')}
            if self.server.mode == 'keep':
                ch['keep_only'] = [i for i in data.get('keep_only', []) if i in ids]
            else:
                ch['delete'] = [i for i in data.get('delete', []) if i in ids]
                ch['edit'] = {i: e for i, e in (data.get('edit') or {}).items() if i in ids and isinstance(e, dict)}
        except Exception:
            return self.send_error(400)
        L.save_json(ch, self.server.choices_path)
        self.server.choices = ch
        self._send('{"ok": true}')


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--list', required=True)
    ap.add_argument('--work', required=True)
    ap.add_argument('--name', required=True, help='short name; choices go to W/choices-NAME.json')
    ap.add_argument('--mode', choices=('edit', 'keep'), default='edit')
    ap.add_argument('--home', default='', help='own country code, used for the number badges')
    ap.add_argument('--title', help='heading on the page')
    ap.add_argument('--port', type=int, default=8791)
    a = ap.parse_args()
    work = os.path.expanduser(a.work)
    os.makedirs(work, exist_ok=True)
    cards = [c for c in L.read_list(a.list) if not c.is_group()]
    r = analyze.analyze_cards(cards, L.digits(a.home))
    contacts = []
    for c in sorted(cards, key=lambda c: c.name().lower()):
        s = c.summary()
        s['flags'] = r['flags'].get(c.id, [])
        contacts.append(s)
    title = a.title or ('Tick the contacts you want to KEEP' if a.mode == 'keep' else 'Tick contacts to delete, or press Edit')
    list_path = os.path.abspath(os.path.expanduser(a.list))
    data = {'mode': a.mode, 'title': title, 'list': list_path, 'list_hash': L.file_hash(a.list),
            'contacts': contacts, 'groups': r['groups'], 'mistakes': sorted(analyze.MISTAKES)}
    page = PAGE.replace('__TITLE__', title.replace('<', '')).replace(
        '__DATA__', json.dumps(data, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029'))
    choices_path = os.path.join(work, 'choices-%s.json' % a.name)
    ids = {c.id for c in cards}
    old = L.load_json(choices_path, {}) or {}
    kept = {'mode': a.mode, 'list': list_path, 'list_hash': data['list_hash']}
    dropped = 0
    if old.get('mode', a.mode) != a.mode:
        sys.exit('%s was made in %s mode. Use another --name.' % (choices_path, old.get('mode')))
    if a.mode == 'keep':
        kept['keep_only'] = [i for i in old.get('keep_only', []) if i in ids]
        dropped = len(old.get('keep_only', [])) - len(kept['keep_only'])
    else:
        kept['delete'] = [i for i in old.get('delete', []) if i in ids]
        kept['edit'] = {i: e for i, e in (old.get('edit') or {}).items() if i in ids}
        dropped = len(old.get('delete', [])) + len(old.get('edit') or {}) - len(kept['delete']) - len(kept['edit'])
    httpd = None
    for port in range(a.port, a.port + 30):
        try:
            httpd = Server(('127.0.0.1', port), Handler)
            break
        except OSError:
            continue
    if httpd is None:
        sys.exit('No free port from %d to %d. Stop an old review page, or choose another --port.' % (a.port, a.port + 29))
    httpd.page, httpd.choices, httpd.choices_path, httpd.ids = page, kept, choices_path, ids
    httpd.mode, httpd.list_path, httpd.list_hash = a.mode, list_path, data['list_hash']
    if old:
        print('Continuing with the saved choices in %s%s.' % (choices_path, (' (%d no longer in this list, left out)' % dropped) if dropped else ''))
    print('Review page for %d contacts: http://127.0.0.1:%d/' % (len(cards), port))
    print('Choices are saved to %s after every click. Stop with Ctrl-C or kill %d.' % (choices_path, os.getpid()))
    sys.stdout.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
