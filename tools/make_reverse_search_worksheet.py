#!/usr/bin/env python3
"""Build the worksheet for the manual reverse-search subset (#16).

    python tools/make_reverse_search_worksheet.py

Writes data/reverse_search/worksheet.csv with one row per case per engine,
pre-filled with everything that can be derived automatically — the case, the
file to search with, its sha256, and which engine the row is for. You fill in
what the engine returned.

The subset is chosen, not sampled: every case the hash probe MISSES, plus a
few it finds as controls. The misses are the whole point — reverse search is
supposed to be the probe that covers heavy crops, and that claim has never
been checked on our data. The controls tell us whether the two probes are
independent or redundant where both can answer.

Re-run it after the dataset changes; it re-derives the miss list by querying
the index, so it does not go stale silently.
"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from service.probes.phash_probe import load_index, query_bytes  # noqa: E402

ENGINES = ("google_lens", "bing_visual")
N_CONTROLS = 4
OUT = Path("data/reverse_search/worksheet.csv")

COLUMNS = [
    "case_id", "role", "transformation", "query_file", "query_sha256",
    "engine", "searched_date", "found_original", "result_rank",
    "result_url", "result_date", "result_source", "result_title",
    "screenshot", "notes",
]


def main() -> int:
    index = load_index()
    if not index:
        print("no index — run python tools/build_hash_index.py first")
        return 1

    rows = [r for r in csv.DictReader(open("data/dataset.csv", encoding="utf-8-sig"))
            if Path(r["local_path_reused"]).is_file()]

    missed, found = [], []
    print(f"querying {len(rows)} cases to find what hashing misses\n")
    for r in rows:
        data = Path(r["local_path_reused"]).read_bytes()
        results = query_bytes(data, index)
        own = next(x for x in results if x["case_id"] == r["case_id"])
        hit = own["match_strength"] != "none" and results[0]["case_id"] == r["case_id"]
        (found if hit else missed).append((r, data))

    print(f"  hashing finds {len(found)}, misses {len(missed)}")

    # Controls: spread across transformations and match strengths, so we are not
    # only checking the easiest cases the hash probe already aces.
    controls, seen = [], set()
    for r, data in found:
        key = r["transformation_observed"]
        if key not in seen:
            seen.add(key)
            controls.append((r, data))
        if len(controls) == N_CONTROLS:
            break
    for r, data in found:
        if len(controls) >= N_CONTROLS:
            break
        if (r, data) not in controls:
            controls.append((r, data))

    subset = [(r, d, "miss") for r, d in missed] + [(r, d, "control") for r, d in controls]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for r, data, role in subset:
            for engine in ENGINES:
                w.writerow({
                    "case_id": r["case_id"],
                    "role": role,
                    "transformation": r["transformation_observed"],
                    "query_file": r["local_path_reused"],
                    "query_sha256": hashlib.sha256(data).hexdigest(),
                    "engine": engine,
                    "searched_date": "",
                    "found_original": "",      # yes / no
                    "result_rank": "",         # 1-based, blank if not found
                    "result_url": "",
                    "result_date": "",         # YYYY-MM-DD as the result page gives it
                    "result_source": "",
                    "result_title": "",
                    "screenshot": "",
                    "notes": "",
                })

    n_cases = len(subset)
    print(f"\nwrote {OUT}")
    print(f"  {n_cases} cases ({len(missed)} misses, {len(controls)} controls)"
          f" x {len(ENGINES)} engines = {n_cases * len(ENGINES)} searches")
    print(f"\nSearch with the REUSED copy, not the original — that is what a user"
          f"\nwould right-click. Searching the original is a different, easier task.")
    print(f"\nWhen filled in, save as data/reverse_search/results.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
