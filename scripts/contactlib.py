"""Shared helpers for the contacts organizer: read and write contact lists.

Reads vCard files (.vcf, versions 2.1, 3.0 and 4.0, as exported by iPhone/Mac/iCloud, Google, Android and
Outlook) and CSV files (Google and Outlook CSV). Writes vCard 3.0. Python 3.8+, nothing to install.

Every card keeps all of its lines (photos, birthdays, notes, addresses ...). Only what is changed on purpose
is rewritten, so a cleaned list loses nothing.
"""
import csv
import hashlib
import io
import json
import os
import quopri
import re
import sys
import unicodedata

# ---------------------------------------------------------------------------------------------- text helpers

INVISIBLE = dict.fromkeys(map(ord, '‎‏‪‫‬‭‮⁦⁧⁨⁩﻿'), None)


def clean_text(s):
    """Remove invisible direction marks that phones put around numbers and names."""
    return (s or '').translate(INVISIBLE)


def unescape(s):
    return re.sub(r'\\(.)', lambda m: '\n' if m.group(1) in 'nN' else m.group(1), s or '')


def escape(s):
    return (s or '').replace('\\', '\\\\').replace('\r\n', '\n').replace('\n', '\\n').replace(';', '\\;').replace(',', '\\,')


def split_unescaped(s, sep=';'):
    """Split a raw vCard value on separators that are not escaped. Parts stay raw (escaped)."""
    parts, cur, i = [], '', 0
    while i < len(s):
        c = s[i]
        if c == '\\' and i + 1 < len(s):
            cur += s[i:i + 2]
            i += 2
            continue
        if c == sep:
            parts.append(cur)
            cur = ''
        else:
            cur += c
        i += 1
    parts.append(cur)
    return parts


def split_outside_quotes(s, sep):
    parts, cur, q = [], '', False
    for c in s:
        if c == '"':
            q = not q
        if c == sep and not q:
            parts.append(cur)
            cur = ''
        else:
            cur += c
    parts.append(cur)
    return parts


# --------------------------------------------------------------------------------------------- phone helpers

# Country calling codes are prefix-free: 1 and 7 are one digit, these are two digits, all others three.
CODES2 = set('20 27 30 31 32 33 34 36 39 40 41 43 44 45 46 47 48 49 51 52 53 54 55 56 57 58 60 61 62 63 64 65 '
             '66 81 82 84 86 90 91 92 93 94 95 98'.split())
# Usual length of the national number (after the country code) where it is fixed. A hint only: Claude and the
# person decide. Countries with varying lengths are left out on purpose.
NATIONAL_LENGTH = {
    '1': (10, 10), '7': (10, 10), '20': (9, 10), '27': (9, 9), '30': (10, 10), '31': (9, 9), '32': (8, 9),
    '33': (9, 9), '34': (9, 9), '40': (9, 9), '41': (9, 9), '44': (9, 10), '45': (8, 8), '47': (8, 8),
    '48': (9, 9), '52': (10, 10), '61': (9, 9), '65': (8, 8), '90': (10, 10), '91': (10, 10), '92': (9, 10),
    '93': (9, 9), '98': (10, 10), '351': (9, 9), '374': (8, 8), '380': (9, 9), '420': (9, 9), '421': (9, 9),
    '966': (8, 9), '971': (8, 9), '974': (8, 8), '993': (8, 8), '994': (9, 9), '995': (9, 9),
}
# Countries that keep the leading 0 after the country code (Italy, San Marino, Vatican).
KEEP_ZERO = {'39', '378', '379'}


def digits(s):
    return re.sub(r'\D', '', s or '')


def match_key(number):
    """Key for spotting the same number written in different ways: its last 9 digits."""
    d = digits(number)
    return d[-9:] if len(d) >= 7 else ''


def split_code(number):
    """'+31 6 1234 5678' -> ('31', '612345678'). Only for numbers that start with + (or 00)."""
    d = digits(number)
    if re.sub(r'[^\d+]', '', clean_text(number)).startswith('00'):
        d = d[2:]
    if d[:1] in ('1', '7'):
        return d[:1], d[1:]
    if d[:2] in CODES2:
        return d[:2], d[2:]
    return d[:3], d[3:]


