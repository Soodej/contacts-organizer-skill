# Where contacts live, and how to get them out and back in

Menus move between versions. If a name below is not there, look for something close (Export, Share, Manage,
Fix & manage) or search the app's help, and tell the person what you are looking for.

The format to ask for is always **vCard** (`.vcf`). CSV works too (`combine.py` converts it), but it can lose
details such as photos and labels.

## First: which places hold contacts?
- **iPhone:** Contacts > **Lists** (top left) shows each account (iCloud, Gmail, Outlook, "iPhone" for
  contacts kept only on the phone) with its count. If two accounts are on, the phone shows both together, and
  the same person can appear twice. Settings > Contacts (on newer iOS: Settings > Apps > Contacts) >
  **Default Account** says where new contacts go.
- **Mac:** Contacts > Settings > Accounts, and the sidebar groups (iCloud, On My Mac, Google ...). With iCloud
  on, the Mac and the iPhone show the same iCloud contacts. `python3 S/mac_contacts.py count` counts what the
  app shows.
- **Android:** the Contacts app's settings show the accounts; contacts are usually in a Google account, but
  some phones also keep them on the device, in a Samsung account, or on the SIM.
- **Google:** contacts.google.com. "Other contacts" (people the person emailed) are separate and are not part
  of the cleanup unless they ask.
- **Outlook:** outlook.com > People, or Outlook on a computer. Often empty when Outlook is used with a Gmail
  account; check the count first (`python3 S/mac_contacts.py outlook` on a Mac with the older Outlook).

## iCloud (iPhone and Mac)
- **Export on a Mac:** `python3 S/mac_contacts.py export W/originals/mac-<date>.vcf` (checks the count). By
  hand: in Contacts select the iCloud group, Edit > Select All, File > Export > Export vCard. Notes are
  included only if Contacts > Settings > vCard > "Export notes in vCards" is on.
- **Export without a Mac:** icloud.com/contacts in a browser: select one contact, select all (Cmd-A or
  Ctrl-A), then in the menu (gear or "...") choose Export vCard.
- **Empty:** on icloud.com/contacts or in the Mac's Contacts app (iCloud group): select all, Delete, confirm.
  It empties every device that uses this iCloud account.
- **Import:** on a Mac `python3 S/mac_contacts.py import FILE` opens the import window (the person clicks
  Import). Check Settings > General > Default Account first: imports go there. On icloud.com: "+" > Import
  Contact.
- **Undo:** icloud.com > account settings > Data Recovery > Restore Contacts brings back an earlier archive
  (it replaces the current contacts and archives them first). The backup files in `W/originals/` also work.

## Google (Gmail, most Android phones)
- **Export:** contacts.google.com > Export (at the top of the list, or under Fix & manage) > Contacts >
  **vCard (for iOS Contacts)**. It goes to Downloads, which a Mac may not let Claude read: ask the person to
  drag it into the work folder.
- **Empty:** tick one contact, use the selection menu to select **all**, then More actions (three dots) >
  Delete > Move to bin. Deleted contacts stay in Google's Bin for 30 days and can be restored from there.
- **Import:** Import (or Fix & manage > Import) > Select file > Import. Google adds a label such as
  "Imported on <date>"; it can be removed afterwards.
- Google has its own "Merge & fix" for duplicates. For a Google-only person it is fine for exact duplicates,
  but it does not fix numbers or names and does not compare with other places.

## Android without Google
- Google Contacts app: Fix & manage > Export to file (and Import from file).
- Samsung Contacts: menu > Manage contacts > Import or export contacts > Export.
- Send the file to the computer (cable, email to oneself, a cloud drive), then into the work folder.

## Outlook
- **outlook.com:** People > Manage contacts > Export contacts (gives CSV) and Import contacts.
- **Outlook on Windows:** File > Open & Export > Import/Export > Export to a file > CSV.
- **Outlook on a Mac:** the new Outlook shows the account's contacts (Microsoft account, Exchange); the older
  Outlook can keep its own. If the person does not use Outlook for contacts, leave it alone.

## Messaging apps
- **WhatsApp** reads the phone's contacts; it finds people abroad only when their numbers have the country
  code, so fixing codes is what makes them appear.
- **Telegram** keeps its own synced copy of the phone's contacts and may show old names for a while. In its
  settings (Privacy and Security > Sync contacts) the person can delete synced contacts and sync again.
- Neither app is a source to clean; changes in the phone's list reach them by themselves.
