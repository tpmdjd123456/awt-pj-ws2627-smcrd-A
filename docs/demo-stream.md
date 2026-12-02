# Demo stream

## Where it lives
- Instance: https://mastodon.social (decided 2026-12-02: we stay here for now)
- Account: @johndoenut26 — display name "SMCRD Research Demo", automated account,
  all posts unlisted, each behind a content warning marking it as a research demo
- Token: application "smcrd-seeder" (scopes write:statuses, write:media),
  held by entire team, stored in the preference section of mastodon profile. Never committed.
- Seeding: `python tools/seed_mastodon.py data/dataset.csv --weeks <n>`
  (new cases: `--only case_XX,case_YY`)

## Supported instances
Only mastodon.social: it is the only Mastodon URL in manifest.json `matches` and
`SUPPORTED_SITES`. `extractMastodon` relies on the standard Mastodon web app, so another
instance only needs its URL added in both places.

## Instance rules (checked 2026-12-02)
mastodon.social's server rules forbid:
- rule 2: xenophobia (some reused captions, e.g. case_03, blame migrants)
- rule 5: widely known false or misleading information
- rule 6: content by others without credit to its author or source

Our posts conflict with all three by design. Mitigation: content warning, unlisted
visibility, automated-account flag, research bio. This lowers the chance of reports,
but does not make the posts compliant.

## Decision and risk
We stay on mastodon.social because the account works and has not been flagged.
Risk: a suspension would take the demo down. Mitigation: the feed is fully reproducible —
`data/dataset.csv` + `data/media/` + `tools/seed_mastodon.py` recreate it on any instance.

## Fallback
A self-hosted Mastodon instance (e.g. on a FOKUS server, or Docker). It removes the ban
risk and lets a grader recreate the stream. To be decided if the account is reported
or before Workshop 3, whichever comes first.