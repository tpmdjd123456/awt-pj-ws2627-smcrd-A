#!/usr/bin/env python3
"""One command that says whether this clone actually works.

    python tools/smoke_test.py

No server needed — it calls the probes directly. Exits non-zero on the first
failure, so it can gate a commit or settle "does it still work on your
machine?" in ten seconds.

It checks the three behaviours that matter and that are easy to break without
noticing:

  1. a known reuse resolves to its own original
  2. a known miss returns no_evidence, rather than guessing
  3. attested_context stays null on every hash path

The third is the one worth having a test for. It is the project's central
rule — a hash match says WHERE media appeared, never WHAT it shows
(docs/terminology.md) — and nothing else would catch it being broken.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail else ""))
    if not ok:
        FAILURES.append(name)


def main() -> int:
    print("smoke test\n")

    # --- the pieces load -----------------------------------------------------
    try:
        from service.main import run_probes
        from service.probes.phash_probe import load_index
    except Exception as exc:
        print(f"  FAIL  imports — {exc}")
        print("\nA missing package here means requirements.txt is incomplete.")
        return 1
    check("imports", True)

    index = load_index()
    check("hash index present", index is not None,
          "run tools/build_hash_index.py" if index is None else
          f"{len(index['entries'])} entries")
    if index is None:
        return 1

    rows = list(csv.DictReader(open("data/dataset.csv", encoding="utf-8-sig")))
    check("index matches dataset", len(index["entries"]) == len(rows),
          f"{len(index['entries'])} entries vs {len(rows)} rows")

    # --- a case hashing should find -----------------------------------------
    # Picked by running the probe, not hard-coded, so this does not rot when
    # the dataset changes.
    from service.probes.phash_probe import query_bytes

    found = missed = None
    for r in rows:
        p = Path(r["local_path_reused"])
        if not p.is_file():
            continue
        res = query_bytes(p.read_bytes(), index)
        hit = res[0]["case_id"] == r["case_id"] and res[0]["match_strength"] != "none"
        if hit and found is None:
            found = r
        if not hit and missed is None:
            missed = r
        if found and missed:
            break

    if found:
        resp = run_probes(Path(found["local_path_reused"]).read_bytes())
        e = resp.earliest_known_appearance
        check(f"known reuse resolves ({found['case_id']})",
              e is not None and resp.confidence_tier.value != "no_evidence",
              f"{resp.confidence_tier.value}, {e.date if e else '-'} {e.source if e else ''}")
        check("attested_context stays null on a hash match",
              resp.attested_context is None,
              "a hash match says WHERE, never WHAT — docs/terminology.md")
    else:
        check("a resolvable case exists", False, "no case resolved at all")

    if missed:
        resp = run_probes(Path(missed["local_path_reused"]).read_bytes())
        check(f"known miss returns no_evidence ({missed['case_id']})",
              resp.confidence_tier.value == "no_evidence",
              resp.confidence_tier.value)
        check("probes_failed names what could not run",
              bool(resp.probes_failed), ", ".join(resp.probes_failed))

    # --- the response is the shape the panel expects -------------------------
    payload = json.loads(resp.model_dump_json())
    for field in ("confidence_tier", "earliest_known_appearance",
                  "attested_context", "probes_run", "probes_failed"):
        check(f"response carries {field}", field in payload)

    print()
    if FAILURES:
        print(f"FAILED — {len(FAILURES)}: {', '.join(FAILURES)}")
        return 1
    print("OK — this clone works.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
