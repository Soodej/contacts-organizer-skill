#!/usr/bin/env python3
"""Look through one contact list and report what could be cleaned up. Changes nothing.

  python3 analyze.py LIST.vcf --work W [--home 31] [--suggest W/changes-numbers.json]

Finds: possible duplicates (same number, email or name), contacts with no number or email, names to check
(lower case, title inside the name, whole name in one field, symbols), and numbers to fix (starting with 00,
no country code, a 0 kept after the country code, unusual length, the same number twice on one card).

Writes W/analysis-NAME.json (used by review.py for the badges and filters) and W/analysis-NAME.txt (the
details, one section per kind, with the ids that apply.py uses). Prints only the counts.

--home CC        the person's own country code (digits, e.g. 31 for the Netherlands). Used only to suggest a
                 code for local numbers when the card has no other number to go by.
--suggest FILE   also write a changes file with the suggested number fixes, for apply.py. Show the person the
                 suggestions first; remove any they do not want.
"""
import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contactlib as L  # noqa: E402

NAME_LABELS = {
    'no-real-name': 'no real name (empty, a number or an email)',
    'lower-case': 'starts with a small letter',
    'all-caps': 'in capitals',
    'title-in-name': 'title (Dr, Mr ...) inside the name',
    'whole-name-in-one-field': 'whole name in the first-name field',
    'symbols': 'emoji or symbols in the name',
    'extra-spaces': 'extra spaces',
    'digits-in-name': 'digits in the name',
}
# Likely mistakes; the other name checks are style suggestions (people often keep "Anna Work" in one field
# on purpose), so they are offered, not pushed.
MISTAKES = {'no-real-name', 'lower-case', 'all-caps', 'extra-spaces'}
NUMBER_LABELS = {
    'starts-00': 'starts with 00 instead of +',
    'no-country-code': 'no country code',
    'extra-0-after-code': 'a 0 kept after the country code',
    'odd-length': 'unusual length for its country (a digit missing or extra?)',
    'too-long': 'longer than any phone number',
}


