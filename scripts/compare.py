#!/usr/bin/env python3
"""Compare two contact lists, for example the phone's list with Google's. Changes nothing.

  python3 compare.py MAIN.vcf OTHER.vcf --work W [--write-only-other W/only-in-google.vcf]

Two contacts are the same when they share a phone number or an email; a contact that matches only by name
is listed separately, since two people can have the same name. Prints counts; the details go to
W/compare-MAIN-vs-OTHER.txt.

Use it twice:
- before adding contacts from another place: who is only there (--write-only-other gives a list for a keep
  page), and which shared contacts have extra numbers or emails there;
- after importing a clean list into an account: export the account again and compare it with the clean list.
  "Same" means every contact is there with the same numbers and emails.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contactlib as L  # noqa: E402


def pkey(p):
    return L.match_key(p) or ('short:' + L.digits(p) if L.digits(p) else '')


def same_details(c, m):
    return (sorted(L.digits(x) for x in c.phones) == sorted(L.digits(x) for x in m.phones)
            and sorted(x.lower() for x in c.emails) == sorted(x.lower() for x in m.emails))


def index(cards):
    ph, em, nm = {}, {}, {}
    for c in cards:
        for p in c.phones:
            k = pkey(p)
            if k:
                ph.setdefault(k, []).append(c)
        for e in c.emails:
            em.setdefault(e.lower(), []).append(c)
        n = L.norm_name(c.name())
        if n:
            nm.setdefault(n, []).append(c)
    return ph, em, nm


def details(c):
    return '%s | %s | %s' % (c.name(), ', '.join(c.phones) or '-', ', '.join(c.emails) or '-')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('main')
    ap.add_argument('other')
    ap.add_argument('--work', required=True)
    ap.add_argument('--write-only-other', help='write the contacts found only in OTHER to this new file')
    a = ap.parse_args()
    A = [c for c in L.read_list(a.main) if not c.is_group()]
    B = [c for c in L.read_list(a.other) if not c.is_group()]
    ph, em, nm = index(A)
    matched_a = set()
    both, name_only, only_b, extra, differ = [], [], [], [], []
    for c in B:
        hits = []
        for p in c.phones:
            hits += ph.get(pkey(p), [])
        for e in c.emails:
            hits += em.get(e.lower(), [])
        if hits:
            cn = L.norm_name(c.name())
            # best match: most shared numbers/emails, then the same name, then one not matched yet
            m = max(set(hits), key=lambda x: (id(x) not in matched_a, hits.count(x), same_details(c, x),
                                              L.norm_name(x.name()) == cn))
            both.append((c, m))
            matched_a.add(id(m))
            mine_p = {L.match_key(x) for x in m.phones}
            mine_e = {x.lower() for x in m.emails}
            new_p = [x for x in c.phones if L.match_key(x) and L.match_key(x) not in mine_p]
            new_e = [x for x in c.emails if x.lower() not in mine_e]
            if new_p or new_e:
                extra.append((c, m, new_p + new_e))
            same = same_details(c, m) and L.norm_name(c.name()) == L.norm_name(m.name())
            if not same:
                differ.append((c, m))
            continue
        n = L.norm_name(c.name())
        if n and nm.get(n):
            m = next((x for x in nm[n] if id(x) not in matched_a), nm[n][0])
            matched_a.add(id(m))
            if not (c.phones or c.emails or m.phones or m.emails):
                both.append((c, m))      # a name is all either side has: that is a match
            else:
                name_only.append((c, m))
            continue
        only_b.append(c)
    only_a = [c for c in A if id(c) not in matched_a]
    na, nb = os.path.basename(a.main), os.path.basename(a.other)
    stem = '%s-vs-%s' % (os.path.splitext(na)[0], os.path.splitext(nb)[0])
    lines = ['# %s (%d) compared with %s (%d)' % (na, len(A), nb, len(B)), '']
    lines.append('## Only in %s: %d' % (nb, len(only_b)))
    lines += ['   %s  %s' % (c.id, details(c)) for c in sorted(only_b, key=lambda c: c.name().lower())]
    lines += ['', '## Only in %s: %d' % (na, len(only_a))]
    lines += ['   %s  %s' % (c.id, details(c)) for c in sorted(only_a, key=lambda c: c.name().lower())]
    lines += ['', '## Same name only (no shared number or email): %d' % len(name_only)]
    lines += ['   %s  %s   <->   %s  %s' % (c.id, details(c), m.id, details(m)) for c, m in name_only]
    lines += ['', '## In both, but %s has numbers or emails the other lacks: %d' % (nb, len(extra))]
    lines += ['   %s  %s: %s   (main: %s)' % (c.id, c.name(), ', '.join(x), m.id) for c, m, x in extra]
    lines += ['', '## In both, with different names, numbers or emails: %d' % len(differ)]
    lines += ['   %s  %s   <->   %s  %s' % (c.id, details(c), m.id, details(m)) for c, m in differ]
    os.makedirs(os.path.expanduser(a.work), exist_ok=True)
    path = os.path.join(os.path.expanduser(a.work), 'compare-%s.txt' % stem)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('%s: %d contacts, %s: %d contacts' % (na, len(A), nb, len(B)))
    print('  in both: %d (%d with different details, %d where %s has extra numbers/emails)'
          % (len(both), len(differ), len(extra), nb))
    print('  same name only: %d' % len(name_only))
    print('  only in %s: %d (%d of them with no number or email)'
          % (nb, len(only_b), sum(1 for c in only_b if not c.phones and not c.emails)))
    print('  only in %s: %d' % (na, len(only_a)))
    if not only_a and not only_b and not differ and not name_only and len(A) == len(B):
        print('SAME: every contact is in both, with the same names, numbers and emails.')
    print('Details: %s' % path)
    if a.write_only_other:
        L.write_vcf(only_b, a.write_only_other)
        print('Only-in-%s list: %s' % (nb, a.write_only_other))


if __name__ == '__main__':
    main()
