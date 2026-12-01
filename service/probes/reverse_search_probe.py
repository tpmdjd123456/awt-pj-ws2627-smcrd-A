"""Reverse image search — REPLAYED, not live.

We have no reverse image search API. André Paul's suggested workaround is to
do a subset by hand, capture what the engines returned, and replay it through
the pipeline. That is what this is.

**Nothing here performs a search.** It looks up results a human recorded
earlier, in data/reverse_search/results.csv, and returns them in the same
shape as the other probes. Every appearance it produces is marked
`replayed=True`, and the panel is expected to say so on screen.

That labelling is not a formality. A mock that looks live would make the demo
claim a capability the project does not have, which is worse than having no
mock at all — the whole point of the confidence tiers is that the user can
tell what the evidence is.

Lookup is by sha256 of the queried bytes, which is exact. There is a
perceptual fallback, because the demo path re-encodes: the extension captures
an image from the stream, and Mastodon's copy is not byte-identical to the
file we searched with. A PDQ distance of 0-8 against a captured query image
means "the same picture, re-encoded", so the recorded results still apply.
That fallback is a replay mechanism, not evidence; it never changes what the
recorded result says.

CLI:
    python -m service.probes.reverse_search_probe <image>
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

from PIL import Image

from service.probes.phash_probe import _pdq_bits, _pdq_from_hex, _pdq_hex, pdq_distance

PROBE_NAME = "reverse_search"

RESULTS_PATH = Path("data/reverse_search/results.csv")

# "Same picture, re-encoded" — not "similar picture". Re-encoding moves PDQ by
# a handful of bits; unrelated images sit above 90 on this corpus.
REPLAY_PDQ_MAX = 8

TRUTHY = {"yes", "y", "true", "1"}


def load_results(path: str | Path = RESULTS_PATH) -> list[dict[str, Any]] | None:
    """The captured searches, or None if nobody has run them yet."""
    path = Path(path)
    if not path.is_file():
        return None
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _query_pdq(data: bytes) -> str:
    with Image.open(io.BytesIO(data)) as img:
        bits, _ = _pdq_bits(img)
    return _pdq_hex(bits)


def _rows_for(data: bytes, rows: list[dict[str, Any]]) -> tuple[list[dict], str | None]:
    """Captured rows for this image. Returns (rows, how it was matched)."""
    import hashlib

    digest = hashlib.sha256(data).hexdigest()
    exact = [r for r in rows if (r.get("query_sha256") or "").strip() == digest]
    if exact:
        return exact, "sha256"

    # Re-encoded copy of something we searched. Compare against the files named
    # in the worksheet rather than storing a second hash.
    q = _pdq_from_hex(_query_pdq(data))
    best, best_dist = None, None
    for case_id in {r["case_id"] for r in rows}:
        row = next(r for r in rows if r["case_id"] == case_id)
        qf = Path(row.get("query_file") or "")
        if not qf.is_file():
            continue
        with Image.open(qf) as img:
            bits, _ = _pdq_bits(img)
        d = pdq_distance(q, bits)
        if best_dist is None or d < best_dist:
            best, best_dist = case_id, d
    if best is not None and best_dist <= REPLAY_PDQ_MAX:
        return [r for r in rows if r["case_id"] == best], f"pdq={best_dist}"
    return [], None


def search(data: bytes, rows: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Replayed appearances for this image, earliest first.

    Raises FileNotFoundError when no captured results exist, so the service
    reports the probe as failed rather than as "searched and found nothing".
    Those are different claims and the panel has to be able to tell them apart.
    """
    rows = rows if rows is not None else load_results()
    if rows is None:
        raise FileNotFoundError(RESULTS_PATH)

    matched, how = _rows_for(data, rows)
    if not matched:
        # Nothing was captured for THIS image. That is "we did not search", not
        # "we searched and found nothing" — the subset is 16 of 25 cases, so
        # most media reaching the service was never searched at all. Reporting
        # it as a probe that ran would turn a gap in our coverage into apparent
        # evidence of absence.
        raise LookupError("no captured search for this image")

    out = []
    for r in matched:
        if (r.get("found_original") or "").strip().lower() not in TRUTHY:
            continue
        out.append({
            "case_id": r["case_id"],
            "date": (r.get("result_date") or "").strip() or None,
            "source": (r.get("result_source") or "").strip() or None,
            "url": (r.get("result_url") or "").strip() or None,
            "caption": (r.get("result_title") or "").strip() or None,
            "engine": (r.get("engine") or "").strip() or None,
            "rank": int(r["result_rank"]) if (r.get("result_rank") or "").strip().isdigit() else None,
            "searched_date": (r.get("searched_date") or "").strip() or None,
            "replay_match": how,
        })

    # Earliest first; rows without a date go last rather than being dropped.
    out.sort(key=lambda a: (a["date"] is None, a["date"] or "", a["rank"] or 99))
    return out


def _main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    path = Path(argv[1])
    if not path.is_file():
        print(f"error: no such file: {path}")
        return 1

    rows = load_results()
    if rows is None:
        print(f"No captured searches at {RESULTS_PATH}.")
        print("Run tools/make_reverse_search_worksheet.py, do the searches by")
        print("hand, and save the filled worksheet as results.csv.")
        return 1

    hits = search(path.read_bytes(), rows)
    print(f"{path}: {len(hits)} replayed appearance(s)\n")
    for h in hits:
        print(f"  {h['date'] or '(no date)':12} {h['source'] or '(no source)':24} "
              f"{h['engine']:14} rank={h['rank']}  [replayed, searched {h['searched_date']}]")
    if not hits:
        print("  nothing recorded for this image, or the searches found nothing")
    return 0


if __name__ == "__main__":
    import sys

    raise SystemExit(_main(sys.argv))