def number_kind(number):
    """What a stored number looks like: plus, 00, local0 (starts with a single 0), short, other."""
    s = clean_text(number).strip()
    s2 = re.sub(r'[\s().\-/]', '', s)
    d = digits(s)
    if '*' in s or '#' in s or len(d) < 6:
        return 'short'
    if s2.startswith('+'):
        return 'plus'
    if s2.startswith('00') and len(d) > 4 and d[2] != '0':
        return '00'
    if s2.startswith('0') and not s2.startswith('00'):
        return 'local0'
    return 'other'


def tidy_international(code, national):
    return '+%s %s' % (code, national)


def add_code(number, code):
    """Suggested international form of a local number for country `code` (digits only, e.g. '31')."""
    kind = number_kind(number)
    d = digits(number)
    if kind in ('plus', 'short'):
        return number
    if kind == '00':
        c, n = split_code(number)
        return tidy_international(c, n)
    rng = NATIONAL_LENGTH.get(code)
    if kind == 'other' and d.startswith(code) and rng and rng[0] <= len(d) - len(code) <= rng[1]:
        return tidy_international(code, d[len(code):])
    if kind == 'local0' and code not in KEEP_ZERO:
        d = d[1:]
    if code == '7' and d.startswith('8') and len(d) == 11:
        d = d[1:]
    return tidy_international(code, d)


def number_problems(number):
    """Problems worth showing the person. Returns a list of short codes."""
    kind = number_kind(number)
    out = []
    if kind == '00':
        out.append('starts-00')
    elif kind in ('local0', 'other'):
        out.append('no-country-code')
    if kind in ('plus', '00'):
        code, nat = split_code(number)
        if nat.startswith('0') and code not in KEEP_ZERO:
            out.append('extra-0-after-code')
            nat = nat[1:]
        rng = NATIONAL_LENGTH.get(code)
        if rng and not (rng[0] <= len(nat) <= rng[1]):
            out.append('odd-length')
        if len(digits(number)) > 15:
            out.append('too-long')
    return out


def fix_format(number):
    """Safe, mechanical fixes only: 00 -> +, and a 0 wrongly kept after the country code."""
    kind = number_kind(number)
    if kind not in ('plus', '00'):
        return number
    code, nat = split_code(number)
    if nat.startswith('0') and code not in KEEP_ZERO:
        nat = nat[1:]
    elif kind == 'plus':
        return number  # nothing to fix: keep the person's own spacing
    return tidy_international(code, nat)


# ----------------------------------------------------------------------------------------------- vCard model

class Prop:
    __slots__ = ('group', 'name', 'params', 'value', 'raw')

    def __init__(self, group, name, params, value, raw=None):
        self.group = group      # 'item1' or ''
        self.name = name        # upper case, e.g. 'TEL'
        self.params = params    # raw strings, e.g. ['TYPE=CELL', 'TYPE=pref']
        self.value = value      # raw (escaped) value
        self.raw = raw or name  # the name as written in the file (Apple writes X-ABLabel)

    def text(self):
        return unescape(self.value)

    def param_values(self, key):
        out = []
        for p in self.params:
            k, _, v = p.partition('=')
            if v and k.upper() == key:
                out += [x.strip('"') for x in v.split(',')]
        return out

    def line(self):
        head = (self.group + '.' if self.group else '') + self.raw
        if self.params:
            head += ';' + ';'.join(self.params)
        return head + ':' + self.value

    def copy(self):
        return Prop(self.group, self.name, list(self.params), self.value, self.raw)


