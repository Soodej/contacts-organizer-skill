# Review pages

A review page is where the person makes the choices Claude should not make: who to delete, who to keep, and
what a name or number should be. It runs only on their own computer (`127.0.0.1`). In the original project
the person asked for exactly this ("how can you give me a list to select the ones I want to delete?", then
"I want to be able to edit them") and used it for every big decision.

## Running one
```
nohup python3 S/review.py --list W/main-3.vcf --work W --name cleanup --home 31 > W/review-cleanup.log 2>&1 &
```
Read the log for the address (it picks a free port from 8791 up) and the process id. Open the address in the
person's browser (on a Mac: `open http://127.0.0.1:8791/`). Stop it with `kill <id>` when done.

- `--mode edit` (default): tick to delete (red); **Edit** changes the title, first, middle and last name,
  company, numbers and emails. Filters show possible duplicates (grouped), contacts with no number or email,
  numbers to check, and names to check; badges say what is wrong with each.
- `--mode keep`: tick the contacts to keep (green). "Tick all shown" after a search (a city, a company, an
  old job) picks many at once.
- Every click is saved to `W/choices-NAME.json`. Closing the browser loses nothing. Started again with the
  same `--name`, the page continues where it was. Use a **new name for each round** (cleanup-2 ...), so
  choices that were already applied do not come back.

## What to tell the person (short)
> The page is open in your browser. Tick the contacts you want to delete (they turn red), or press Edit to
> change a name or number. Your choices are saved as you click, so you can stop and come back. Nothing
> changes in your contacts until you tell me "done" and agree to what I show you.

For a keep page:
> Tick the contacts you want to keep (they turn green). The search box helps: try a city or a company, then
> "Tick all shown". Tell me "done" when you have finished.

## When they say "done"
1. Apply the choices to the list the page was made from (or a newer version: the ids are the same):
   `python3 S/apply.py W/main-3.vcf W/choices-cleanup.json --out W/main-4.vcf` (dry run).
2. Tell them what will happen in plain words: how many deleted (list the names if up to about 15; otherwise
   the count and a few examples, with the full list in the dry run output) and each edit as "now → after".
3. After a yes, run it again with `--go`, and stop the page.

If Claude changed the list while the page was open, the dry run shows it. A page edit replaces the fields the
person changed, so if both changed the same contact's numbers, show the person both and ask.

## Lessons that shaped the page
- The first version made the person copy their choices and paste them into the chat. They forgot, and later
  asked whether their ticks had been applied. Now every click is saved, and the page itself says that nothing
  changes until "done".
- The person wanted to edit, not only delete. Deleting and editing are on the same page.
- Search by part of a number works (four digits or more), so the person can find "that number ending 5821".
- Names in right-to-left scripts show correctly next to Latin ones.
