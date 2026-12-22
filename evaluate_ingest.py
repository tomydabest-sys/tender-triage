#!/usr/bin/env python3
"""
evaluate_ingest.py — score document classification and requirement extraction
against hand-checked ground truth for real Contracts Finder documents.

Two things are measured, because they fail differently:

  Classification — did it correctly decide whether the file is a question set?
    Calling a contract a question set is the expensive error: it fills the work
    queue with clauses nobody has to answer.

  Extraction — of the genuine requirements in the question sets, how many were
    found, and how many extracted items were not really requirements.

Extraction is scored by matching question references, not by counting. Where
the ground truth lists the references for a document ("refs"), an extracted
item only counts if its reference is one of them. An earlier version compared
totals (found 59, expected 59), which would have scored 59 wrong items as
perfect. Documents whose ground truth has only a count are still compared by
count, and are reported separately so the two are never added together.

Usage:
    python evaluate_ingest.py real/docs real/ground_truth.json
"""

import json
import re
import sys
from pathlib import Path

import ingest


def norm(ref):
    """'Q1a', 'q 1A.' and '1A' are the same question reference."""
    ref = re.sub(r"[^a-z0-9.]", "", str(ref).lower()).strip(".")
    return re.sub(r"^q(?=\d)", "", ref)


def main():
    doc_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "real/docs")
    truth = json.loads(Path(sys.argv[2] if len(sys.argv) > 2
                            else "real/ground_truth.json").read_text())["documents"]

    print(f"{'document':<22} {'actual':<13} {'verdict':<13} {'true Q':>7} {'found':>6} {'right':>6}")
    print("-" * 82)

    scored = verdict_right = 0
    contracts = contracts_refused = 0
    m_true = m_found = m_right = 0          # documents scored by matching refs
    c_true = c_found = 0                    # documents scored by count only
    phantom = 0                             # items from documents with no questions
    missing, notes = [], []

    for name, expected in sorted(truth.items()):
        path = doc_dir / name
        if not path.exists():
            missing.append(name)
            print(f"{name:<22} MISSING FILE")
            continue

        verdict, requirements, _ = ingest.extract(path)
        scored += 1
        ok = verdict == expected["verdict"]
        verdict_right += ok
        if expected["verdict"] == "CONTRACT":
            contracts += 1
            contracts_refused += verdict != "QUESTION_SET"

        true_q, found_q = expected["questions"], len(requirements)
        right = ""
        if not true_q:
            phantom += found_q
        elif "refs" in expected:
            want = {norm(r) for r in expected["refs"]}
            got = [norm(r["ref"]) for r in requirements]
            hits = want & set(got)
            m_true += len(want)
            m_found += len(got)
            m_right += len(hits)
            right = str(len(hits))
            lost = sorted(want - set(got))
            extra = sorted(set(got) - want)
            if lost:
                notes.append(f"{name}: missed {', '.join(lost)}")
            if extra:
                notes.append(f"{name}: extracted but not a question: {', '.join(extra)}")
        else:
            c_true += true_q
            c_found += found_q
            right = "count"

        print(f"{name:<22} {expected['verdict']:<13} {verdict:<13} {true_q:>7} "
              f"{found_q:>6} {right:>6}   {'ok' if ok else 'MISCLASSIFIED'}")

    if not scored:
        # Without the documents every row reads MISSING FILE and a summary
        # would report 0%, which looks like a result and is not one.
        print(f"\nNo test documents found in {doc_dir}. Nothing to evaluate.")
        print("  They are not included in this repo. real/SOURCES.md says where "
              "to download them.")
        return 2

    print(f"\nDocuments scored        : {scored} of {len(truth)}"
          + (f"   (missing: {', '.join(missing)})" if missing else ""))
    print(f"Classification accuracy : {verdict_right}/{scored} = {verdict_right/scored:.0%}")
    if contracts:
        print(f"Contracts refused       : {contracts_refused}/{contracts}")
    if m_true:
        print(f"Extraction, by reference: recall {m_right}/{m_true} = {m_right/m_true:.0%}, "
              f"precision {m_right}/{m_found} = {m_right/m_found:.0%}" if m_found else "")
    if c_true:
        print(f"Extraction, count only  : found {c_found} where {c_true} exist "
              f"(not checked item by item)")
    print(f"Phantom requirements    : {phantom}   (items extracted from documents "
          f"containing no questions)")
    for note in notes:
        print(f"  {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