class Card:
    def __init__(self, props, version='3.0'):
        self.props = props
        self.version = version
        self.id = ''

    # --- access
    def all(self, name):
        return [p for p in self.props if p.name == name]

    def one(self, name):
        for p in self.props:
            if p.name == name:
                return p
        return None

    def label_of(self, prop):
        """Human label of a phone/email: from Apple's item label or the TYPE parameter."""
        if prop.group:
            for p in self.props:
                if p.group == prop.group and p.name == 'X-ABLABEL':
                    return re.sub(r'^_\$!<(.*)>!\$_$', r'\1', p.text()).lower()
        types = [t.lower() for t in prop.param_values('TYPE')] + [p.lower() for p in prop.params if '=' not in p]
        for t in ('iphone', 'cell', 'mobile', 'home', 'work', 'main', 'fax', 'pager', 'other'):
            if t in types:
                return {'cell': 'mobile'}.get(t, t)
        return ''

    @property
    def n(self):
        """[family, given, middle, prefix, suffix], unescaped."""
        p = self.one('N')
        parts = [unescape(x) for x in split_unescaped(p.value)] if p else []
        return (parts + [''] * 5)[:5]

    @property
    def fn(self):
        p = self.one('FN')
        return clean_text(p.text()).strip() if p else ''

    @property
    def org(self):
        p = self.one('ORG')
        return unescape(split_unescaped(p.value)[0]).strip() if p else ''

    @property
    def phones(self):
        return [clean_text(p.text()).strip().replace('tel:', '', 1) for p in self.all('TEL') if p.value.strip()]

    @property
    def emails(self):
        return [p.text().strip().replace('mailto:', '', 1) for p in self.all('EMAIL') if p.value.strip()]

    def other_ways(self):
        """Ways to reach someone besides phone and email (links, messengers, addresses)."""
        out = []
        for p in self.props:
            if p.name in ('URL', 'IMPP', 'X-SOCIALPROFILE', 'X-JABBER', 'X-SKYPE', 'X-TELEGRAM') and p.value.strip():
                out.append(p.text().strip())
            elif p.name == 'ADR' and re.search(r'\w', unescape(p.value)):
                out.append('address')
        return out

    def is_group(self):
        for p in self.props:
            if p.name in ('X-ADDRESSBOOKSERVER-KIND', 'KIND') and p.text().strip().lower() == 'group':
                return True
        return False

    def name(self):
        """Name to show: FN, else the name parts, else company, else email or number."""
        fam, giv, mid, pre, suf = self.n
        built = ' '.join(x for x in (pre, giv, mid, fam, suf) if x.strip())
        return (self.fn or clean_text(built).strip() or self.org or (self.emails or [''])[0]
                or (self.phones or [''])[0] or '(no name)')

    def summary(self):
        return {'id': self.id, 'name': self.name(), 'n': self.n, 'org': self.org, 'phones': self.phones,
                'emails': self.emails, 'other': self.other_ways()}

    # --- change
    def remove(self, prop):
        """Remove a property and, for Apple item groups, its label."""
        self.props = [p for p in self.props if p is not prop and not (prop.group and p.group == prop.group)]

    def next_group(self):
        nums = [int(m.group(1)) for p in self.props for m in [re.match(r'item(\d+)$', p.group or '')] if m]
        return 'item%d' % (max(nums + [0]) + 1)

    def set_names(self, family=None, given=None, middle=None, prefix=None, suffix=None, org=None):
        fam, giv, mid, pre, suf = self.n
        fam = fam if family is None else family.strip()
        giv = giv if given is None else given.strip()
        mid = mid if middle is None else middle.strip()
        pre = pre if prefix is None else prefix.strip()
        suf = suf if suffix is None else suffix.strip()
        self._set('N', ';'.join(escape(x) for x in (fam, giv, mid, pre, suf)))
        if org is not None:
            if org.strip():
                self._set('ORG', escape(org.strip()))
            else:
                for p in self.all('ORG'):
                    self.remove(p)
        full = ' '.join(x for x in (pre, giv, mid, fam, suf) if x)
        self._set('FN', escape(full or org or self.org or ''))

    def _set(self, name, value):
        p = self.one(name)
        if p:
            p.value = value
            p.params = [x for x in p.params if x.split('=')[0].upper() not in ('ENCODING', 'CHARSET')]
        else:
            at = 1 if self.props and self.props[0].name == 'VERSION' else 0
            self.props.insert(at, Prop('', name, [], value))

    def set_list(self, name, values):
        """Replace all phones (TEL) or emails (EMAIL). Values that stay keep their label."""
        old = self.all(name)
        keyf = (lambda v: match_key(v) or digits(v)) if name == 'TEL' else (lambda v: v.strip().lower())
        keep = {}
        for p in old:
            keep.setdefault(keyf(clean_text(p.text()).replace('tel:', '', 1)), p)
        groups = {p.group for p in old if p.group}
        vals = [clean_text(v or '').strip() for v in values]
        vals = [v for v in vals if v]
        # first: values that are the same number/email as before keep their property (and label);
        # then: changed values take over, in order, the properties of values that were dropped
        chosen = [keep.pop(keyf(v), None) for v in vals]
        spare = [p for p in old if p in keep.values()]
        chosen = [p if p is not None else (spare.pop(0) if spare else None) for p in chosen]
        bundle = []
        for v, p in zip(vals, chosen):
            if p is None:
                bundle.append(Prop('', name, ['TYPE=CELL'] if name == 'TEL' else ['TYPE=INTERNET'], v))
                continue
            p.value = v
            p.params = [x for x in p.params if x.upper() not in ('VALUE=URI', 'VALUE=URL')]
            bundle.append(p)
            if p.group:
                bundle += [x for x in self.props if x.group == p.group and x is not p]
        out, placed = [], False
        for p in self.props:
            if p in old or (p.group and p.group in groups):
                if not placed:
                    out += bundle
                    placed = True
                continue
            out.append(p)
        if not placed:
            out += bundle
        self.props = out

    def add_prop_bundle(self, other, prop):
        """Copy one property (and its Apple label) from another card."""
        if prop.group:
            g = self.next_group()
            for p in other.props:
                if p.group == prop.group:
                    q = p.copy()
                    q.group = g
                    self.props.insert(self._end(), q)
        else:
            self.props.insert(self._end(), prop.copy())

    def _end(self):
        return len(self.props)

    def lines(self):
        out = ['BEGIN:VCARD']
        props = [p for p in self.props if p.name != 'VERSION']
        out.append('VERSION:' + self.version)
        out += [p.line() for p in props]
        out.append('END:VCARD')
        return out


