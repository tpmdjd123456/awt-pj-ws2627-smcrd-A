# Data statement: the evaluation dataset

Written against 40 cases / 24 events (`data/dataset.csv`).

## 1. What this dataset is

40 cases of *false-context reuse*: a real image, shot earlier, is posted again with a claim that attaches it to a different time, place, event or person. Each case is one reused image, the earliest copy we could find, and a fact-check that establishes what the image actually shows. The dataset exists to test whether a system can find the earliest known appearance of an image, and what context can be attested for it (`docs/terminology.md`).

It is deliberately cross-event (`docs/scope.md`): 24 events, six of them with three or more cases. It is a test set for a retrieval pipeline, not a sample of misinformation in general.

## 2. How cases were found

**Starting point.** We started from published fact-checks that debunk a miscontextualised image, not from the images themselves. A fact-check gives the claim, usually a link to the post, the true origin (or earliest appearance) and an outlet to cite. It supplies the ground truth (which copy came first), which is the bottleneck for this kind of evaluation (`docs/scope.md`).

**Outlets.** The 15 outlets in `factcheck_outlet`: PolitiFact, Lead Stories, AFP (Fact Check), Full Fact, Africa Check, Dubawa, Reuters, Correctiv, NewsMeter, RFA Asia Fact Check Lab, Euronews (The Cube), FactCheck.org, The Quint, USA Today and VERA Files.

**Search strategy.**

What we need is a post that reuses a real image in a false context, with a source that names the real context. So we search fact-check archives for that pattern, then screen each candidate against the inclusion criteria before building a row.

1. **Search fact-check archives by pattern.** Use the phrasings fact-checkers use for this kind of reuse, for example "photo shows X, not Y", "old photo shared as", "image is from XXXX, not", "falsely linked to", and "misattributed". Search by event as well as by phrasing: a major news event produces many reuses at once, and all of them are candidates.
2. **Screen the fact-check first.** Keep it only if it states the real source or date of the image, ideally with a link, an agency caption or a quote from the photographer. Discard it if the original image is manipulated or fabricated (edits made by the person who reused it are fine), the claim is about a video, or the fact-check gives no provenance.
3. **Find the reused post.** It can be on social platforms such as X, Instagram, or Facebook. The fact-check usually links it, often as an archived copy. If the post and its archive are gone, drop the case. If only the archived link remains, we use that.
4. **Find the earliest copy we can attribute.** Look for an agency page (Getty, Alamy, AFP, EPA), a news article, an original social post, or a date decoded from the post ID. It must be earlier than the reused post and show the same photo. The earliest copy is usually mentioned in the fact-check, however, sometimes, we were able to retrieve an earlier copy which is then used as the earliest appearance.
5. **Add the case information to dataset.** Fill the row in schema order, keeping `earliest_*` (what we found) and `attested_*` (what the fact-check or publisher caption says) separate. Check that the dates are in order, all URLs are valid, and consistent event string is used for the same event.
6. **Download the images.** Download the earliest copy, the reused media and a screenshot of the post. The `transformation_observed` labels were assigned by looking at the original and reused images side by side.
7. **Run the reverse search.** Put the reused image through TinEye, Google Lens and Yandex, and record what each returns. This also tells us whether the case is `resolvable`.
8. **Balance the set.** Keep track of the number of cases per event, reuse type, platform and `resolvable` value, and prefer candidates that fill gaps. Several cases per event allow per-event reporting.

- The cases were found with Claude's (Anthropic's AI assistant) help. It was used to search the fact-check archives, read the fact-checks, and retrieve the required information. We then reviewed all the information, going through the fact-checks, downloaded the media, ran the three reverse-search engines, and checked and corrected the rows for all 40 cases.

**What did not work.**

