#!/usr/bin/env python3
"""Make the file to import into Contacts, iCloud, Google or Outlook from the clean list.

  python3 prepare_import.py W/main-9.vcf --out "~/Desktop/contacts-clean-2026-01-31.vcf" [--split 1000]

It removes the ids that tie a card to an old copy (UID, X-ABUID, REV) and this skill's own X-ORGANIZER-ID,
so every card arrives as a brand-new contact. In the original project, iCloud twice put back old versions of
contacts that had been edited or deleted; importing fresh cards into an emptied account was what held.
It also drops group cards, makes sure every card has a name line, and checks the result can be read back.
--split N writes several files of at most N contacts, in case an import refuses a big file.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contactlib as L  # noqa: E402

DROP = {'UID', 'X-ABUID', 'REV', L.ID_PROP}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('list')
    ap.add_argument('--out', required=True)
    ap.add_argument('--split', type=int, default=0)
    a = ap.parse_args()
    cards = L.read_list(a.list)
    groups = [c for c in cards if c.is_group()]
    cards = [c for c in cards if not c.is_group()]
    for c in cards:
        c.props = [p for p in c.props if p.name not in DROP]
        if not c.one('N') or not c.one('FN'):
            fam, giv, mid, pre, suf = c.n
            if not (fam or giv or c.org):
                giv = c.fn or (c.emails or c.phones or [''])[0]
            c.set_names(family=fam, given=giv, middle=mid, prefix=pre, suffix=suf)
    out = os.path.expanduser(a.out)
    parts = [cards] if not a.split else [cards[i:i + a.split] for i in range(0, len(cards), a.split)]
    paths = []
    for n, part in enumerate(parts, 1):
        p = out if len(parts) == 1 else '%s-%d%s' % (os.path.splitext(out)[0], n, os.path.splitext(out)[1])
        L.write_vcf(part, p, keep_ids=False)
        back = L.read_list(p)
        if len(back) != len(part):
            sys.exit('Check failed: wrote %d contacts to %s but read back %d.' % (len(part), p, len(back)))
        paths.append((p, len(part)))
    for p, n in paths:
        print('%s: %d contacts' % (p, n))
    if groups:
        print('Left out %d group cards (groups are made again in the app if wanted).' % len(groups))
    print('Every card is new (old ids removed). Checked: the file reads back with the same count.')


if __name__ == '__main__':
    main()
