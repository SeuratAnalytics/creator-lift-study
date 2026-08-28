# Pre-freeze checklist and item 4 — 28 Aug 2026

Queue items 4, 7 and 8. Item 4 built from plan 5.5 as written in v1.16.

---

## Item 4, detection floor (5.5)

Implemented. Synthetic effects of increasing size are injected onto the
forecast counterfactual and the estimator re-run against each; the floor is the
smallest injected effect recovered with 80% probability at the 95% credible
level. It uses the fitted pre-period model and the forecast only, so it runs
before the outcome window exists, as 5.5 requires.

    strong donors  floor  4%   detection by size: 1%:0.00 2%:0.00 4%:0.88 6%:1.00 ...
    weak donors    floor 12%   detection by size: 1%:0.25 2%:0.00 4%:0.12 6%:0.50 12%:1.00

The floor is a property of the event, and donor quality moves it by a factor of
three. `classify_result` applies 5.5's pre-committed rule mechanically, so
"below detection" and "no effect" are separated at computation rather than at
write-up.

## Item 5 revisited: 6.2 resolved, with the evidence published

v1.17's resolution holds against the real data. `events_per_brand` runs before
the fit:

    events 43, distinct brands 43, max events per brand 1
    brand random intercept identifiable: FALSE

So the structure is creator-only, clustered on creator, and clubSandwich
accepts it — reach p=0.023, df=10.7 on simulated panels. The check is not
hard-coded: given a panel where brands repeat it selects the crossed structure
instead. The tabulation is published as the evidence rather than the assumption
being asserted.

## Pre-freeze checks caught three leaks in the live sample

Running the checklist against the real 60-day band surfaced three domains that
had entered as brands and should not have.

**`grahamstephan.com`, via `@thegrahamstephanshow`.** The creator-owned screen
caught it on `@grahamstephan` and missed it on the same creator's second
channel. This is the narrowness I built in deliberately and flagged; it bites
in practice. The screen now also matches where the domain label is *contained*
in the channel handle or name, requiring at least 8 characters so that "tech"
inside "techlinked" cannot exclude a real sponsor. Errs toward removing events.

**`discordapp.com`.** `discord.com` and `discord.gg` were blocked; the app
domain was not, so Discord entered as the brand "discordapp".

**`urlgeni.us` and `shopltk.com`.** Family variants of infrastructure already
listed — geni.us and ltk.app respectively.

All three are blocklist decisions under mapping 9c, which fixes them before
candidacy.

## The consequence, and it needs a decision

Correcting those three cost four events. The 60-day band now yields 43 rather
than 47, and 60 days was chosen precisely because 45's one-event margin could
not absorb the 3.3.5 attrition that runs after retrieval.

    width   events  creators   after 3.3.5 at 1 in 8
     45d       40        27          35.0   BELOW 40
     60d       43        28          37.6   BELOW 40
     75d       54        37          47.2   OK
     90d       62        43          54.2   OK
    105d       68        46          59.5   OK

**At the attrition rate the probe implies, 60 days no longer clears the floor
once 3.3.5 runs.** And that projection is optimistic: it counts only 3.3.5 and
not the new 5.2a pool adequacy gate, which excludes on held-out donor accuracy
below 0.60 and whose real-world exclusion rate is unknown until retrieval.

The reasoning that chose 60 over 45 — take the minimum width that clears with
enough margin to survive post-retrieval attrition — now points at 75 or 90.
The same cost applies as before and is now larger: 4.3's dose approximation
rests on video age being held narrow, and 75 days is two and a half times the
original 30.

Not changed. The band is a registered sample parameter.

## Checklist status

Mapping section 10:

- [x] Smoke test run, tier A viability confirmed (both smoke runs)
- [~] Trends topic entities resolved — **this item is stale.** The entity
      requirement was withdrawn in v1.2 as unimplementable: the explore
      endpoint returns no entity metadata. The word-list screen and the 3.3.5
      floors do that work now. Recommend striking the line.
- [ ] Founder review of the tier B cap and adjacency graph
- [x] Finance tier A viability: 19 surviving events on Finance channels
- [x] Brand-to-domain map reviewed: 109 brands, 133 domains, disjoint from both
      blocklists; 13 of 43 events attribute via roster, 30 via domain label
- [x] File hashed (OSF recording is founder)

Plan section 13:

- [ ] **First outcome pull date — the last blocker, founder**
- [x] Channel snapshot captured and archived
- [x] Donor mapping written and hashed (freeze is founder)
- [x] Trends access route decided
- [ ] Founders read section 9 and accept publishing under every failure condition
- [ ] Registration

**Also stale:** section 13 still reads "which fixes the 30-day upload band".
v1.14 set 60 days and this analysis may move it again.
