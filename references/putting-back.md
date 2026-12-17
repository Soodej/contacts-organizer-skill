# Putting the clean list back

## What happened in the original project
The Mac's contacts were cleaned directly in the Contacts app (merges, deletions, number fixes). Hours later,
after many more changes, the count went from 408 to 418: twelve deleted contacts were back and about a
hundred numbers had their old format again. Restoring the clean state worked, and was undone again within
minutes. Most likely iCloud's copy on the server (or another device) won over the Mac's changes. What held:
every card deleted, so the account was empty on all devices, then the clean list imported as **new** cards
(old ids removed, which `prepare_import.py` does), then checked at once and again after eight minutes.

So for big changes, replace the account's contacts with the clean file instead of editing them one by one.

## Before replacing: say what it means
Tell the person, in a few lines, and get a yes:
- Everything in that account is deleted and the clean list comes in. The phone follows within minutes.
- How to undo: the export in `W/originals/` (made again just now), Google's Bin (30 days), or iCloud's Data
  Recovery > Restore Contacts.
- What may need doing again: **favourites**, **emergency contacts** (Medical ID on iPhone), groups or labels,
  ringtones set per contact, and contacts linked across accounts. Photos come along when they were in the
  export.
- If the phone uses two accounts for contacts (say iCloud and Google), decide with the person which one is
  the home of their contacts. Either put the clean list in both, or turn contacts off for the other account
  (only after checking that everything is in the main one), or the phone will show people twice.

## Replacing, step by step (one account at a time)
1. **Export it again now** to `W/originals/<place>-<date>-before-import.vcf`. It may have changed since the
   first backup, and this is the copy to go back to.
2. **Empty it.** See `sources.md` for where. The person can do it, or Claude in the browser after a yes. Check
   that it shows 0 before going on. If the person deletes from the phone instead, that is fine too.
3. **Import** `contacts-clean-<date>.vcf` (from `prepare_import.py`). If an import window offers to review
   duplicates, the account was not empty: stop and look.
4. **Check at once:** the count must match. Export again and run
   `python3 S/compare.py W/contacts-clean-<date>.vcf W/<place>-check.vcf --work W`: it should say SAME.
5. **Check again after about ten minutes**, on the computer and on the phone (Contacts > Lists shows counts).
   Spot-check a contact that had been deleted and a number that had been fixed.
6. Write the result in NOTES.

If old contacts come back after this, do not restore again and again. Compare to see what came back, check
which devices are signed in to the account (an old phone or iPad can push its copy back), and ask the person
to sign that device out of contacts sync or update it first.

## Only a few changes? No rebuild needed
For a handful of fixes, give the person a short list to change on their phone, or, on a Mac, change the cards
in the Contacts app directly. Export a backup first (`mac_contacts.py export`). These AppleScript forms worked
in the original project (names are examples):
```
osascript -e 'tell application "Contacts"
  set p to first person whose name is "Anna Bakker"
  set value of (first phone of p whose value is "06-12345678") to "+31 6 12345678"
  make new email at end of emails of p with properties {label:"home", value:"anna@example.com"}
  delete (every phone of p whose value is "0612345678")
  set last name of p to "Bakker"
  save
end tell'
```
`delete p` then `save` removes a whole contact. Check the count afterwards and again after ten minutes: if
iCloud undoes the changes, switch to replacing the account as above.
