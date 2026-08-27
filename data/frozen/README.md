# Frozen artifacts

Files here are inputs the study is committed to, not outputs it produces.
Each is hashed alongside the plan, the mapping, and the channel snapshot, and
verified at load by `src/snapshot.py`.

## `common_words_5000.txt` — PRESENT AND FROZEN

Required by plan 3.3.3. The brand term must not appear in this list, and that
screen is the whole of the ambiguity exclusion since the Trends entity
requirement was withdrawn.

**Specification (plan 3.3.3):** the first 5,000 entries of the
`google-10000-english` word list, derived from the Google Web Trillion Word
Corpus, retrieved on a recorded date and committed to this repository.

Upstream:
`https://raw.githubusercontent.com/first20hours/google-10000-english/master/google-10000-english.txt`

**Format:** one lowercase word per line, 5,000 lines, no header, no blank
lines, LF endings. Ordered by descending corpus frequency, so the first 5,000
lines are the 5,000 most frequent words.

**Provenance.** Retrieved 2026-08-27 and committed. Full record in
`RETRIEVED.json`.

    sha256  6d0652ca22d84a8b9a1c54f77b28edbb5ea6c330cfa46272e01d4ab4d6133b11
    md5     90b753b26a9ee26d82e8ec4756024fd1
    lines   5000        bytes  36708

Verified on arrival: exactly 5,000 non-empty lines, all lowercase, no
whitespace inside terms, no duplicates, LF endings. All eight roster terms
plan 3.3.3 names as the cases this screen must catch are present in the list:
public, article, future, purple, square, ridge, element, factor.

**How it bites.** The screen tests the attributed brand term. A tier-1 roster
hit carries the roster's brand name, so "Public Investing" is tested rather
than "public" and survives. A tier-2 attribution carries the domain label, so
`public.io` yields "public" and is excluded. The screen therefore falls far
harder on tier-2 than on tier-1, which is the argument for building the roster
broadly: a domain on the roster is judged by its brand name, a domain off it
by an accident of spelling.

It is hashed with the plan, the mapping, and the snapshot, and verified at
load by `src/snapshot.py`. Committed rather than fetched at runtime so a
reader needs no external resource and an upstream change cannot silently alter
which brands the study excluded.