# ------------------------------------------------------------------------------------------------ reading

def _decode_bytes(b):
    for enc in ('utf-8-sig', 'utf-16') if b[:2] in (b'\xff\xfe', b'\xfe\xff') else ('utf-8-sig',):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            pass
    return b.decode('cp1252', errors='replace')


def _logical_lines(text):
    lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if line[:1] in (' ', '\t') and out:
            out[-1] += line[1:]
            continue
        out.append(line)
        head = line.split(':', 1)[0].upper()
        if 'QUOTED-PRINTABLE' in head:
            while out[-1].endswith('=') and i < len(lines):
                out[-1] = out[-1][:-1] + lines[i]
                i += 1
    return [l for l in out if l.strip()]


def _parse_line(line):
    q = False
    for idx, c in enumerate(line):
        if c == '"':
            q = not q
        elif c == ':' and not q:
            break
    else:
        return None
    head, value = line[:idx], line[idx + 1:]
    parts = split_outside_quotes(head, ';')
    name = parts[0].strip()
    group = ''
    if '.' in name:
        group, name = name.split('.', 1)
    return Prop(group, name.upper(), [p for p in parts[1:] if p], value, name)


def _from_21(prop):
    """Turn a vCard 2.1 property into 3.0 form: decode quoted-printable, name the bare types."""
    enc = [p for p in prop.params if p.upper() in ('QUOTED-PRINTABLE', 'ENCODING=QUOTED-PRINTABLE')]
    charset = next((p.split('=', 1)[1] for p in prop.params if p.upper().startswith('CHARSET=')), 'utf-8')
    params = []
    for p in prop.params:
        u = p.upper()
        if u in ('QUOTED-PRINTABLE', 'ENCODING=QUOTED-PRINTABLE') or u.startswith('CHARSET='):
            continue
        if u in ('BASE64', 'ENCODING=BASE64'):
            params.append('ENCODING=b')
        elif '=' not in p:
            params.append('TYPE=' + p)
        else:
            params.append(p)
    value = prop.value
    if enc:
        try:
            raw = quopri.decodestring(value.encode('latin-1', errors='replace'))
            text = raw.decode(charset, errors='replace')
        except LookupError:
            text = quopri.decodestring(value.encode('latin-1', errors='replace')).decode('utf-8', errors='replace')
        # 2.1 separates name parts with ';' and has no escaping of ','; newlines must be escaped in 3.0
        value = text.replace('\r\n', '\n').replace('\n', '\\n')
    return Prop(prop.group, prop.name, params, value, prop.raw)


