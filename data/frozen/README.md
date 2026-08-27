# Frozen artifacts

Files here are inputs the study is committed to, not outputs it produces.
Each is hashed alongside the plan, the mapping, and the channel snapshot, and
verified at load by `src/snapshot.py`.

## `common_words_5000.txt` — NOT YET PRESENT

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

**Why it is not here.** The retrieval tooling available to this session
converts fetched pages through a summarising model rather than returning
bytes, so it cannot produce a 5,000-line file faithfully — it returned a line
count for the upstream file that does not match it. Fetching by other means is
not available here.

Substituting a different frequency list was rejected rather than improvised.
The list decides which brand terms are excluded as common words, so a
different corpus is a different sample, and that is a founder decision under
GOVERNANCE §2.

**To supply it:** download the upstream file, take the first 5,000 lines, save
here as `common_words_5000.txt`, and record the retrieval date in
`data/frozen/RETRIEVED.json`. `src/events.py` refuses to run the 3.3.3 screen
until it exists, and `src/snapshot.py` will then hash it with the other frozen
artifacts.

    head -5000 google-10000-english.txt > data/frozen/common_words_5000.txt
