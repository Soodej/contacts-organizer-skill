#!/usr/bin/env python3
"""Apply a changes file to a contact list and write the result as a NEW list. The input is never changed.

  python3 apply.py LIST.vcf CHANGES.json --out W/main-2.vcf          # dry run: says what would change
  python3 apply.py LIST.vcf CHANGES.json --out W/main-2.vcf --go     # write the new list

A changes file is JSON. Every part is optional; ids are the ones analyze.py and review.py show.
  {
    "numbers":   {"ID": {"old number": "new number", "number to remove": ""}},
    "edit":      {"ID": {"prefix": "Dr", "first": "Anna", "middle": "", "last": "Bakker", "suffix": "",
                         "org": "Company", "phones": ["+31 6 ..."], "emails": ["anna@example.com"]}},
    "merge":     [["KEEP_ID", "OTHER_ID", ...]],
    "delete":    ["ID", ...],
    "keep_only": ["ID", ...],
    "add":       [{"first": "New", "last": "Person", "phones": ["+44 ..."], "emails": []}]
  }
Order: numbers, edit, merge, delete, keep_only, add. In "edit", only the fields given change; "phones" and
"emails" replace the whole list (labels of numbers that stay are kept). "merge" keeps the first card and
adds everything the others have that it lacks (numbers, emails, addresses, links, birthday, notes, photo),
then removes the others. "keep_only" (from a keep page) keeps just those cards. review.py's choices files
are changes files too.

Ids that are not in the list (for example because the list changed since the page was made) are reported
and skipped; nothing else is guessed.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contactlib as L  # noqa: E402

MULTI = ('TEL', 'EMAIL', 'URL', 'ADR', 'IMPP', 'X-SOCIALPROFILE', 'X-ABRELATEDNAMES', 'X-ABDATE',
         'X-ANNIVERSARY', 'X-AIM', 'X-JABBER', 'X-SKYPE', 'X-TELEGRAM', 'NICKNAME')
SINGLE = ('BDAY', 'PHOTO', 'ORG', 'TITLE', 'ROLE')


def prop_key(p):
    if p.name == 'TEL':
        return L.match_key(p.text()) or L.digits(p.text())
    return ' '.join(L.unescape(p.value).lower().split())


def merge_into(keep, other):
    """Add to `keep` what `other` has and `keep` lacks. Returns short notes of what was added."""
    added = []
    fam, giv, mid, pre, suf = keep.n
    ofam, ogiv, omid, opre, osuf = other.n
    if not (fam or giv) and (ofam or ogiv):
        keep.set_names(family=ofam, given=ogiv, middle=omid, prefix=pre or opre, suffix=suf or osuf)
        added.append('name')
    elif not pre and opre:
        keep.set_names(prefix=opre)
        added.append('title')
    for p in other.props:
        if p.name in MULTI:
            if prop_key(p) and prop_key(p) not in {prop_key(q) for q in keep.all(p.name)}:
                keep.add_prop_bundle(other, p)
                added.append(p.name.lower() + ' ' + L.clean_text(p.text())[:40])
        elif p.name in SINGLE:
            if not keep.one(p.name):
                keep.add_prop_bundle(other, p)
                added.append(p.name.lower())
        elif p.name == 'NOTE':
            mine = keep.one('NOTE')
            if not mine:
                keep.add_prop_bundle(other, p)
                added.append('note')
            elif p.text().strip() and p.text().strip() not in mine.text():
                mine.value = L.escape(mine.text().rstrip() + '\n' + p.text().strip())
                added.append('note')
    if added:
        keep.set_names()  # refresh FN
    return added


def new_card(fields):
    c = L.Card([], '3.0')
    c.set_names(family=fields.get('last', ''), given=fields.get('first', ''), middle=fields.get('middle', ''),
                prefix=fields.get('prefix', ''), suffix=fields.get('suffix', ''), org=fields.get('org') or None)
    if fields.get('phones'):
        c.set_list('TEL', fields['phones'])
    if fields.get('emails'):
        c.set_list('EMAIL', fields['emails'])
    return c


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('list')
    ap.add_argument('changes')
    ap.add_argument('--out', required=True, help='new list to write (must not exist yet)')
    ap.add_argument('--go', action='store_true', help='write it (without this: dry run)')
    a = ap.parse_args()
    if os.path.exists(os.path.expanduser(a.out)):
        sys.exit('%s already exists. Every version is kept: choose the next number.' % a.out)
    cards = [c for c in L.read_list(a.list)]
    ch = L.load_json(a.changes)
    if ch is None:
        sys.exit('Changes file not found: ' + a.changes)
    if ch.get('list_hash') and ch['list_hash'] != L.file_hash(a.list):
        print('Note: these changes were made for another version of the list. Ids that changed are skipped.')
    by = {c.id: c for c in cards}
    log, missing = [], []

    def get(i):
        c = by.get(i)
        if c is None:
            missing.append(i)
        return c

    for i, m in (ch.get('numbers') or {}).items():
        c = get(i)
        if not c:
            continue
        phones = list(c.phones)
        new = []
        done = set()
        for p in phones:
            target = None
            for old, rep in m.items():
                if old.strip() == p or (L.digits(old) and L.digits(old) == L.digits(p) and old not in done):
                    target = rep
                    done.add(old)
                    break
            if target is None:
                new.append(p)
            elif target.strip():
                new.append(target.strip())
                log.append('number  %s: %s -> %s' % (c.name(), p, target.strip()))
            else:
                log.append('number  %s: remove %s' % (c.name(), p))
        for old in m:
            if old not in done:
                log.append('number  %s: %s not found on the card, skipped' % (c.name(), old))
        c.set_list('TEL', new)

    for i, f in (ch.get('edit') or {}).items():
        c = get(i)
        if not c:
            continue
        before = c.name()
        names = {k: f[k] for k in ('prefix', 'first', 'middle', 'last', 'suffix', 'org') if k in f}
        if names:
            c.set_names(family=names.get('last'), given=names.get('first'), middle=names.get('middle'),
                        prefix=names.get('prefix'), suffix=names.get('suffix'), org=names.get('org'))
        parts = []
        if names and c.name() != before:
            parts.append('name -> %s' % c.name())
        elif names:
            parts.append('name fields')
        if 'phones' in f and [x.strip() for x in f['phones'] if x.strip()] != c.phones:
            c.set_list('TEL', f['phones'])
            parts.append('numbers -> %s' % (', '.join(c.phones) or 'none'))
        if 'emails' in f and [x.strip() for x in f['emails'] if x.strip()] != c.emails:
            c.set_list('EMAIL', f['emails'])
            parts.append('emails -> %s' % (', '.join(c.emails) or 'none'))
        log.append('edit    %s: %s' % (before, '; '.join(parts) or 'no change'))

    gone = set()
    for grp in ch.get('merge') or []:
        cs = [get(i) for i in grp]
        if any(c is None for c in cs) or len(cs) < 2:
            log.append('merge   skipped (contact not found): %s' % ', '.join(grp))
            continue
        keep = cs[0]
        for o in cs[1:]:
            added = merge_into(keep, o)
            gone.add(o.id)
            log.append('merge   %s  <-  %s%s' % (keep.name(), o.name(), (' (adds: %s)' % ', '.join(added)) if added else ' (nothing new)'))

    for i in ch.get('delete') or []:
        c = get(i)
        if c:
            gone.add(i)
            log.append('delete  %s' % c.name())

    out = [c for c in cards if c.id not in gone]
    if ch.get('keep_only') is not None:
        keep = set(ch['keep_only'])
        for i in keep:
            get(i)
        log.append('keep    %d of %d contacts picked' % (len([c for c in out if c.id in keep]), len(out)))
        out = [c for c in out if c.id in keep]

    for f in ch.get('add') or []:
        c = new_card(f)
        out.append(c)
        log.append('add     %s' % c.name())

    for line in log:
        print(line)
    if missing:
        print('NOT FOUND (skipped): %s' % ', '.join(sorted(set(missing))))
    print('%d contacts before, %d after.' % (len(cards), len(out)))
    if a.go:
        L.write_vcf(out, a.out)
        print('Written: %s' % a.out)
    else:
        print('Dry run: nothing written. Add --go to write %s.' % a.out)


if __name__ == '__main__':
    main()