def parse_vcf(text):
    cards, cur, version, depth = [], None, '3.0', 0
    for line in _logical_lines(text):
        u = line.strip().upper()
        if u == 'BEGIN:VCARD':
            depth += 1
            if depth == 1:
                cur, version = [], '3.0'
            continue
        if u == 'END:VCARD':
            depth -= 1
            if depth == 0 and cur is not None:
                if version == '2.1':
                    cur = [_from_21(p) for p in cur]
                cards.append(Card(cur, '3.0' if version == '2.1' else version))
                cur = None
            continue
        if cur is None or depth != 1:
            continue
        p = _parse_line(line)
        if p is None:
            continue
        if p.name == 'VERSION':
            version = p.value.strip()
            continue
        cur.append(p)
    return cards


def read_vcf(path):
    with open(path, 'rb') as f:
        return parse_vcf(_decode_bytes(f.read()))


CSV_FIRST = ('first name', 'given name')
CSV_MIDDLE = ('middle name', 'additional name')
CSV_LAST = ('last name', 'family name', 'surname')
CSV_FULL = ('name', 'display name', 'full name')
CSV_ORG = ('company', 'organization name', 'organization 1 - name', 'organisation name')
CSV_PREFIX = ('title', 'name prefix', 'prefix')


def read_csv(path):
    """Google CSV, Outlook CSV and similar: one contact per row."""
    with open(path, 'rb') as f:
        text = _decode_bytes(f.read())
    rows = list(csv.DictReader(io.StringIO(text)))
    cards = []
    for r in rows:
        low = {(k or '').strip().lower(): (v or '').strip() for k, v in r.items() if k}
        get = lambda names: next((low[n] for n in names if low.get(n)), '')
        c = Card([], '3.0')
        first, middle, last = get(CSV_FIRST), get(CSV_MIDDLE), get(CSV_LAST)
        full, org, prefix = get(CSV_FULL), get(CSV_ORG), get(CSV_PREFIX)
        if not (first or last) and full:
            first = full
        phones, emails = [], []
        for k, v in low.items():
            if not v:
                continue
            if ('phone' in k or 'mobile' in k or 'fax' in k) and not any(x in k for x in ('type', 'label', 'phonetic')):
                phones += [x.strip() for x in v.split(':::') if x.strip()]
            elif ('e-mail' in k or 'email' in k) and '@' in v and 'type' not in k and 'display' not in k:
                emails += [x.strip() for x in v.split(':::') if x.strip()]
        if not (first or last or org or phones or emails):
            continue
        c.set_names(family=last, given=first, middle=middle, prefix=prefix, org=org or None)
        if phones:
            c.set_list('TEL', phones)
        if emails:
            c.set_list('EMAIL', emails)
        note = get(('notes', 'note'))
        if note:
            c.props.append(Prop('', 'NOTE', [], escape(note)))
        cards.append(c)
    return cards


def read_list(path):
    path = os.path.expanduser(path)
    cards = read_csv(path) if path.lower().endswith('.csv') else read_vcf(path)
    assign_ids(cards)
    return cards


# ------------------------------------------------------------------------------------------------ ids, writing

def card_text(card):
    return '\n'.join(card.lines())


ID_PROP = 'X-ORGANIZER-ID'


def assign_ids(cards):
    """Give each card a short id. Work files keep it in X-ORGANIZER-ID, so a contact keeps its id in every
    later version of the list; prepare_import.py removes it again. Cards read for the first time get an id
    made from their content, so reading the same original file always gives the same ids."""
    seen = {}
    for c in cards:
        p = c.one(ID_PROP)
        h = p.value.strip() if p else hashlib.sha1(card_text(c).encode('utf-8')).hexdigest()[:8]
        seen[h] = seen.get(h, 0) + 1
        c.id = h if seen[h] == 1 else '%s-%d' % (h, seen[h])
    return cards


