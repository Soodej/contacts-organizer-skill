"""Write made-up contact lists for the tests (fake names, numbers from fiction ranges)."""
import base64, os, quopri
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
os.makedirs(D, exist_ok=True)
photo = base64.b64encode(bytes(range(256)) * 3).decode()

def card(*lines):
    return 'BEGIN:VCARD\r\nVERSION:3.0\r\n' + '\r\n'.join(lines) + '\r\nEND:VCARD\r\n'

def fold(line):
    out, first = [], True
    while len(line) > 75:
        out.append(line[:75 if first else 74]); line = line[75 if first else 74:]; first = False
    out.append(line)
    return '\r\n '.join(out)

phone = ''.join([
    card('PRODID:-//Apple Inc.//macOS 13.7//EN', 'N:Bakker;Anna;;;', 'FN:Anna Bakker',
         'item1.TEL;type=pref:+31 6 00000001', 'item1.X-ABLabel:_$!<Mobile>!$_',
         'EMAIL;type=INTERNET;type=HOME;type=pref:anna@example.com',
         fold('PHOTO;ENCODING=b;TYPE=JPEG:' + photo), 'X-ABUID:A0000001-0000-4000-8000-000000000001:ABPerson'),
    card('N:;Anna;;;', 'FN:Anna', 'TEL;type=CELL;type=VOICE:06-00000001', 'X-ABUID:A0000002:ABPerson'),
    card('N:smith;dr tom;;;', 'FN:dr tom smith', 'TEL;type=CELL:0044 7700 900001', 'X-ABUID:A0000003:ABPerson'),
    card('N:;Reza Ahmadi;;;', 'FN:Reza Ahmadi', 'TEL;type=CELL:+98 912 000 0002', 'TEL;type=HOME:0912 000 0003',
         'X-ABUID:A0000004:ABPerson'),
    card('N:;مریم;;;', 'FN:مریم', 'TEL;type=CELL:‎+98 935 000 0004‎', 'TEL;type=CELL:09350000004',
         'X-ABUID:A0000005:ABPerson'),
    card('N:;Voice Mail;;;', 'FN:Voice Mail', 'TEL:*86', 'X-ABUID:A0000006:ABPerson'),
    card('N:;Home;;;', 'FN:Home', 'TEL;type=HOME:+98 021 0000 0005', 'X-ABUID:A0000007:ABPerson'),
    card('N:;Sara;;;', 'FN:Sara', 'item1.URL:https://t.me/example_sara', 'item1.X-ABLabel:Telegram',
         'X-ABUID:A0000008:ABPerson'),
    card('N:;Mike 😀;;;', 'FN:Mike 😀', 'TEL:+31 6 0000001', 'X-ABUID:A0000009:ABPerson'),
    card('N:Jansen;Peter;;;', 'FN:Peter Jansen', 'TEL;type=HOME:+31 20 000 0006', 'X-ABUID:A0000010:ABPerson'),
    card('N:Jansen;Marie;;;', 'FN:Marie Jansen', 'TEL;type=HOME:020 000 0006', 'TEL;type=CELL:+31 6 00000007',
         'X-ABUID:A0000011:ABPerson'),
    card('N:Rossi;Luca;;;', 'FN:Luca Rossi', 'TEL;type=WORK:06 0000 0008', 'NOTE:Met in Rome\\, 2019',
         'X-ABUID:A0000012:ABPerson'),
    card('N:Me;Myself;;;', 'FN:Myself Me', 'EMAIL;type=INTERNET:me@example.com', 'X-ABUID:A0000013:ABPerson'),
])
open(os.path.join(D, 'phone.vcf'), 'w', encoding='utf-8', newline='').write(phone)

google = ''.join([
    card('FN:Anna Bakker', 'N:Bakker;Anna;;;', 'EMAIL;TYPE=INTERNET:anna@example.com', 'TEL;TYPE=CELL:+31600000001',
         'CATEGORIES:myContacts'),
    card('FN:Tom Smith', 'N:Smith;Tom;;;', 'EMAIL;TYPE=INTERNET:tom@example.org', 'TEL;TYPE=CELL:+44 7700 900001',
         'CATEGORIES:myContacts'),
    card('FN:Old Colleague', 'N:Colleague;Old;;;', 'EMAIL;TYPE=INTERNET:old.colleague@example.net',
         'CATEGORIES:myContacts'),
    card('FN:Bob Builder', 'N:Builder;Bob;;;', 'item1.TEL:0031 6 00000009', 'item1.X-ABLabel:Mobile',
         'CATEGORIES:myContacts'),
    card('FN:Bob Builder', 'N:Builder;Bob;;;', 'TEL;TYPE=CELL:+31 6 00000009', 'CATEGORIES:myContacts'),
    card('FN:Name Only', 'N:Only;Name;;;', 'CATEGORIES:myContacts'),
    card('FN:Voice Mail', 'N:;Voice Mail;;;', 'TEL:*86'),
])
open(os.path.join(D, 'google.vcf'), 'w', encoding='utf-8', newline='').write(google)

def qp(s):
    return quopri.encodestring(s.encode('utf-8')).decode('ascii').replace('=\n', '')

long_note = 'یادداشت طولانی ' * 8
note_qp = qp(long_note)
note_lines = [note_qp[i:i + 70] for i in range(0, len(note_qp), 70)]
android = (
    'BEGIN:VCARD\r\nVERSION:2.1\r\n'
    'N;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:' + qp('احمدی') + ';' + qp('رضا') + ';;;\r\n'
    'FN;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:' + qp('رضا احمدی') + '\r\n'
    'TEL;CELL:09120000002\r\n'
    'TEL;HOME:+44 7700 900123\r\n'
    'NOTE;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:' + '=\r\n'.join(note_lines) + '\r\n'
    'END:VCARD\r\n'
    'BEGIN:VCARD\r\nVERSION:2.1\r\nN:Doe;Jane;;;\r\nFN:Jane Doe\r\nTEL;CELL;PREF:+1 202 555 0143\r\n'
    'EMAIL;HOME:jane@example.com\r\nEND:VCARD\r\n'
)
open(os.path.join(D, 'android.vcf'), 'w', encoding='utf-8', newline='').write(android)

outlook = ('First Name,Middle Name,Last Name,Title,Company,E-mail Address,Mobile Phone,Home Phone,Notes\r\n'
           'Jane,,Doe,Ms.,Example Ltd,jane@example.com,+1 202 555 0143,,\r\n'
           'Kees,,de Vries,,,"kees@example.nl",06 00000010,,"Neighbour, lives at no. 5"\r\n')
open(os.path.join(D, 'outlook.csv'), 'w', encoding='utf-8', newline='').write(outlook)

gcsv = ('First Name,Middle Name,Last Name,Phonetic First Name,Name Prefix,Organization Name,Labels,'
        'E-mail 1 - Label,E-mail 1 - Value,Phone 1 - Label,Phone 1 - Value,Phone 2 - Label,Phone 2 - Value\r\n'
        'Anna,,Bakker,,,,* myContacts,* Home,anna@example.com,Mobile,+31 6 00000001 ::: 06 00000011,,\r\n'
        'Ali,,Karimi,,Dr,,* myContacts,,,Mobile,0912 000 0012,Work,021 0000 0013\r\n')
open(os.path.join(D, 'google.csv'), 'w', encoding='utf-8', newline='').write(gcsv)
print('written to', D)
