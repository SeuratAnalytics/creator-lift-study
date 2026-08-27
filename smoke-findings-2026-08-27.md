# Smoke test findings — 27 Aug 2026

Trial credit. 5 standard-queue tasks, $0.0135 spent, balance $1.0000 -> $0.9865.
Raw JSON for every task in `data/raw/`. Task ids in `data/smoke_state.json`.

Handoff brief section 6 asks five questions. **This run answers two.**

---

## Q1. Endpoint verification — ANSWERED, PASS

    path = v3/keywords_data/google_trends/explore/task_get/...
    se   = google_trends
    probe "christmas tree" peaked in month 12, 53 points

Structural and behavioral checks both pass. We are on real Google Trends,
not the proprietary `dataforseo_trends` index.

## Q2. Volume floor — ANSWERED, BUT THE ANSWER IS CONFOUNDED

15/17 probe brands cleared the 3.3.5 zero-fraction floor. Excluded:
`gamer supps` (81.4% zeros), `legion athletics` (100% zeros, and only 14
points returned rather than 104).

**The result is not trustworthy as stated, because of batch composition.**
Trends normalizes 0-100 across the keywords inside a single request. smoke.py
batches `PROBE_BRANDS` by list position, so each batch's scale is set by
whichever brand in it happens to have the most volume:

| batch | max=100 term | others (max value) |
|---|---|---|
| 0 | quince | vuori 37, nordvpn 9, surfshark 8, incogni 4 |
| 1 | tecovas | ag1 52, olipop 46, javy coffee 21, magic spoon 20 |
| 2 | chime | whoop 20, secretlab 2, gamer supps 1, legion athletics 0 |
| 3 | rocket money | monarch money 28 |

Chime is a national fintech and it set the scale for batch 2. The three
creator-scale brands sharing that request were compressed toward zero by the
normalization, not necessarily by their own search volume. NordVPN scoring
max=9 against Quince is the same artifact in a batch that happened to pass.

So the two exclusions may be real, or may be an artifact of who they rode
with. Plan 3.3.5 is a statement about whether a brand's own series resolves,
and this test cannot separate the two. **Re-running the low scorers batched
against comparable-volume terms, or against a fixed anchor, would separate
them. That is new retrieval and is not authorized.**

## Q3. Finance pool viability — NOT ANSWERED

Not addressable from Trends data alone. Requires the YouTube event build to
know which Finance competitors have overlapping candidate events. Structural
position unchanged: Finance draws tier A from itself alone (15 entries) and
is the exposed category per mapping section 9.

## Q4. Cross-pull variance — NOT ANSWERED

smoke.py deliberately does one pull per series. The CV in plan 3.3.5 needs at
least two pulls of a byte-identical request, and the plan requires five spaced
an hour apart. Nothing here measures whether the 15% bound is vacuous or
disqualifying. `trends.retrieve_series` implements the protocol but was not
exercised.

## Q5. Entity resolution — NOT ANSWERED

The ambiguous donor entries flagged in mapping section 9 — Public, Stash,
Article, Future, Purple — were not probed. The probe list is treated brands
only. No entity resolution was performed for any donor pool entry.

---

## Incidental findings

**No window stitching is required anywhere in this study.** A 104-day request
returned 104 daily points; a 366-day request returned 53 weekly points. The
primary 90/14 specification spans 104 days, and the widest section 8.1
sensitivity spec (90-day pre + 28-day outcome) spans 118 days. Both are inside
the daily-granularity range, so the Eichenauer et al. stitching procedure in
plan 4.2 has no occasion to fire. Worth confirming before registration, since
it removes a rescaling step and a source of error from the published method.

**All 135 donor terms pass request validation.** Every tier A, tier B, and
tier C string in the mapping was checked offline against the forbidden-
character and length rules in `SeriesRequest.__post_init__`. None would abort
a run. This does not speak to whether they resolve to Trends entities (Q5).

**`legion athletics` returned 14 points, not 104.** Distinct from the zero
issue and not explained by normalization. Should be understood before it is
recorded as a floor exclusion.

## Code notes, not plan matters

- `smoke.py` reports spend as `1.0 - balance`, hardcoding a $1.00 opening
  balance. Wrong for any other starting balance. The report path used here
  prints the balance instead.
- `smoke.py` does not call `require_balance` before posting. Immaterial at 5
  tasks, matters for the full run.
- `config.TRENDS_READY` is declared and unused.