def fold(line, limit=75):
    """Fold a long line at 75 bytes without cutting a character in half."""
    b = line.encode('utf-8')
    if len(b) <= limit:
        return line
    out, cur, size, first = [], '', 0, True
    for ch in line:
        n = len(ch.encode('utf-8'))
        cap = limit if first else limit - 1
        if size + n > cap:
            out.append(cur if first else ' ' + cur)
            cur, size, first = '', 0, False
        cur += ch
        size += n
    out.append(cur if first else ' ' + cur)
    return '\r\n'.join(out)


def write_vcf(cards, path, overwrite=False, keep_ids=True):
    path = os.path.expanduser(path)
    if os.path.exists(path) and not overwrite:
        sys.exit('Not overwriting %s. Choose a new file name (every version is kept).' % path)
    tmp = path + '.part'
    used = set()
    with open(tmp, 'w', encoding='utf-8', newline='') as f:
        for c in cards:
            if keep_ids:
                if not c.id or c.id in used:
                    c.id = hashlib.sha1((card_text(c) + str(len(used))).encode('utf-8')).hexdigest()[:8]
                used.add(c.id)
                p = c.one(ID_PROP)
                if p:
                    p.value = c.id
                else:
                    c.props.append(Prop('', ID_PROP, [], c.id))
            f.write('\r\n'.join(fold(l) for l in c.lines()) + '\r\n')
    os.replace(tmp, path)
    return path


def file_hash(path):
    h = hashlib.sha1()
    with open(os.path.expanduser(path), 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()[:12]


# ------------------------------------------------------------------------------------------------ names

TITLE_WORDS = {'dr', 'dr.', 'mr', 'mr.', 'mrs', 'mrs.', 'ms', 'ms.', 'miss', 'prof', 'prof.', 'dhr', 'dhr.',
               'mevr', 'mevr.', 'ir', 'ir.', 'drs', 'drs.', 'sir', 'madam', 'eng', 'eng.'}


def norm_name(s):
    s = unicodedata.normalize('NFKC', clean_text(s)).lower()
    words = [w for w in re.split(r'[\s,]+', s) if w and w not in TITLE_WORDS]
    return ' '.join(words)


PARTICLES = {'van', 'de', 'der', 'den', 'von', 'da', 'di', 'la', 'le', 'el', 'al', 'bin', 'ten', 'ter', 'du',
             'dos', 'das', 'del', 'y'}


def name_problems(card):
    fam, giv, mid, pre, suf = card.n
    name = card.name()
    out = []
    if name == '(no name)' or not re.search(r'[^\d\s+()\-.]', name) or '@' in name:
        out.append('no-real-name')
        return out
    words = [w for w in re.split(r'\s+', ' '.join((giv, mid, fam)) if (giv or fam) else card.fn) if w]
    if any(re.match(r"^[a-z][a-z'\-]+$", w) and w not in PARTICLES for w in words):
        out.append('lower-case')
    if any(len(w) > 4 and w.isupper() and w.isalpha() for w in words):
        out.append('all-caps')
    if not pre and words and words[0].lower().rstrip('.') in {t.rstrip('.') for t in TITLE_WORDS}:
        out.append('title-in-name')
    if giv and not fam and ' ' in giv.strip() and not card.org:
        out.append('whole-name-in-one-field')
    if any(unicodedata.category(ch) in ('So', 'Sk', 'Sm', 'Co', 'Cs') for ch in name) or '?' in name:
        out.append('symbols')
    if any(re.search(r'\s{2,}', x) or x != x.strip() for x in card.n):
        out.append('extra-spaces')
    if re.search(r'\d', giv + fam):
        out.append('digits-in-name')
    return out


def load_json(path, default=None):
    try:
        with open(os.path.expanduser(path), encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save_json(obj, path):
    path = os.path.expanduser(path)
    tmp = path + '.part'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
