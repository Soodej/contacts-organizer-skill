# Contacts organizer: a Claude skill

Turn messy contacts spread over a phone, iCloud, Google and Outlook into **one clean list: no duplicates,
names spelled right, every number with its country code, and the same list everywhere.** Claude does the work
and you make the decisions, one simple question at a time.

It was built from a real cleanup: about 230 contacts on an iPhone and almost 600 in an old Google account
became one list of about 400, the same on the phone, the Mac and Google. Everything that went wrong along the
way became a rule in this skill.

## What it does
- Finds where your contacts are and **backs up every place first**.
- Finds duplicates (the same number, email or name), contacts with no number or email, names with small
  letters or extra spaces, and numbers that need fixing: `00` instead of `+`, no country code, a digit too
  many or too few, the same number saved twice.
- Opens a **page in your browser** where you tick contacts to delete and edit names and numbers yourself.
  Your clicks are saved as you go; nothing changes until you say "done" and agree to what Claude shows you.
- Compares old lists (Google, Outlook, an old Android phone) with your phone, and lets you **pick which old
  contacts to keep** on another page.
- Builds one clean contacts file and helps you **put it back** in iCloud, Google or Outlook, then checks that
  old contacts do not come back (they can: iCloud put deleted contacts back twice in the original project).

## What it never does
- It never changes your contacts without asking. It works on copies, keeps every version, and asks before
  changing anything in your accounts.
- It never deletes your backups, and it asks before removing even its own working files.
- It does not send your contacts anywhere except your own accounts, and never messages or calls anyone.
- It does not sign in for you. You sign in to Google or iCloud yourself.

**Privacy:** to help, Claude reads the names and numbers it works on, as with anything you share in a chat.
The files stay on your computer.

## What you need
- **Claude Code**: the Claude desktop app (Code tab), the VS Code extension, or the terminal app. You need a
  paid Claude plan.
- **A computer.** A **Mac** works best (Claude can read the Contacts app directly). Windows and Linux work
  too: you export your contacts as a file, and Claude does the rest.
- **Python 3.** It comes with most Macs. If asked, accept the "command line developer tools" install.
- Nothing else to install.

## Install
Run this in Terminal (Mac/Linux):
```bash
git clone https://github.com/Soodej/contacts-organizer-skill ~/.claude/skills/contacts-organizer
```
On Windows (PowerShell):
```powershell
git clone https://github.com/Soodej/contacts-organizer-skill $env:USERPROFILE\.claude\skills\contacts-organizer
```
No git? Click **Code > Download ZIP** on this page, unzip it, rename the folder to `contacts-organizer`, and
move it into `.claude/skills/` in your home folder (create the folders if they do not exist).

Then open Claude Code in any folder and say, in any language: **"Help me clean up my contacts."**

## Tips
- An afternoon is usually enough. You can stop at any time; Claude keeps notes and continues next time.
- Have your phone at hand: Claude will ask you to look at counts there.
- After the cleanup, keep the backup folder for a few weeks before deleting anything.
- Favourites and emergency contacts on an iPhone may need to be set again after the clean list is imported.

## Files
- `SKILL.md`: the instructions Claude follows.
- `references/`: background Claude reads when needed (where contacts live, phone numbers, review pages,
  putting the list back).
- `scripts/`: the tools (Python, no extra installs). Each one explains itself with `python3 scripts/NAME.py -h`.
- `tests/`: made-up contacts and a test run: `python3 tests/run_tests.py`.

MIT licence. Not made by or connected to Apple, Google, Microsoft or Anthropic.