- **Reverse-search engines disagree and miss things.** For the Grande Prairie convoy photo (case_29), TinEye found nothing earlier than 2019, but the Reuters fact-check traces it to a Dec 2018 tweet. The engines miss tweets, so we used the fact-check's lead and the tweet's ID to date it.
- **The first engine hit is not always the earliest.** In case_21, TinEye returned Eric Trump's tweet and PolitiFact traces the photo only to it, but FactCheck.org showed Dan Scavino's earlier tweet, so `earliest_*` was corrected.
- **Originals and posts disappear.** The EPA page in case_07 is dead (an archive snapshot is used). The reused posts in case_04 and case_25 were removed. Ten reused URLs are archive links in total (see Section 8).
- **Fact-checks sometimes cite a different copy than the one we use.** For example, the fact-check for case_37 cites a different Getty frame of the same line-up. That is why `earliest_*` can be a different image than the one the fact-check cites.
- **Video.** Many good cases were video. We dropped them (see Section 4).

## 3. Inclusion criteria

A row is a case only if all of these hold. `tools/check_dataset.py` enforces the formal ones (required fields are filled, dates are valid and in order, all image files are present).

1. **Still image.** One image per case.
2. **The original is authentic.** The photo is real and attributable; the lie is in the context. The reused file may itself be edited, cropped or composited (see `transformation_observed`). 
3. **There is a reuse.** The same media appeared earlier with its true context and later with a false one, in a public post on a social media platform, with a working URL or an archive link.
4. **A fact-check establishes provenance** (original source and date, or a statement from the photographer or agency). `earliest_*` must be consistent with it: same photo, same date, and earlier than `reused_date`.
5. **We can keep the media.** The earliest copy, the reused image and a screenshot of the post can be downloaded and stored.
6. **A classifiable false context:** at least one `reuse_type` applies.
7. **Dates in order:** `earliest_date` before `reused_date`; `factcheck_date` on or after `reused_date`.
8. **The event string is consistent** across cases of the same event, so results can be reported per event.

## 4. Exclusion criteria

| Rejected | Why |
| --- | --- |
| Fabricated or AI-generated images with no real original | The ground truth is "authentic media, false context". Fabrication is a different task, and there is nothing to retrieve. |
| No attributable original | If no source can be named and dated, there is no answer key. The fact-check says "old photo" but gives no source, date or copy. |
| Fact-check gives no usable provenance | We can not set `attested_*`.|
| Original exists but can not be dated credibly | Noted in `notes`, not used as `earliest_*`. |
| Video | The pipeline matches images only. Video in the same fact-check was left out (for example case_06). |
| Post behind a login or in a private group | We cannot download, screenshot or share it. |
| No recoverable post URL | Fact-checks that describe a viral photo without linking the post (for example some Africa Check and allAfrica pieces) were skipped. |

## 5. What a row means

One row per case, 32 columns. All dates are ISO (`YYYY-MM-DD`), in UTC.

**Case and event**

| Column | Meaning |
| --- | --- |
| `case_id` | `case_NN`, unique. Also the folder name under `data/media/` and `data/transformed/`. |
| `event` | `YYYY Month[–Month], description`. Identical string for every case of the same event. |
| `media_type` | `image` for all 40 rows. |

**The reused post**

| Column | Meaning |
| --- | --- |
| `reused_url` | URL of the post (archive links used when the original post is unavailable). |
| `reused_date` | Publication date of that post. |
| `reused_language` | Language of the post itself. |
| `reused_account` | Account or page that posted it. |
| `reused_caption` | The post's text, translated to English with DeepL where the post is not in English. |
| `reused_claim` | The false claim the post makes, in one sentence. |
| `platform` | X, Instagram, Facebook |
| `embedded_date` | A date visible inside the image. Empty in all 40 rows since none of the reused images contained any. |

**Earliest known appearance** (a retrieval result: a date and a source we found; it says nothing about whether the attached claim is true)

