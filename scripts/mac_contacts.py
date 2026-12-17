#!/usr/bin/env python3
"""Mac only: read the Contacts app (which shows iCloud and other accounts together). Changes nothing.

  python3 mac_contacts.py count
  python3 mac_contacts.py export W/originals/mac-contacts-2026-01-31.vcf
  python3 mac_contacts.py import ~/Desktop/contacts-clean.vcf    # opens the import window; the person clicks Import
  python3 mac_contacts.py outlook                                 # how many contacts Outlook for Mac holds

The first time, macOS asks whether Terminal (or the app running Claude) may control Contacts: the person
must click OK. If it was refused: System Settings > Privacy & Security > Automation (and Contacts).
Notes are only in exported cards if Contacts > Settings > vCard > "Export notes in vCards" is on.
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contactlib as L  # noqa: E402


def jxa(code, timeout=600):
    r = subprocess.run(['osascript', '-l', 'JavaScript', '-e', code], capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        sys.exit('Contacts did not answer: %s\nIf macOS asked for permission, allow it and try again.' % r.stderr.strip())
    return r.stdout


def main():
    if sys.platform != 'darwin':
        sys.exit('This helper is for a Mac. Elsewhere, export the contacts as a .vcf file by hand (see references/sources.md).')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('count')
    e = sub.add_parser('export')
    e.add_argument('out')
    i = sub.add_parser('import')
    i.add_argument('file')
    sub.add_parser('outlook')
    a = ap.parse_args()
    if a.cmd == 'count':
        print(jxa("const C=Application('Contacts'); C.people.length + ' contacts, ' + C.groups.length + ' groups'").strip())
    elif a.cmd == 'export':
        out = os.path.expanduser(a.out)
        if os.path.exists(out):
            sys.exit('%s already exists; backups are never overwritten.' % out)
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        n = int(jxa("Application('Contacts').people.length").strip() or 0)
        text = jxa("Application('Contacts').people.vcard().join('')", timeout=1800)
        with open(out, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        got = len(L.read_list(out))
        print('%s: %d contacts exported (the app shows %d)%s' % (out, got, n, '' if got == n else '  <- NOT THE SAME, check'))
    elif a.cmd == 'import':
        f = os.path.abspath(os.path.expanduser(a.file))
        subprocess.run(['open', '-a', 'Contacts', f], check=True)
        print('Contacts shows a window: "Are you sure you want to import N cards?" The person clicks Import (or Add).')
        print('If it offers "Review Duplicates", the account was not empty: stop and check before going on.')
    elif a.cmd == 'outlook':
        r = subprocess.run(['osascript', '-e', 'tell application "Microsoft Outlook" to count contacts'],
                           capture_output=True, text=True, timeout=120)
        print(r.stdout.strip() + ' contacts in Outlook' if r.returncode == 0 else
              'Could not ask Outlook (the new Outlook cannot be scripted): open People in Outlook and look at the count.')


if __name__ == '__main__':
    main()
