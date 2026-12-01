# Reverse image search — method and limitations

**Results pending.** The plumbing, the subset and the measurement are in place;
the searches themselves are manual and have not been run yet. This document
exists now because the limitations do not depend on the results, and writing
them afterwards invites writing them to suit the numbers.

Reproduce with `python tools/evaluate_reverse_search.py`.

---

## Why this exists at all

We have no reverse image search API. At Workshop 1 André Paul suggested the
workaround directly: do a subset by hand, capture what the engines return, and
mock it into the pipeline.

It is also the only open question that could still change the architecture.
Hashing recovers **13 of 25** real cases. The 12 it misses are almost all heavy,
off-centre crops, and the reason is structural: a perceptual hash describes the
whole frame, so reframing the picture changes the hash completely
([`findings-hashing.md`](findings-hashing.md)).

Reverse image search is *supposed* to cover exactly that failure, because
search engines match local features rather than a whole-frame descriptor. **That
claim has never been tested on our data.** If it holds, the multi-probe design
is vindicated with a number. If it does not, we need to know in December.

## The subset is chosen, not sampled

16 of 25 cases, 2 engines each, 32 searches:

- **all 12 cases hashing misses** — the only place a second probe can earn its cost
- **4 cases hashing finds**, as controls

Sampling at random would have produced a number dominated by cases hashing
already handles, which tells us nothing about whether the probes are
independent. The controls answer a separate question: where both probes *can*
answer, do they agree? A probe that finds exactly what hashing finds is
redundant no matter how good its own score looks.

`tools/make_reverse_search_worksheet.py` re-derives the miss list by querying
the index, so the subset does not go stale when the dataset grows.

## What is measured

| | |
| --- | --- |
| **recall on hashing's misses** | the headline. The other numbers are context. |
| recall per engine | do the engines differ, and is one enough? |
| rank of the correct result | rank 1 and rank 14 are different user experiences |
| agreement on the controls | independent probes or redundant ones? |
| date agreement | does the engine's date match our ground truth? |

A date that disagrees with ours is not automatically an engine error. It may
have surfaced a **different and earlier** copy, in which case our ground truth
is what needs correcting — a finding rather than a nuisance.

## Replay, not search

`service/probes/reverse_search_probe.py` performs no search. It looks up
results a human recorded and returns them like any other probe. Three things
keep that honest:

**Every appearance is marked `replayed=True`,** and the panel is required to
show it. A mock that looks live would make the demo claim a capability the
project does not have, which is worse than having no mock: the entire value of
the confidence tiers is that a user can tell what the evidence is.

**"Not searched" is distinct from "searched, found nothing".** Only 16 of 25
cases were searched, so most media reaching the service was never searched at
all. The probe raises rather than returning empty in that case, and the service
reports `reverse_search` in `probes_failed`. Collapsing the two would turn a gap
in our coverage into apparent evidence of absence — the single most dangerous
error this system could make.

**A reverse-search hit alone is `candidate_match`, never `strong`.** `strong` is
reserved for exact perceptual identity, which is the only thing with a measured
false-positive rate (0 in 600 on real pairs). Reverse search has no measured
false-positive rate here, and the results are replayed and human-judged.
Promoting it would be unearned.

Lookup is by sha256 of the queried bytes. There is a perceptual fallback at PDQ
≤ 8, because the demo path re-encodes: the extension captures from the stream
and Mastodon's copy is not byte-identical to the file we searched with. That
threshold means "the same picture, re-encoded" — unrelated images sit above 90
on this corpus. The fallback is a lookup mechanism, not evidence, and it never
changes what the recorded result says.

## Limitations, which are substantial

These constrain what the results can be used to claim, and they belong in the
report next to any number from this probe.

**Manual search is not an API.** Results are personalised, region-dependent and
session-dependent. Another person, on another connection, on another day, would
not get the same list. The captured results are one observation, not a
reproducible measurement.

**A human applies judgment an API response does not give you.** Deciding that a
result "is" the original involves looking at the page and recognising the photo.
An automated probe would have to make that decision from metadata and would
almost certainly do worse. **So these numbers are an upper bound on what an
automated reverse-search probe could achieve**, not an estimate of it.

**It cannot be re-run at scale**, so it cannot be part of the automated
evaluation, cannot be regression-tested, and cannot grow with the dataset.

**Search indexes change.** A result captured in December may not reproduce in
February. Every row carries `searched_date` for that reason.

**The subset is small and deliberately adversarial.** 16 cases chosen to be hard
for hashing. The recall figure is not comparable to hashing's, which is measured
over the whole corpus.

## What it would take to do properly

A paid reverse image search API — Google Cloud Vision Web Detection, TinEye,
Bing Visual Search — run over the full corpus, with the probe deciding from the
response rather than a human deciding from the page. That is the honest
recommendation, and the cost of it is the reason this workaround exists.

Worth saying plainly at Workshop 2: the probe covering our largest failure class
is the one we cannot automate, and that is a resourcing constraint rather than a
design choice.
