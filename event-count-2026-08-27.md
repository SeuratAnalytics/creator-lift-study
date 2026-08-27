# Event count against the plan 3.4 floors — 27 Aug 2026

Built over the reconnaissance corpus: 857 channels, 60,915 videos.
Exclusion log and non-candidate log written. Frame attrition included.

---

## The counts

**30-day band, five positions across the recon window:**

    band                       videos  events  brands  creators
    2026-05-27 to 2026-06-25   19,309      29      29        27
    2026-06-11 to 2026-07-10   18,602      24      24        21
    2026-06-26 to 2026-07-25   18,322      20      20        17
    2026-07-11 to 2026-08-09   18,611      25      25        19
    2026-07-26 to 2026-08-24   20,103      24      24        18

**By band width, ending at capture date:**

    width   videos  events  brands  creators
     30d   20,743      28      28        20
     45d   30,173      34      34        22
     60d   39,127      40      40        25
     90d   58,064      51      51        36

Floors: 40 events, 20 brands, 20 creators.

**A 30-day band does not reach 40 events at any position tested.** It reaches
20 to 29. Sixty days reaches exactly 40, with no margin. Ninety reaches 51.

## The finding that inverts an earlier one

**Distinct brands equals event count in every single run above.**

This is not coincidence and it is not a small-sample artifact. Exclusion 3.3.2
removes *both* events whenever one brand has two whose windows overlap, and
with a 90-day pre-period plus a 14-day outcome window the relevant span is 104
days. Two events for the same brand inside any of these bands overlap
necessarily. So the rule removes every repeated brand, and what survives is
one event per brand by construction.

Two consequences.

**The 20-brand floor is now redundant.** Brands cannot exceed events and here
always equal them, so brands >= 20 exactly when events >= 20. The binding
constraints are the 40-event floor and the 20-creator floor.

**My earlier conclusion was wrong and should be struck.** After the
seven-channel probe I reported that distinct brands was the binding constraint
because it saturates rather than scaling. At full frame it does neither: it
tracks event count one-for-one. The probe was too small for 3.3.2 to bite —
seven channels rarely produced two events for one brand — so the rule's effect
was invisible. The concentration risk that motivated the 3.4 reporting
requirement is, at this scale, structurally impossible: the largest single
brand holds one event, a 1.9% share.

The 3.4 reporting requirement should stay anyway. It costs nothing, and it is
what would reveal this if a future specification changed the overlap rule.

## Where the sample actually goes

Wide window, 459 candidates:

     226  3.3.2 overlapping events        (49%)
     171  3.3.2a non-attributable sponsor (37%)
       7  3.3.3 ambiguous brand term
       2  3.3.1 multiple sponsors
      53  surviving

Also logged: 12,095 videos carried a signal without qualifying, of which 226
named more than one sponsor. And 41 of 898 snapshot channels could not be
walked at all — no resolvable uploads playlist, or an error — now written into
the exclusion log under 3.3.4 at whole-channel scope, so the frame's attrition
is visible rather than only the surviving events' losses.

The two large losses are the overlap rule and non-attribution. Neither is a
defect. The overlap rule is doing exactly what it was written to do, and the
non-attributable videos genuinely carry no single resolvable sponsor.

## The decision

Widening the band is the lever that works, and it is not free. Plan 4.3
justifies cumulative views as the dose measure on the grounds that the 30-day
band "holds video age within a narrow range across the entire sample, so the
ratio of window views to cumulative views, while unknown, is approximately
constant across events rather than varying systematically with age." A 60-day
band doubles that spread and a 90-day band triples it, which weakens the one
argument holding the dose approximation together — and the dose is the
regressor for H2 and H3, the primary questions.

    30 days   ~28 events   underpowered on events; 4.3's argument intact
    60 days    40 events   exactly at the floor, no margin; age spread doubles
    90 days    51 events   comfortable margin; age spread triples

A fourth option, widening the frame, is weak: 10 ChannelCrawler credits remain,
which buys 100 more channels, about 11% more frame and perhaps 3 more events
at 30 days.

**Recommendation, offered as one:** take 60 days and state the widened age
spread as a named limitation in 4.3 alongside the approximation it qualifies,
rather than take 90 and gain margin the design cannot pay for. Forty events
with the dose argument weakened but stated beats 51 with it weakened further,
and beats 28 reported underpowered under 6.4 while the frame plainly contains
more measurable campaigns. But this is the judgment the plan reserves, and
the honest alternative — publish at 30 days and report underpowered — remains
defensible and is the only option that changes nothing.

## Caveat on all of the above

These counts come from the reconnaissance window, 2026-05-27 to 2026-08-27.
The binding band is 30 days closing 90 days before the first outcome pull, and
that date is not fixed. If the pull is late September the band lands near
2026-06-20, inside the recon window and well covered. If it is later, the band
moves earlier than 2026-05-27 and is not covered, and the walk must be
extended before the event build is final.
