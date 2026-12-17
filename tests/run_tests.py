#!/usr/bin/env python3
"""End-to-end test of the scripts on made-up contacts. Run: python3 tests/run_tests.py  (about 2 seconds)."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(os.path.dirname(HERE), 'scripts')
D = os.path.join(HERE, 'data')
sys.path.insert(0, S)
import contactlib as L  # noqa: E402

W = tempfile.mkdtemp(prefix='contacts-test-')
failed = []


def run(*args):
    r = subprocess.run([sys.executable, os.path.join(S, args[0])] + list(args[1:]), capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout, r.stderr)
    return r.stdout


def check(name, ok):
    print(('ok    ' if ok else 'FAIL  ') + name)
    if not ok:
        failed.append(name)


subprocess.run([sys.executable, os.path.join(HERE, 'make_fixtures.py')], capture_output=True)

# reading every format, and writing back without loss
counts = {'phone.vcf': 13, 'google.vcf': 7, 'android.vcf': 2, 'outlook.csv': 2, 'google.csv': 2}
for f, n in counts.items():
    a = L.read_list(os.path.join(D, f))
    p = L.write_vcf(a, os.path.join(W, f + '.vcf'))
    b = L.read_list(p)
    check('read %s (%d contacts)' % (f, n), len(a) == n)
    check('write and read back %s unchanged' % f, [c.id for c in a] == [c.id for c in b]
          and [L.card_text(c) for c in b] == [L.card_text(c) for c in L.read_list(L.write_vcf(b, p + '2'))])
an = L.read_list(os.path.join(D, 'android.vcf'))
check('vCard 2.1 Persian name decoded', an[0].name() == 'رضا احمدی')
check('vCard 2.1 long note decoded', an[0].one('NOTE').text().startswith('یادداشت طولانی'))
ph = L.read_list(os.path.join(D, 'phone.vcf'))
check('photo kept', ph[0].one('PHOTO') is not None and len(ph[0].one('PHOTO').value) == 1024)
check('invisible marks removed from numbers', ph[4].phones[0] == '+98 935 000 0004')
gc = L.read_list(os.path.join(D, 'google.csv'))
check('Google CSV: two numbers in one cell, title', gc[0].phones == ['+31 6 00000001', '06 00000011'] and gc[1].n[3] == 'Dr')

# number rules
check('00 becomes +', L.fix_format('0044 7700 900001') == '+44 7700900001')
check('extra 0 after code removed', L.fix_format('+98 021 0000 0005') == '+98 2100000005')
check('Italy keeps its 0', L.add_code('06 1234 5678', '39') == '+39 0612345678')
check('local number gets code', L.add_code('06-00000001', '31') == '+31 600000001')
check('number with code but no + is recognised', L.add_code('31600000001', '31') == '+31 600000001')
check('short service numbers left alone', L.number_kind('*86') == 'short')
check('odd length flagged', 'odd-length' in L.number_problems('+31 6 0000001'))

# analyze
out = run('analyze.py', os.path.join(D, 'phone.vcf'), '--work', W, '--home', '31', '--suggest', os.path.join(W, 'numbers.json'))
check('analyze finds 2 duplicate groups', 'possible duplicate groups: 2' in out)
check('analyze: Anna and Anna Bakker are not two people sharing a number', 'same number under different names: 1' in out)
sug = json.load(open(os.path.join(W, 'numbers.json')))['numbers']
check('suggests removing the same number twice on a card', sug.get('59c1456e') == {'09350000004': ''})
check('suggests code from the card\'s other number', sug.get('0f8cce3e') == {'0912 000 0003': '+98 9120000003'})

# apply: ids stay the same across versions
run('apply.py', os.path.join(D, 'phone.vcf'), os.path.join(W, 'numbers.json'), '--out', os.path.join(W, 'main-1.vcf'), '--go')
ch = {'merge': [['1ba69f82', 'aa817b3b']], 'delete': ['89dc0a30'],
      'edit': {'cddb61ae': {'prefix': 'Dr', 'first': 'Tom', 'last': 'Smith'}}}
json.dump(ch, open(os.path.join(W, 'ch.json'), 'w'))
out = run('apply.py', os.path.join(W, 'main-1.vcf'), os.path.join(W, 'ch.json'), '--out', os.path.join(W, 'main-2.vcf'), '--go')
check('ids survive a new version (no NOT FOUND)', 'NOT FOUND' not in out and '13 contacts before, 11 after' in out)
m2 = {c.id: c for c in L.read_list(os.path.join(W, 'main-2.vcf'))}
check('edit applied with title in its own field', m2['cddb61ae'].name() == 'Dr Tom Smith' and m2['cddb61ae'].n[3] == 'Dr')
check('apple label kept after number change', any(p.name == 'X-ABLABEL' for p in m2['1ba69f82'].props))
check('refuses to overwrite a version', 'already exists' in subprocess.run(
    [sys.executable, os.path.join(S, 'apply.py'), os.path.join(W, 'main-1.vcf'), os.path.join(W, 'ch.json'), '--out',
     os.path.join(W, 'main-2.vcf')], capture_output=True, text=True).stderr)

# other source: compare, keep, combine, merge across lists
out = run('compare.py', os.path.join(W, 'main-2.vcf'), os.path.join(D, 'google.vcf'), '--work', W,
          '--write-only-other', os.path.join(W, 'only-google.vcf'))
check('compare: 5 only in Google', 'only in google.vcf: 5' in out)
json.dump({'keep_only': ['377614c2', '7c6b2d13']}, open(os.path.join(W, 'keep.json'), 'w'))
run('apply.py', os.path.join(W, 'only-google.vcf'), os.path.join(W, 'keep.json'), '--out', os.path.join(W, 'picked.vcf'), '--go')
check('keep_only keeps the picks', len(L.read_list(os.path.join(W, 'picked.vcf'))) == 2)
g = L.read_list(os.path.join(D, 'google.vcf'))
run('combine.py', os.path.join(W, 'main-2.vcf'), os.path.join(W, 'picked.vcf'), os.path.join(D, 'google.vcf'),
    '--out', os.path.join(W, 'main-3.vcf'), '--go')
json.dump({'merge': [['cddb61ae', g[1].id]]}, open(os.path.join(W, 'merge.json'), 'w'))
out = run('apply.py', os.path.join(W, 'main-3.vcf'), os.path.join(W, 'merge.json'), '--out', os.path.join(W, 'main-4.vcf'), '--go')
m4 = {c.id: c for c in L.read_list(os.path.join(W, 'main-4.vcf'))}
check('merge adds the email from the other card', 'tom@example.org' in m4['cddb61ae'].emails and len(m4['cddb61ae'].phones) == 1)

# import file
out = run('prepare_import.py', os.path.join(W, 'main-4.vcf'), '--out', os.path.join(W, 'import.vcf'))
txt = open(os.path.join(W, 'import.vcf'), encoding='utf-8').read()
check('import file has no old ids', 'X-ABUID' not in txt and 'X-ORGANIZER-ID' not in txt and '\nUID' not in txt)
out = run('compare.py', os.path.join(W, 'main-4.vcf'), os.path.join(W, 'import.vcf'), '--work', W)
check('import file holds the same contacts', 'SAME:' in out)
run('prepare_import.py', os.path.join(W, 'main-4.vcf'), '--out', os.path.join(W, 'split.vcf'), '--split', '5')
check('split into parts', os.path.exists(os.path.join(W, 'split-1.vcf')) and os.path.exists(os.path.join(W, 'split-2.vcf')))

print('\n%d failed' % len(failed) if failed else '\nAll tests passed.')
sys.exit(1 if failed else 0)