def find_groups(cards):
    parent = list(range(len(cards)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    keys = collections.defaultdict(list)
    for i, c in enumerate(cards):
        for p in set(L.match_key(x) for x in c.phones):
            if p:
                keys[('number', p)].append(i)
        for e in set(x.lower() for x in c.emails):
            keys[('email', e)].append(i)
        n = L.norm_name(c.name())
        if n and n != '(no name)' and c.name() != '(no name)':
            keys[('name', n)].append(i)
    reasons = collections.defaultdict(set)
    for (kind, _), idx in keys.items():
        if len(idx) > 1:
            for j in idx[1:]:
                parent[root(j)] = root(idx[0])
            for j in idx:
                reasons[j].add(kind)
    groups = collections.defaultdict(list)
    for i in range(len(cards)):
        groups[root(i)].append(i)
    out = []
    for members in groups.values():
        if len(members) < 2:
            continue
        why = set()
        for j in members:
            why |= reasons[j]
        same_text = len({L.card_text(cards[j]).split('\n', 1)[1] for j in members}) == 1
        out.append({'ids': [cards[j].id for j in members], 'names': [cards[j].name() for j in members],
                    'why': sorted(why), 'exact_copies': same_text})
    out.sort(key=lambda g: (not g['exact_copies'], g['why'] == ['name'], g['names'][0].lower()))
    return out


def different_people(names):
    """True if some two names cannot be the same person ('Anna' and 'Anna Bakker' can; 'Peter' and 'Marie' not)."""
    sets = [set(L.norm_name(n).split()) for n in names]
    sets = [s for s in sets if s]
    return any(not (a <= b or b <= a) for i, a in enumerate(sets) for b in sets[i + 1:])


def guess_code(card, home):
    codes = collections.Counter(L.split_code(p)[0] for p in card.phones if L.number_kind(p) in ('plus', '00'))
    if codes:
        return codes.most_common(1)[0][0], 'from the other numbers on this card'
    if home:
        return home, 'your home country (a guess)'
    return None, ''


def analyze_cards(cards, home=''):
    """All checks for one list. Used by main() and by review.py."""
    groups = find_groups(cards)
    flags = collections.defaultdict(list)
    for gi, g in enumerate(groups, 1):
        for i in g['ids']:
            flags[i].append('dup:%d' % gi)
    empty, names, numbers = [], collections.defaultdict(list), collections.defaultdict(list)
    suggest, notes = collections.defaultdict(dict), {}
    for c in cards:
        if not c.phones and not c.emails:
            empty.append(c)
            flags[c.id].append('no-number-or-email')
        for prob in L.name_problems(c):
            names[prob].append(c)
            flags[c.id].append('name:' + prob)
        seen = {}
        for p in c.phones:
            k = L.match_key(p)
            if k and k in seen:
                # the same number twice on one card: keep the one with a country code
                a_, b_ = seen[k], p
                drop = b_ if L.number_kind(a_) == 'plus' or L.number_kind(b_) != 'plus' else a_
                numbers['twice-on-card'].append((c, drop, 'same as %s' % (a_ if drop == b_ else b_)))
                flags[c.id].append('number:twice-on-card')
                suggest[c.id][drop] = ''
                notes['%s|%s' % (c.id, drop)] = 'the same number is on this card twice'
                continue
            seen[k] = p
        for p in c.phones:
            if suggest[c.id].get(p) == '':
                continue
            for prob in L.number_problems(p):
                flags[c.id].append('number:' + prob)
                if prob in ('starts-00', 'extra-0-after-code'):
                    new = L.fix_format(p)
                    numbers[prob].append((c, p, new))
                    if new != p:
                        suggest[c.id][p] = new
                elif prob == 'no-country-code':
                    code, why = guess_code(c, home)
                    new = L.add_code(p, code) if code else ''
                    numbers[prob].append((c, p, ('%s  (%s)' % (new, why)) if code else 'country unknown'))
                    if code:
                        suggest[c.id][p] = new
                        notes['%s|%s' % (c.id, p)] = why
                else:
                    numbers[prob].append((c, p, ''))
    shared = [g for g in groups if 'number' in g['why'] and different_people(g['names'])]

    return {'groups': groups, 'flags': flags, 'empty': empty, 'names': names, 'numbers': numbers,
            'suggest': suggest, 'notes': notes, 'shared': shared}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('list')
    ap.add_argument('--work', required=True)
    ap.add_argument('--home', default='', help='own country code, digits only (e.g. 31)')
    ap.add_argument('--suggest', help='write suggested number fixes to this changes file')
    ap.add_argument('--name', help='short name for the report files (default: from the list file name)')
    a = ap.parse_args()
    home = L.digits(a.home)
    cards = [c for c in L.read_list(a.list) if not c.is_group()]
    name = a.name or os.path.splitext(os.path.basename(a.list))[0]
    os.makedirs(os.path.expanduser(a.work), exist_ok=True)

    r = analyze_cards(cards, home)
    groups, flags, empty, names, numbers, suggest, notes, shared = (
        r['groups'], r['flags'], r['empty'], r['names'], r['numbers'], r['suggest'], r['notes'], r['shared'])

    # ---- files
    by_id = {c.id: c for c in cards}
    data = {'list': os.path.abspath(os.path.expanduser(a.list)), 'list_hash': L.file_hash(a.list),
            'count': len(cards), 'groups': groups, 'flags': dict(flags)}
    jpath = os.path.join(os.path.expanduser(a.work), 'analysis-%s.json' % name)
    L.save_json(data, jpath)
    lines = ['# Analysis of %s (%d contacts)' % (a.list, len(cards)), '']
    lines.append('## Possible duplicates: %d groups' % len(groups))
    for gi, g in enumerate(groups, 1):
        tag = 'exact copies' if g['exact_copies'] else 'same ' + ' + '.join(g['why'])
        lines.append('%d. [%s]' % (gi, tag))
        for i in g['ids']:
            c = by_id[i]
            lines.append('   %s  %s | %s | %s' % (i, c.name(), ', '.join(c.phones) or '-', ', '.join(c.emails) or '-'))
    lines += ['', '## Same number under different names: %d (one may be wrong, or a shared phone)' % len(shared)]
    for g in shared:
        lines.append('   ' + ' / '.join(g['names']))
    lines += ['', '## No number or email: %d' % len(empty)]
    for c in empty:
        lines.append('   %s  %s%s' % (c.id, c.name(), ('  (has: %s)' % ', '.join(c.other_ways())) if c.other_ways() else ''))
    for prob, label in NAME_LABELS.items():
        if names.get(prob):
            kind = 'likely mistake' if prob in MISTAKES else 'style, optional'
            lines += ['', '## Names (%s): %s: %d' % (kind, label, len(names[prob]))]
            for c in names[prob]:
                fam, giv, mid, pre, suf = c.n
                lines.append('   %s  %s   [title=%s | first=%s | middle=%s | last=%s | company=%s]'
                             % (c.id, c.name(), pre, giv, mid, fam, c.org))
    for prob, label in list(NUMBER_LABELS.items()) + [('twice-on-card', 'the same number twice on one card')]:
        if numbers.get(prob):
            lines += ['', '## Numbers: %s: %d' % (label, len(numbers[prob]))]
            for c, p, new in numbers[prob]:
                lines.append('   %s  %s: %s%s' % (c.id, c.name(), p, ('  ->  ' + new) if new else ('  ->  remove' if prob == 'twice-on-card' else '')))
    tpath = os.path.join(os.path.expanduser(a.work), 'analysis-%s.txt' % name)
    with open(tpath, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')

    if a.suggest:
        ch = {'list': data['list'], 'list_hash': data['list_hash'],
              'numbers': {k: v for k, v in suggest.items() if v}, 'notes': notes}
        L.save_json(ch, a.suggest)

    # ---- short summary
    nn = sum(len(v) for v in numbers.values())
    print('%d contacts in %s' % (len(cards), os.path.basename(a.list)))
    print('  possible duplicate groups: %d (%d exact copies, %d by name only)' % (
        len(groups), sum(g['exact_copies'] for g in groups), sum(g['why'] == ['name'] for g in groups)))
    print('  same number under different names: %d' % len(shared))
    print('  no number or email: %d' % len(empty))
    print('  names with likely mistakes: %d contacts' % len({c.id for k, v in names.items() if k in MISTAKES for c in v}))
    print('  name style suggestions (optional): %d contacts' % len({c.id for k, v in names.items() if k not in MISTAKES for c in v}))
    for prob, label in list(NUMBER_LABELS.items()) + [('twice-on-card', 'same number twice on one card')]:
        if numbers.get(prob):
            print('  numbers, %s: %d' % (label, len(numbers[prob])))
    print('  numbers to look at in total: %d' % nn)
    print('Details: %s' % tpath)
    if a.suggest:
        print('Suggested number fixes (%d): %s' % (sum(len(v) for v in suggest.values()), a.suggest))


if __name__ == '__main__':
    main()
