#!/usr/bin/env python3
"""Put several contact lists together into one new list. The inputs are not changed.

  python3 combine.py MAIN.vcf PICKED.vcf [MORE.vcf ...] --out W/main-5.vcf          # dry run
  python3 combine.py MAIN.vcf PICKED.vcf --out W/main-5.vcf --go                     # write

Before writing, it lists contacts from the later lists that share a number or email with a contact already
in the list (they may be the same person). Run analyze.py on the result to merge them.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contactlib as L  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('lists', nargs='+')
    ap.add_argument('--out', required=True)
    ap.add_argument('--go', action='store_true')
    a = ap.parse_args()
    if os.path.exists(os.path.expanduser(a.out)):
        sys.exit('%s already exists. Every version is kept: choose the next number.' % a.out)
    out, keys, overlaps = [], {}, []
    for path in a.lists:
        cards = [c for c in L.read_list(path) if not c.is_group()]
        n = 0
        for c in cards:
            hit = None
            for k in [('p', L.match_key(p)) for p in c.phones if L.match_key(p)] + [('e', e.lower()) for e in c.emails]:
                if k in keys and keys[k][0] != path:
                    hit = keys[k][1]
                    break
            if hit:
                overlaps.append('%s (%s) may be %s' % (c.name(), os.path.basename(path), hit.name()))
            for k in [('p', L.match_key(p)) for p in c.phones if L.match_key(p)] + [('e', e.lower()) for e in c.emails]:
                keys.setdefault(k, (path, c))
            out.append(c)
            n += 1
        print('%s: %d contacts' % (os.path.basename(path), n))
    print('Together: %d contacts.' % len(out))
    if overlaps:
        print('Possibly the same person (%d):' % len(overlaps))
        for o in overlaps:
            print('  ' + o)
    if a.go:
        L.write_vcf(out, a.out)
        print('Written: %s' % a.out)
    else:
        print('Dry run: nothing written. Add --go to write %s.' % a.out)


if __name__ == '__main__':
    main()
