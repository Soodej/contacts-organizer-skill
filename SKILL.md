---
name: contacts-organizer
description: Clean up and merge someone's contacts into one tidy list that is the same on their phone, iCloud/Mac, Google and Outlook. Backs up every place first; finds duplicates, empty contacts, misspelled names and phone numbers without country codes (00 instead of +, a missing +31/+44/+98, a digit too many); lets the person tick and edit contacts on a local review page; compares old Google, Outlook or Android lists and lets them pick which to keep; builds one clean vCard file and helps put it back so old copies do not return. Use this whenever someone wants to sort, clean up, de-duplicate, merge, fix or tidy their contacts or address book, fix phone numbers or country codes (for WhatsApp, for example), move contacts between iPhone, Android, Google and Outlook, or asks why deleted contacts keep coming back, even if they never say "organize".
---

# Contacts organizer

This skill comes from a real project. About 230 contacts on an iPhone/Mac (iCloud) and almost 600 in an old
Google account became one clean list of about 400, the same in both places. Duplicates were merged, names fixed,
every number given its country code, and the person chose on a page which old Google contacts to keep. The
scripts save time, but what matters most is the **method and the safety rules**: they come from things that
went wrong.

Scripts are in `scripts/` next to this file. They need Python 3.8+ and nothing else; `mac_contacts.py` is for
a Mac only. Every script explains itself with `-h`. Background reading, opened only when needed:

| File | Read it when |
|---|---|
| `references/sources.md` | getting contacts out of (or back into) iPhone/iCloud, a Mac, Google, Android, Outlook |
| `references/numbers.md` | fixing phone numbers and country codes |
| `references/review-pages.md` | before opening the first review page |
| `references/putting-back.md` | before changing anything in an account, or when old contacts come back |

## Ground rules, and why

1. **Back up every place before anything changes.** Export each place to `W/originals/` and never change
   those files. They are the way back, and the person should keep them for a few weeks after the cleanup.
2. **Work on files; change the accounts once, at the end.** Each round of changes writes a new numbered
   version (`main-1.vcf`, `main-2.vcf` ...), so any step can be undone by going back a version. In the
   original project, changes made directly in the Mac's Contacts app were put back by iCloud twice within
   minutes: deleted contacts returned and numbers got their old format again. What held was emptying the
   account and importing the clean list as brand-new cards.
3. **Plan, show, ask, then do.** Every script has a report or dry run first. Before deleting or merging, name
   what goes, in a short list, and wait for a clear yes. Emptying or importing into an account needs its own yes.
   When an answer can be read two ways ("keep this one, delete the rest"), ask which is meant.
4. **One simple question at a time.** Long reports overwhelm people. Offer a suggested answer, use tables of
   at most about ten rows ("Now | Change to"), round the numbers, and reply in the person's language.
5. **The same name, or the same number, is not proof of the same person.** Couples share a landline, offices
   share a number, numbers get passed on, and two friends can have the same name. Never merge on a name alone.
   When two names share a number, ask whose it is; "remove it from both" is a fine answer too.
6. **Respect how the person names people.** Do not translate names or change their script (Persian, Arabic,
   Cyrillic ... stay as they are), and do not "correct" family words, nicknames or memory aids ("Mum",
   "Anna Gym", "Plumber Jan"). Fix clear mistakes; offer style changes as optional.
7. **Privacy.** Contacts are other people's details. Say once at the start that Claude sees the names and
   numbers it works on, as with anything in this chat, and that the files stay on this computer. Show only
   what a step needs, in small batches; never paste the whole list into the chat, never send it anywhere but
   the person's own accounts, and never message or call anyone.
8. **Accounts and browsers belong to the person.** They sign in themselves. If Claude can control a browser,
   ask before using it and before each change in an account; otherwise guide click by click.
9. **Write things down.** Keep `NOTES.md` in the work folder (template below) and update it after each step.
   Sessions end, and the next one must know where things stand.

## Setup

- **Work folder**, e.g. `~/Contacts cleanup` (ask). Exported files go into `W/originals/`.
- On a Mac, the Terminal (or the app running Claude) may not be allowed to read Downloads, Documents or the
  Desktop. When an export lands there, ask the person to drag it into the work folder (open both folders in
  Finder with `open`). In the original project this cost three tries.
- In the commands below, `S` is the `scripts/` folder and `W` the work folder.

## The steps

### 0. Understand
Ask, one question at a time: Which phone, iPhone or Android? Where else could contacts be (Gmail/Google,
Outlook, an old phone, a SIM card)? What bothers them most (duplicates, messy names, numbers WhatsApp cannot
find, too many old contacts, lists that differ)? Which country do they live in (for country codes)?
Look before guessing: on a Mac `python3 S/mac_contacts.py count`; on an iPhone, Contacts > **Lists** (top
left) shows each account and its count; on Android, the Contacts app's settings show the accounts. Usually an
iPhone keeps contacts in iCloud and an Android phone in Google, and the phone's list is the main one.
Then explain the plan in three or four lines (back up, clean the main list, pick from the others, put one
clean list back) and ask if that is OK.

### 1. Back up every place
See `references/sources.md`. Save each export as `W/originals/<place>-<date>.vcf` (on a Mac:
`python3 S/mac_contacts.py export W/originals/mac-<date>.vcf`). Check each count against what the app shows,
and write the counts in NOTES. Then make the starting version of the main list:
```
python3 S/combine.py W/originals/<main>.vcf --out W/main-0.vcf --go
```
(`combine.py` also turns a CSV export into a vCard list.)

