# Phone numbers

## The goal
Every number in international form: `+`, the country code, then the number without its leading 0. Phones
show it nicely in any country, WhatsApp and Telegram find the person, and calls work when travelling.
- Netherlands `06 1234 5678` → `+31 6 1234 5678`
- Iran `0912 345 6789` → `+98 912 345 6789`
- United Kingdom `07700 900123` → `+44 7700 900123`
- USA and Canada `(202) 555-0143` → `+1 202 555 0143` (no leading 0 to drop)

Spaces do not matter to phones. Do not reformat numbers that are already right: it only makes noise.

## Safe fixes (one yes for all of them)
- `00` is the same as `+` from most countries: `0044 7700 900123` → `+44 7700 900123`.
- A 0 kept after the country code: `+98 021 ...` or `+44 (0)20 ...` → drop that 0.
- The same number twice on one card in two forms (`0912 ...` and `+98 912 ...`): keep the `+` one.
`analyze.py --suggest` puts these in the changes file.

## Exceptions to know
- **Italy** (+39), San Marino and the Vatican keep the 0: `06 1234 5678` in Rome is `+39 06 1234 5678`.
- **Russia and Kazakhstan** (+7) use 8 in front at home: `8 912 ...` → `+7 912 ...`.
- **Short numbers** (voicemail `*86`, emergency, bank service numbers with 3 to 5 digits) stay as they are.
- A number without a 0 or + may already contain the code (`31612345678`): `add_code` recognises that.

## Which country? (ask when unsure)
`analyze.py` guesses in this order: the other numbers on the same card ("this contact's other number is
+98, so this one probably is too"), then the person's home country (`--home`), which is only a guess.
Local patterns overlap between countries, so a guess is never enough on its own:
- `06` + 8 digits is a mobile in the Netherlands **and** in France; `07` + 9 digits is a UK mobile.
- `09` + 9 digits is an Iranian mobile; `05` + 9 digits is a Turkish mobile; `04` + 8 digits is Belgian.
In the original project two numbers starting `05` looked Turkish; the person chose to delete them. Show
the guesses as a table ("Contact | Number | Suggested | Why") and let the person decide. "I don't know" is a
fine answer: leave the number as it is.

## Numbers that look wrong
`analyze.py` flags a number whose length is unusual for its country (for example `+31 6` with 7 digits
instead of 8). It may be a typo, an old number, or a landline. Show these to the person; they may know the
right number, or want to delete it. **Never add or remove digits by guessing.**

## The same number under two names
After merging lists, a number can belong to two contacts. One may be wrong (an old number now used by
someone else), or they share a phone (a couple, a shop). Ask whose it is. In the original project the person
said whose one of them was and asked to remove the others from both people.