| Column | Meaning |
| --- | --- |
| `earliest_url` | Page of the earliest copy of this photo we can attribute. |
| `earliest_date` | Its publication date (the listing date for stock and agency pages). |
| `earliest_language` | Language of the caption and text of the page, not of the site interface (for example, Getty `.de` pages have a German interface but English captions, so they count as English). |
| `earliest_source` | Outlet, agency or account, with the photo credit where there is one. |
| `earliest_caption` | The caption on that page, verbatim where the page is in English, otherwise translated to English with DeepL (empty if the page has none). |

**Attested context** (what the image actually shows; allowed sources are a fact-check, a valid C2PA manifest, or the earliest credible publisher's own caption; never inferred from the earliest hit)

| Column | Meaning |
| --- | --- |
| `attested_description` | What the image shows. |
| `attested_date` | When it was taken. Empty if the source or fact-check gives none (case_21, case_23, case_39). |
| `attested_location` | Where it was taken. |
| `attested_source_type` | `factcheck`, `c2pa_manifest` or `publisher_caption`. No row uses `c2pa_manifest`. |

**Fact-check**

| Column | Meaning |
| --- | --- |
| `factcheck_url` | Link to the fact-check article we rely on. |
| `factcheck_date` | The date the fact-check was published. If the page was updated, original publication date was used. |
| `factcheck_language` | Language of the fact-check article. |
| `factcheck_outlet` | The name of the outlet that published it. |

**Reuse and transformation**

| Column | Meaning |
| --- | --- |
| `reuse_type` | Main false-context mechanism: `temporal_shift`, `geographic_shift`, `event_swap`, `actor_misattribution` or `scale_inflation`. |
| `reuse_type_secondary` | Second mechanism, if any (empty in 11 rows). A third one, where it applies, is in `notes`. |
| `transformation_observed` | How the reused file differs from the original file, judged by looking at the pair: `crop`, `resize`, `ai_edit` (content altered or composited), `multiple`. The schema also has `none`, `re_encode`, `mirror`, `screenshot`, `text_overlay` and `logo`; none is observed here. Crop versus resize is decided by aspect ratio and framing. |

**Files and retrieval**

| Column | Meaning |
| --- | --- |
| `local_path_original` | The earliest copy as saved. Agency and stock previews may be watermarked. |
| `local_path_reused` | The reused image as it circulated. |
| `local_path_reused_post` | Screenshot of the reused post. |
| `resolvable` | Result of reverse-searching `reused.jpg` in TinEye, Google Lens and Yandex. `yes`: at least one engine returns the original directly. `hard`: only later copies or fact-checks come back. `no`: nothing useful. No row is `no`. |
| `notes` | Per-engine results, extra reuse types, and caveats about the row. |

**Why `earliest_*` and `attested_*` are separate.** They are two outputs that are never derived from each other, and they can differ:

- The earliest copy we find can be a later republication. In case_25 the earliest copy is a Getty listing dated 2009, but the photo is from 1969.
- The true date may not exist online. In case_21 the earliest tweet is dated, but no source dates the rally itself, so `attested_date` stays empty.
- Merging them would reward a system for finding a page, not for recovering the context, and a wrong earliest hit would turn into a confident wrong context.

**Limitation.** What we have is the earliest copy we can attribute, not necessarily the earliest one that exists.

## 6. The dataset at a glance

Counts are for 40 cases; `docs/dataset_stats.md` has the full per-event table (generated by `tools/event_table.py`).

- **Events:** 24. Six events have 3 or more cases (20 cases), two have 2 (4 cases), sixteen have one.
- **Events with 3 or more cases** (enough to read per event; the rest are descriptive only):
  - 2022 February, Russian invasion of Ukraine (4)
  - 2026 March–July, US-Israel war on Iran (4)
  - 2022 January–February, Canada "Freedom Convoy" protests (3)
  - 2026 July, FIFA World Cup (3)
  - 2026 March–September, Strait of Hormuz shipping attacks (3)
  - 2026 September–October, French student protests (3)
- **Transformations:** crop 23, resize 12, ai_edit 4, multiple 1.
- **Platforms:** X 23, Facebook 10, Instagram 7.
- **Primary reuse type:** event_swap 19, temporal_shift 12, geographic_shift 4, actor_misattribution 3, scale_inflation 2.
- **resolvable:** yes 24, hard 16, no 0.
- **Attested source:** publisher_caption 24, factcheck 16.
- **Fact-check outlets:** PolitiFact 10, Lead Stories 8, AFP (two labels) 6, then 16 other cases across 12 outlets.
- **Reused-post year:** 2026: 17, 2022: 11, 2024: 7, 2023: 4, 2020: 1.

## 7. Known biases and limitations

These affect how far results can be generalised.

1. **Only fact-checked reuse.** Every case is a claim that a fact-checker chose to examine: viral, political or newsworthy. In 39 of 40 cases the fact-check came within 10 days of the post, the other took 39. Misleading posts nobody checked, and slow or local reuse, are absent.
2. **Language.** English-language fact-checks dominate: 38 of 40 are in English (one German, one Portuguese). The reused post is in English in 33 of 40 cases (otherwise Chinese, Portuguese, Indonesian, Turkish, Hindi or Spanish) and the earliest copy's page in 36 of 40 (otherwise French, Ukrainian or Arabic). Where the page is not in English, the caption was translated to English with DeepL (AI translation): `reused_caption` in 7 rows and `earliest_caption` in 4, so those captions are not the original wording. PolitiFact and Lead Stories, both US outlets, account for 18 of 40 cases.
3. **Geography and recency.** Ukraine, US politics and Middle East wars are strongest, because those events have the most fact-checks. By event location, only 7 cases fall outside Europe, North America and the Middle East (Africa 05, 17, 19; India 06; China 13; Australia 24, 25). 28 of 40 reused posts are from 2022 or 2026 and none is earlier than 2020, so retrieval on older or sparsely indexed material is not measured.
4. **Heavy coverage is over-represented.** Heavily covered events are easier to verify, so they were picked. Six events supply 20 of 40 cases; 16 events have one case each. Quiet events with no fact-check are missing by design.
5. **Findable originals only.** A case needs a downloadable original, so no row is `resolvable = no`: recall here is recall *given that an original exists and can be found*. About half of the originals (at least 20 of 40) are agency or stock photos (Getty, Alamy, AP, Reuters, EPA, AFP, Picture Alliance), which are better indexed than amateur or social-only originals. Deleted originals and removed posts are under-represented.
6. **Attested context is always present.** All 40 rows have an attested description: 24 from a publisher caption, 16 from a fact-check, none from C2PA, none empty. The "unknown" outcome of `docs/terminology.md` (earliest appearance with no attested context) is never the correct answer in this dataset. In the publisher-caption rows the attested context and the earliest appearance usually come from the same page, so the two outputs are not independent there.
7. **Search-tool bias.** `resolvable` depends on what TinEye, Google Lens and Yandex index today. The searches were run between 9 November and 5 December 2026. A different engine, or the same ones at a different date, could change the labels.
8. **Images only.** No video, audio or text-only claims.
9. **Skewed transformations.** 57.5% of cases are crops and 30% resizes; `ai_edit` (4) and `multiple` (1) are too few to report separately. Hash-based retrieval handles resizes much better than crops, so any system's aggregate recall on this dataset depends heavily on that mix and is not a property of the system alone.
10. **Small corpus.** 40 cases, 24 events. At 3 to 4 cases per event, recall moves in steps of 25 to 33 points, so per-event results are descriptive and should be reported as k/n.

## 8. Handling

- **Copyright.** The original images are agency and publisher photographs (Getty, AP, Alamy, Reuters and others); several are watermarked previews. They are kept for research evaluation and are not for redistribution.
- **Sensitive content.** case_13 (hospital patients) and case_17 (partly under-dressed protesters) are marked sensitive in `notes`. Keep the dataset private to the project.
- **Deleted and archived posts.** Ten reused URLs are archive links (case_04, 10, 12, 14, 15, 20, 25, 26, 27, 28), and the original posts may be deleted. The `reused_post` screenshot is the record.