### 2. Look (read-only)
```
python3 S/analyze.py W/main-0.vcf --work W --home <country code> --suggest W/changes-numbers.json
```
Give the headline in a few lines and suggest an order: duplicates, contacts to delete or edit, names, numbers.
Details, with the ids, are in `W/analysis-main-0.txt`; read the section you need. If the person asks about
groups: they are optional. Explain what they are good for (seeing all doctors, emailing a group); for most
people search does the job, and a word in the name ("Dr", "Plumber") makes search work like a group. In the
original project the person asked "why do I need to group them?" and chose to skip.

### 3. Clean, one round at a time
Each round: write a changes file `W/changes-<n>.json` (format: `python3 S/apply.py -h`), then
```
python3 S/apply.py W/main-<n>.vcf W/changes-<n>.json --out W/main-<n+1>.vcf        # dry run
python3 S/apply.py W/main-<n>.vcf W/changes-<n>.json --out W/main-<n+1>.vcf --go   # after the yes
```
Ids stay the same from version to version, so a changes file made earlier still applies later. Run
`analyze.py` again on the new version when it helps.
- **Duplicates.** Exact copies and clear cases: offer to merge them in one batch. Others one at a time: show
  both (name, numbers, emails) and suggest. `merge` keeps the first card and adds what the others have, so
  put the better-named one first.
- **No number or email.** Suggest keeping those with another way to reach them (a Telegram link, an address)
  and the person's own card; ask about the rest.
- **Picking and editing by hand.** When the person wants to choose for themselves ("how can I pick which to
  delete?"), or there are more than about 30 to look at, open a review page: see `references/review-pages.md`.
- **Names.** Batches of five to ten in a table. Likely mistakes first (small letters, capitals, extra spaces);
  style suggestions (a title inside the name, the whole name in the first-name field) only if wanted. Titles
  such as "Dr" go into the title field, so search and sorting work.
- **Numbers.** See `references/numbers.md`. `changes-numbers.json` holds the safe fixes (00 to +, a 0 kept
  after the country code, the same number twice on one card) and country-code guesses. Ask for one yes for the
  safe fixes; show the guesses as a table, especially those based only on the home country. Show numbers with
  an odd length, and never add or remove digits by guessing. Take out what the person declines, then apply.

### 4. Other places (old Google, Outlook, an old phone)
```
python3 S/compare.py W/main-<n>.vcf W/originals/google-<date>.vcf --work W --write-only-other W/only-in-google.vcf
```
Tell the counts plainly ("Google has 590: 190 are also on your phone, 400 only in Google, and many look old").
Old lists often still hold contacts the person deleted from the phone, under older spellings. Open a **keep**
page for the only-there contacts (`review.py --mode keep`), then:
```
python3 S/apply.py W/only-in-google.vcf W/choices-google-keep.json --out W/google-picked.vcf --go
python3 S/analyze.py W/google-picked.vcf --work W --home <code> --suggest W/changes-picked-numbers.json
```
Fix the picks' numbers and duplicates the same way as in step 3, then add them:
`combine.py W/main-<n>.vcf W/google-picked-<m>.vcf --out W/main-<n+1>.vcf --go`, and run `analyze.py` again
for duplicates across the two. If wanted, contacts that are in both but have extra numbers or emails in the
other list can be added with `keep_only` and merged into their main card.

### 5. Final check
Run `analyze.py` once more. Ask about numbers that are under two different names. Then make the import file:
```
python3 S/prepare_import.py W/main-<n>.vcf --out "W/contacts-clean-<date>.vcf"
```

### 6. Put the clean list back
Read `references/putting-back.md` first. In short, for each account to replace: export it again now (it may
have changed since step 1), the person empties it (or Claude does it in the browser after a yes), import the
clean file, then check: count at once, export it and `compare.py` it with the clean file (it should say
SAME), and again after ten minutes, on the computer and on the phone. Say beforehand what is lost and how to
undo it. If only a few changes were made, a full rebuild may not be worth it; see the same reference.

### 7. Tidy up
Offer to keep two things where the person likes (often the Desktop): the clean list, and one folder
"Old contacts backups" with one original export per place. Ask before removing working files, and move them
to the Bin rather than erasing. Stop any review page still running. Update NOTES.

## NOTES.md template (in the work folder)
```
# Contacts: where it stands (update after every step)
Places: <place = count, exported to originals/... on DATE>
Main list: <W/main-N.vcf, count>   Home country code: <..>
Decisions: <e.g. "skip groups", "keep contacts with only a Telegram link", "Turkish numbers deleted">
Done: <step, date, counts>
Open: <review page running on port ..., questions waiting>
Accounts: <iCloud replaced on DATE, checked after 10 min: yes/no; Google: ...>
Next: <one line>
```

## Lessons that cost time before
- A review page cannot change contacts by itself. The person once asked "did you apply what I did on the
  page?". Say clearly: the page saves choices; nothing changes until they say "done" and then yes.
- Google held two and a half times as many contacts as the phone: email contacts, people from old jobs,
  earlier phones, older spellings, and contacts already deleted on the phone. Expect this, and let the person
  pick rather than deciding for them.
- Outlook on a Mac connected to Gmail by IMAP held only one contact, the person's own. Count before planning
  work in a place.
- When importing into the Mac's Contacts app, a few cards were skipped as "already there". Always check the
  count after an import and add what is missing.
- Numbers were saved twice on one card in two forms (`0912 ...` and `+98 912 ...`), some were a digit short,
  and local numbers from another country (`05...`, Turkish) looked like home numbers. Flag them; ask.
- Saying "done" without checking is worse than saying "not checked yet". Count, compare, then report.
