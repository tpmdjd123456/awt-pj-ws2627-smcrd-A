# Findings — perceptual hashing on our corpus

Two measurements, and they disagree. Read both.

| | real reuse | synthetic transformations |
| --- | --- | --- |
| what | the 40 reused copies found in the wild | 800 generated variants of the same 40 originals |
| recall | **22/40 (55%)** | **593/800 (74%)** |
| recall@3 and @5 | 22/40 — unchanged | — |
| earliest-date accuracy | **22/22 of answered queries** | — |
| false positives, `strong` tier | **0 in 1,560** | **0 in 32,000** |
| false positives, `candidate` tier | 0 | 1 |
| reproduce | `python tools/evaluate_hashing.py` | `python tools/evaluate_transformations.py` |

Two results that are not in that table and matter as much:

- **No image in the corpus carries a C2PA manifest** — 0 of 80, originals and
  reused copies alike. [Ablation](#ablation--what-each-probe-and-measure-contributes).
- **Recall does not improve with k.** When hashing finds the original it ranks
  first; when it misses, the original is not in the list at all.

The gap between 55% and 74% is the most useful thing in this document, and
[the section on it](#why-the-two-numbers-disagree) is the one to read before
quoting either.

Measured 6 December 2026 on the complete 40-case dataset. Earlier drafts quoted
40% / 89% (10 cases) and 52% / 75% (25 cases); both are superseded. See
[Thresholds](#thresholds-and-why-they-are-what-they-are) for why they changed
by more than the extra cases alone explain.

---

# Part 1 — real reuse (40 cases)

## Headline

**Perceptual hashing recovers 22 of 40 originals, with 0 false positives in
1,560 non-matching comparisons.**

It is not a partial success that more tuning will fix. The eighteen it misses
are missed by a wide margin, and the reason is structural.

## What separates the hits from the misses

The transformation, almost entirely:

| transformation | recovered | share of corpus |
| --- | --- | --- |
| resize | **12/12** | 30% |
| AI edit | 2/4 | 10% |
| crop | **8/23** | 57.5% |
| multiple | 0/1 | 2.5% |

Every resize is found. Two thirds of crops are missed. That result has now held
at 10, 25 and 40 cases without changing shape.

**The corpus mix drives the headline number.** 57.5% of these cases are crops,
so aggregate recall is substantially a property of the dataset rather than of
the system — if the mix were reversed the same code would score near 85%. Any
recall figure from this corpus has to be read with the mix beside it
([`dataset.md`](dataset.md), bias 9).

The mechanism is aspect ratio. A global perceptual hash describes the whole
frame, so a resize — which keeps the frame and changes only its scale — barely
moves the hash, while a crop changes *what the frame contains* and moves it
completely. In the first ten cases, 8 of 10 reused copies had a different
aspect ratio from their original; those are reframings, not resizes.

The found cases score PDQ 6 to 34. The missed ones score 102 to 124, which is
where unrelated images sit. There is no threshold between those two groups to
find.

Seven of the twenty-two are recovered at `candidate` strength rather than
`strong`, through pHash or a single-segment match — real but weaker evidence,
and the tier says so.

## recall@k: the system is binary

| k | recall |
| --- | --- |
| 1 | 22/40 (55%) |
| 3 | 22/40 (55%) |
| 5 | 22/40 (55%) |

**Recall does not improve with k at all.** When the correct original is found it
ranks first; when it is missed it is not in the list anywhere. There is no
middle ground where the right answer sits at rank 3 waiting to be noticed.

That is worth knowing for two reasons. It means the headline recall figure is
not hiding near-misses that a longer candidate list would rescue — 55% is the
real number, not an artefact of only counting rank 1. And it tells the panel
what to show: a long candidate list adds nothing here, because the candidates
below the top result are never the answer.

## Earliest-date accuracy

Recall asks *"did we find the right case?"* This asks *"was the date we
reported actually the earliest?"* — which is the claim the panel puts in front
of a user, and a different question.

| tier | answered | date exact | accuracy |
| --- | --- | --- | --- |
| `strong` | 15 | 15 | 100% |
| `candidate` | 7 | 7 | 100% |
| all | 22 | 22 | **100%** |

18 of 40 queries returned `no_evidence` and are not counted here — there is no
date to be right or wrong about.

**Read this as a corollary, not as independent evidence.** With zero false
positives, every answered query matched the correct case, and the correct case
carries the correct date by construction. The metric is near-tautological on a
clean run. It is still worth having: it is the check that would catch a date
being mangled somewhere in the pipeline, and on any run with a false positive
it drops immediately — a wrong case means a wrong date, which is exactly the
user-facing harm.

## Thresholds, and why they are what they are

| Hash | Threshold | Unrelated floor | Margin |
| --- | --- | --- | --- |
| PDQ | ≤ 31, under all 8 orientations | 94 | 63 — safe |
| pHash | ≤ 16, suppressed when a strong match exists | 16 on transformed queries | 0 — see below |
| crop-resistant | 3+ segments within 16, **or** 2 segments within 8 | — | — |

Every one of these was changed after measurement, not chosen up front, and
**two of them had to be changed again when the dataset grew from 10 cases to
25.** That is the single most transferable lesson here: a bigger index means
more chances to collide, so a threshold is only valid for the corpus it was
derived on.

- **pHash has now false-positived at exactly its own threshold three times:**
  at 20, then at 18, then at 18 again on the 40-case set, where it produced 5
  false positives across 800 variants. Dropped to **16** on 6 December. The
  measured noise floor for *transformed* queries is pHash 16, so 18 had been
  sitting inside the noise: the originals-vs-originals floor of 22 had been
  flattering it. See [the pHash decision](#the-phash-threshold-and-what-it-cost).
- **crop-resistant required 1 matched segment and produced a false positive.**
  Raised to 2 within distance 16, which was clean at 10 cases — and produced
  **8 false positives at 25 cases, 7 of them at `strong`.** Replaced with the
  tiered rule below, which then held at 40 cases with **zero** false positives
  from segment matching. See below.
- **PDQ was compared in one orientation only**, which made it blind to
  mirroring. Now compared under all 8 dihedral orientations. See
  [Part 2](#mirroring-was-a-blind-spot).

### The crop-resistant rule: count traded against distance

The 8 false positives at 25 cases all shared a signature: **exactly 2 matched
segments at a distance of exactly 16**, the threshold. The genuine matches sat
elsewhere:

| | segments | distance |
| --- | --- | --- |
| case_07 (genuine) | 3 | 16 |
| case_23 (genuine) | 2 | 4 |
| all 8 false positives | 2 | 16 |

No single pair of numbers separates those. A tier does:

```
3+ segments  →  distance up to 16
2  segments  →  distance up to 8
```

One loosely matching segment pair is a coincidence; three agreeing segments, or
two very close ones, are not. This keeps both genuine matches and removes all
eight false positives — **7 of which were at `strong` tier**, the worst kind,
because the panel would have stated a false provenance confidently.

### The suppression rule

**A candidate-tier match is reported only when nothing matched strongly.**

A candidate is a weak lead. When a strong match is already in hand, the weak
leads are noise. When nothing strong exists, a candidate is all we have, so it
stands. This does not hide genuine duplicates: a second appearance of the same
image scores strong, not candidate.

### The pHash threshold, and what it cost

At 40 cases, pHash ≤ 18 produced **5 false positives** across the 800 variants,
at distances of 16, 18, 18, 18 and 18. Sweeping the threshold over all 800:

| threshold | correct pairs within | wrong pairs within |
| --- | --- | --- |
| 14 | 479 | **0** |
| 15 | 479 | **0** |
| 16 | 492 | 1 |
| 18 | 509 | 12 |

And over the 40 real pairs, counting only the cases where pHash is the *only*
measure that finds them: their distances are 6, 6, 10, 12, 14, 16, 16, 18.

So the choice was narrow and the cost is exactly countable:

| threshold | real recall | synthetic false positives |
| --- | --- | --- |
| 18 | 23/40 | 5 |
| **16** | **22/40** | **1** |
| 15 | 20/40 | 0 |

**16 is the choice.** It removes four of the five false positives and costs one
real case (case_29, at pHash 18). Going to 15 removes the last one and costs two
*more* real cases, which is a worse trade.

### Why a `candidate` false positive is not harmless

An earlier draft of this document argued that candidate-tier false positives are
acceptable because the tier says the evidence is weak. **That reasoning was
wrong, and the suppression rule is why.**

Candidates are only reported when nothing matched strongly. So when a candidate
false positive fires, it is not a secondary entry in a list the user can weigh
against a better one — it is *the* earliest appearance the panel displays. A
wrong provenance stated as the headline answer, with "candidate" next to it, is
still a wrong provenance stated as the headline answer.

That is the failure the whole design exists to prevent, so the threshold moved.
The one survivor is documented above and sits at exactly 16.

## A methodological trap worth recording

Comparing **originals against other originals** reports **0 false positives**
and is misleading. All the originals are visually unrelated, so of course they
do not collide.

The real test is querying the **reused** images against the index. Transformation
pushes a hash toward the noise floor, and that is exactly where false positives
appear. That test found 2 false positives the first run, at thresholds the
original-vs-original test had declared safe.

`tools/evaluate_hashing.py` now does both, and reports the query-side test first.

A second version of the same trap: the originals-vs-originals baseline was
still comparing PDQ in **one** orientation after the probe had moved to
comparing **eight**. A minimum over 8 hashes is 8 chances to collide, so the
test was measuring something the code no longer did. Fixed; the floor turned
out to be unchanged, so orientation-invariance costs nothing in safety here.
The general lesson is that the evaluation has to change whenever the scoring
does.

---

# Part 2 — synthetic transformations (800 variants)

Generated by `tools/generate_transformations.py` (#10, #11): 20 variants of
each of the 40 originals, each isolating one transformation.

## Results

| variant | found | strong | candidate | median PDQ |
| --- | --- | --- | --- | --- |
| unchanged (q95 re-save) | 40/40 | 40 | 0 | 0 |
| re-encode q90 / q70 / q50 | 120/120 | 120 | 0 | 0 |
| resize 50% / 25% | 80/80 | 80 | 0 | 6–12 |
| screenshot (90% + q75) | 40/40 | 40 | 0 | 4 |
| logo watermark | 40/40 | 40 | 0 | 18 |
| text overlay — caption bar | 40/40 | 36 | 4 | 36 |
| text overlay — meme | 40/40 | 15 | 25 | 48 |
| **mirror (horizontal flip)** | **40/40** | 40 | 0 | 4 |
| crop 5% | 40/40 | 12 | 28 | 44 |
| crop 10% | 40/40 | 8 | 32 | 82 |
| crop 20% | 16/40 | 6 | 10 | 116 |
| crop 30% | 7/40 | 6 | 1 | 116 |
| crop 40% | 3/40 | 3 | 0 | 118 |
| off-centre crop, top 67% | 13/40 | 13 | 0 | 118 |
| off-centre crop, right 67% | 13/40 | 13 | 0 | 116 |
| off-centre crop, left 67% | 11/40 | 11 | 0 | 118 |
| off-centre crop, bottom 67% | 10/40 | 10 | 0 | 116 |
| **total** | **593/800 (74%)** | | | |

**0 false positives at `strong` tier in 32,000 non-matching comparisons**, and
one at `candidate` (see above).

Compression, resizing, screenshots, watermarks, text overlays and mirroring are
effectively solved. The large-text-on-image case André Paul asked about
survives at 40/40, which is worth saying to him directly.

**The break-point is the crop curve, and at 40 cases it is sharper than before.**
Full recall at 5% and 10%, then **16/40 at 20%**, 7/40 at 30%, 3/40 at 40%. The
collapse now happens between 10% and 20% rather than after 20%. The few that
still match at 30–40% do so through crop-resistant segment hashing, not PDQ.

Note how the strong/candidate split moves across that curve: at 5–10% crops
most hits are `candidate`, meaning pHash is doing the work and PDQ has already
failed. By 20% even pHash is gone. The tier is an honest early-warning signal
that the evidence is thinning.

**The off-centre crops are the honest ones.** Keeping 67% of the image from one
side changes the aspect ratio — 0.67× for left/right, 1.49× for top/bottom —
which is what real reframing does. They score **10–13 of 40 (25–33%)**, far below
the centred crops at the same severity, and close to the **8/23 (35%)** that
hashing recovers from real crops. The synthetic set now brackets reality instead
of flattering it, which is exactly what it was changed for.

Every one of them is recovered at `strong`, never `candidate` — when a heavily
reframed crop is found at all, it is found by crop-resistant segment matching
rather than by a global hash scraping past a threshold.

## Mirroring was a blind spot

Plain PDQ scored **124 to 132** on the mirrored variants — indistinguishable
from unrelated images — and recovered **1 of 10**. The probe was calling
`pdqhash.compute`, which has no orientation invariance.

`pdqhash.compute_dihedral` returns the hash under all 8 orientations of the
square symmetry group, at essentially the same cost (3.5 ms against 3.2 ms,
because the transform is applied to the DCT coefficients rather than by
re-hashing rotated images). Comparing against all 8 recovers **every mirrored
variant** — 10 of 10 then, 25 of 25 on the full set, at a median distance of 6.

The matched orientation is now reported, because *"this is the original,
mirrored"* is different evidence from *"this is the original"* — a mirrored
copy is not pixel-identical, and saying so explains the difference to a reader
instead of leaving it looking like an error.

Slot order was verified against explicitly transformed images rather than
assumed, and the labels describe how the **query** differs from the indexed
original, which is the inverse of the transform each slot represents.

An orientation is reported **only when PDQ is the measure that matched**. On a
crop-resistant or pHash match the PDQ distance is 114 or more, and the argmin
over its 8 orientations is noise; reporting "rotated 270" there would be
inventing evidence.

Without the mirror variant in this set, this would have reached Workshop 3
undetected.

## Reporting the deciding measure

A crop-resistant match can sit at PDQ 118 while its segment distance is 6.
Showing 118 beside "strong match" reads like a bug, because the numbers are on
different scales and only one of them decided anything.

Each appearance now carries `method` — `pdq`, `crop_segments` or `phash` — and
the `distance` belonging to that measure. The contract change is additive and
documented in [`api.md`](api.md).

---

# Ablation — what each probe and measure contributes

## Across probes

| probe | cases recovered |
| --- | --- |
| `c2pa` only | **0/40** |
| `phash` only | 22/40 |
| both | 22/40 |

**Not one of the 80 images in this corpus — originals and reused copies alike —
carries a C2PA manifest.**

That is the premise of the project measured rather than asserted. Platforms
strip Content Credentials on upload, so provenance metadata is unavailable
exactly where it would be most useful. It answers "why not just use C2PA?"
with a number instead of an argument, and it is the single most quotable line
in this document for Workshop 2.

The probe stays in the pipeline for two reasons. When a manifest *is* present
it is the only probe that can establish **attested context** rather than mere
appearance — see [`terminology.md`](terminology.md) — and its absence is itself
a finding worth reporting. But hashing carries the load, and whatever replaces
hashing carries the project.

## Inside the hash probe

With `c2pa` contributing nothing, the ablation that carries information is
which measure actually did the work:

| measure | cases | tier it reports |
| --- | --- | --- |
| PDQ | 10/22 | `strong` |
| crop-resistant segments | 5/22 | `strong` |
| pHash | 7/22 | `candidate` |

**No measure is redundant.** Dropping any one costs between a quarter and a
half of all recall:

- **PDQ** is the backbone — exact, fast, and the only one with a comfortable
  safety margin (63 to the noise floor).
- **Crop-resistant segments** earn their cost: 5 of 22 recoveries come from
  nowhere else, and they are the only thing that recovers any heavy crop.
- **pHash** contributes 7 of 22 — just under a third — which settles an open
  question. It is the noisiest measure we have, it has false-positived at its
  own threshold three times, and dropping it was tempting at each one. The
  ablation says removing it costs **32% of recall**. It stays, tightened to 16
  and confined to `candidate` tier, which is the honest place for a measure that
  is this useful and this noisy.

---

# Why the two numbers disagree

**55% on real reuse, 74% on synthetic transformations.** Both are correct. They
measure different things, and the difference is itself a finding.

A generated variant applies **one** transformation to an image, in a
controlled way. Real reuse applies **whatever a person did** — often a heavy,
off-centre crop, sometimes several changes at once, sometimes a re-edit.

The comparison that shows it:

| | synthetic centred 20% crop | synthetic off-centre crop | real crops |
| --- | --- | --- | --- |
| recall | 16/40 (40%) | 10–13/40 (25–33%) | **8/23 (35%)** |

Real cropping behaves like the **off-centre** variants, not the centred ones.
That is exactly why the off-centre crops were added, and it worked: the
synthetic set now brackets reality instead of flattering it.

So:

- **Use the synthetic curve to locate break-points.** That is what it is for,
  and it does it well — it is how we know the limit is near a 20% crop.
- **Do not quote 74% as expected real-world recall.** On real reuse this corpus
  gives 55%.
- **Report both, with this explanation.** A single number would be either
  pessimistic or misleading depending on which was picked.

Real crops (35%) now sit **inside** the off-centre synthetic band (25–33%)
rather than far below the centred one. The synthetic set has become a usable
predictor, which it was not two versions ago.

Earlier drafts quoted 40% / 89% (10 cases, 150 variants) and 52% / 75% (25
cases, 500 variants). The numbers moved every time, and **not only because the
corpus grew**: real recall rose as more resizes came in, synthetic recall fell
as the off-centre crops arrived, and the last move came from tightening a
threshold. A benchmark number is a property of the benchmark as much as of the
system, which is the argument for reporting what is in it rather than just the
score.

---

# What this means for the project

**Hashing solves the easy half of the problem, and solves it completely.**
Compression, resizing, screenshots, watermarks, text overlays and mirroring are
all at 40/40. It is fast, needs no API key and no network, and it is exact when
it fires. It is the right first probe.

**It cannot carry the demo on its own.** Eighteen of forty real cases return
`no_evidence`, and real-world reuse in this corpus is dominated by heavy,
off-centre cropping — 23 of the 40 cases are crops, and 15 of those are missed.

**Thresholds are a property of the corpus, not of the algorithm.** This is the
most transferable thing we learned, and we learned it three times:

| corpus | what broke |
| --- | --- |
| 10 → 25 cases | crop-resistant rule: 0 false positives → 8, seven at `strong` |
| 25 → 40 cases | pHash: 1 false positive → 5 |
| throughout | pHash false-positived at exactly its own threshold at 20, 18 and 18 |

Each time the failure appeared **at the threshold**, not far from it, and each
time the originals-vs-originals noise floor said everything was fine while the
transformed-query floor said otherwise. The tiered crop rule, by contrast, held
when the corpus grew — a rule that trades two quantities off against each other
generalised where a flat cut did not.

This belongs in the report. It is obvious in hindsight and expensive to discover
late, and an evaluation that never breaks when you grow the dataset is an
evaluation that is not testing anything.

**This is the empirical case for the multi-probe architecture.** Workshop 1
argued "no single method is enough, and each is strong where another is blind."
That was a claim from the literature. It is now a measurement on our own data,
and the blind spot has a measured shape: crops past 20%.

**It raises the stakes on reverse image search.** Search engines handle crops
because they match *local features*, not a global frame descriptor. That makes
the probe we have no API access to the one that covers our largest failure
class — which is worth saying plainly to André Paul rather than discovering in
February.

## Next technical step

For the cropped cases, the mechanisms that can work are the ones that compare
*parts* of images rather than whole frames.

**Local feature matching, measured.** ORB keypoints with a ratio test and RANSAC
geometric verification, run as an experiment (not committed) on the **first 10
real pairs** — so these figures are against hashing's 4/10 on that same subset,
not against the 22/40 above. Worth re-running on all 40 before anyone acts on
it:

| | hashing | ORB + RANSAC |
| --- | --- | --- |
| real pairs recovered | 4/10 | **9/10** |
| real crops recovered | 1/5 | **5/5** |
| AI edits recovered | 1/2 | **2/2** |
| false positives in 90 | 0 | 0 |
| cost per query, 10 entries | ~30 ms | ~1,000 ms |

Correct pairs scored 40 to 1,739 inliers; unrelated pairs topped out at 29.
The only failure is case_10, the one with stacked transformations. Coincidental
descriptor matches do not agree on a shared homography, which is what makes the
precision hold.

The cost is linear in index size — about 2.5 s at 25 cases, 10 s at 100 — so it
works at our corpus size and does not scale to a real index. That is itself
worth stating in the report: it explains why reverse image search is a hosted
service rather than something anyone rebuilds.

**Embedding retrieval — CLIP, DINOv2 — is the option to avoid here.** It is
robust to crop and recomposition, but it matches on *semantic* similarity: two
different photographs of the same protest score as highly similar. That would
return a confident wrong original, which is precisely the failure mode of
"Similarity over Factuality" (WACV 2025) and precisely what
[`terminology.md`](terminology.md) exists to prevent.

Neither is in the Workshop 2 scope, and the plan puts reverse image search in
week 4 as a manual subset of ~15 cases. Recorded here so the choice is made
deliberately rather than by default.
