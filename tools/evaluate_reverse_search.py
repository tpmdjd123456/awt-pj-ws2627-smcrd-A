#!/usr/bin/env python3
"""What does replayed reverse search add on top of hashing? (#16)

    python tools/evaluate_reverse_search.py

Answers the question the subset was chosen to answer: hashing misses most
heavy crops, and reverse search is supposed to be the probe that covers them.
Nobody has checked that on our data.

The number that matters is not overall reverse-search recall. It is recall on
the cases hashing MISSES, because that is the only place a second probe earns
its cost. A probe that finds exactly what hashing already finds is redundant,
however good its own score looks.

Reads data/reverse_search/results.csv. Writes nothing.
"""

from __future__ import annotations

import collections
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from service.probes.phash_probe import load_index, query_bytes  # noqa: E402
from service.probes.reverse_search_probe import RESULTS_PATH, TRUTHY, load_results  # noqa: E402


def main() -> int:
    rows = load_results()
    if not rows:
        print(f"No captured searches at {RESULTS_PATH}.")
        print("Run tools/make_reverse_search_worksheet.py, do the searches by hand,")
        print("then save the filled worksheet as data/reverse_search/results.csv.")
        return 1

    index = load_index()
    if not index:
        print("no hash index — run python tools/build_hash_index.py")
        return 1

    dataset = {r["case_id"]: r for r in
               csv.DictReader(open("data/dataset.csv", encoding="utf-8-sig"))}

    cases = sorted({r["case_id"] for r in rows})
    unfilled = [r for r in rows if not (r.get("found_original") or "").strip()]
    if unfilled:
        print(f"WARNING: {len(unfilled)} of {len(rows)} rows have no "
              f"found_original value — treating them as not searched.\n")

    # Hash result per case, recomputed rather than trusted from a doc.
    print(f"checking what hashing does on these {len(cases)} cases\n")
    hash_found = {}
    for cid in cases:
        row = dataset.get(cid)
        if not row or not Path(row["local_path_reused"]).is_file():
            continue
        res = query_bytes(Path(row["local_path_reused"]).read_bytes(), index)
        hash_found[cid] = res[0]["case_id"] == cid and res[0]["match_strength"] != "none"

    engines = sorted({(r.get("engine") or "").strip() for r in rows if r.get("engine")})

    # --- per engine ---------------------------------------------------------
    print(f"{'engine':16} {'found':>8} {'on hashing misses':>19} {'median rank':>12}")
    print("-" * 60)
    for eng in engines:
        er = [r for r in rows if (r.get("engine") or "").strip() == eng]
        hit = [r for r in er if (r.get("found_original") or "").strip().lower() in TRUTHY]
        miss_rows = [r for r in er if not hash_found.get(r["case_id"], False)]
        miss_hit = [r for r in miss_rows
                    if (r.get("found_original") or "").strip().lower() in TRUTHY]
        ranks = sorted(int(r["result_rank"]) for r in hit
                       if (r.get("result_rank") or "").strip().isdigit())
        med = ranks[len(ranks) // 2] if ranks else "-"
        print(f"{eng:16} {f'{len(hit)}/{len(er)}':>8} "
              f"{f'{len(miss_hit)}/{len(miss_rows)}':>19} {str(med):>12}")

    # --- any engine ---------------------------------------------------------
    by_case = collections.defaultdict(list)
    for r in rows:
        by_case[r["case_id"]].append(r)

    any_hit = {cid: any((r.get("found_original") or "").strip().lower() in TRUTHY
                        for r in rs) for cid, rs in by_case.items()}

    misses = [c for c in cases if not hash_found.get(c, False)]
    controls = [c for c in cases if hash_found.get(c, False)]

    print(f"\n=== the number that matters")
    rec_miss = sum(1 for c in misses if any_hit.get(c))
    print(f"  reverse search recovers {rec_miss}/{len(misses)} of the cases hashing misses")
    if misses:
        print(f"  ({rec_miss / len(misses) * 100:.0f}% of hashing's failures covered)")

    rec_ctrl = sum(1 for c in controls if any_hit.get(c))
    print(f"\n=== agreement on cases hashing already finds")
    print(f"  reverse search also finds {rec_ctrl}/{len(controls)}")
    if controls and rec_ctrl == len(controls):
        print("  the probes agree everywhere both can answer")

    # --- combined -----------------------------------------------------------
    combined = sum(1 for c in cases if hash_found.get(c) or any_hit.get(c))
    print(f"\n=== combined on this subset")
    print(f"  {'hashing only':22} {sum(1 for c in cases if hash_found.get(c))}/{len(cases)}")
    print(f"  {'reverse search only':22} {sum(1 for c in cases if any_hit.get(c))}/{len(cases)}")
    print(f"  {'either':22} {combined}/{len(cases)}")

    # --- date agreement -----------------------------------------------------
    print(f"\n=== does the date the engine surfaced match our ground truth?")
    exact = wrong = nodate = 0
    for cid, rs in by_case.items():
        hits = [r for r in rs if (r.get("found_original") or "").strip().lower() in TRUTHY]
        if not hits:
            continue
        truth = (dataset.get(cid, {}).get("earliest_date") or "").strip()
        got = (hits[0].get("result_date") or "").strip()
        if not got:
            nodate += 1
        elif got[:10] == truth[:10]:
            exact += 1
        else:
            wrong += 1
            print(f"  {cid}: engine gave {got}, dataset says {truth}")
    print(f"  exact {exact}, different {wrong}, no date given {nodate}")
    if wrong:
        print("  A different date is not automatically an error — the engine may have")
        print("  surfaced a different (possibly earlier) copy. Check before recording")
        print("  it as a miss; if it IS earlier, our ground truth needs updating.")

    print(f"\nNote: these are replayed results captured by hand, not a live API. "
          f"See\ndocs/findings-reverse-search.md for what that does and does not "
          f"let us claim.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
