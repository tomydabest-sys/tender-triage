#!/usr/bin/env python3
"""
calibrate.py — set the two match thresholds, and estimate how well they hold on
requirements they were not fitted to.

Why this exists: the thresholds in tender_triage.py are chosen using the same 35
labels that evaluate.py scores against. That makes the evaluate.py figures
in-sample: they describe how well the thresholds fit the labels, not how well
they would do on the next tender. This script reports both.

  In-sample      Fit the thresholds on all labels, score on the same labels.
  Leave-one-out  For each requirement in turn, fit the thresholds on the other
                 34 and predict the one held out. No requirement is scored by
                 thresholds that saw its own label.

What is being minimised is a cost, not accuracy, because the errors are not
equally expensive to a bid team (rows = manual label, columns = tool verdict):

                 REUSE  PARTIAL  GAP
    GAP            10       2     0    a gap called REUSE ships unanswered
    PARTIAL         3       0     1
    REUSE           0       1     2    a missed reuse costs writing time only

The costs were written down before the thresholds were fitted. Ties are broken
by taking the pair of thresholds furthest from any labelled score.

Limits, stated plainly: leave-one-out only re-fits the two thresholds. The
scoring formula, the distinctive-token floor and the cross-area penalty were
designed while looking at this same document, and the document and the answer
library were written by the same person. The real test is a second labelled
tender.

Usage:
    python calibrate.py sample_itt.md answer_library.json gold_labels.json
"""

import json
import sys
from pathlib import Path

import ingest
import tender_triage as tt

ORDER = ["REUSE", "PARTIAL", "GAP"]
COST = {
    "GAP":     {"REUSE": 10, "PARTIAL": 2, "GAP": 0},
    "PARTIAL": {"REUSE": 3,  "PARTIAL": 0, "GAP": 1},
    "REUSE":   {"REUSE": 0,  "PARTIAL": 1, "GAP": 2},
}


def candidates(scores):
    """Midpoints between neighbouring distinct scores, plus one above the top."""
    s = sorted(set(scores))
    mids = [(a + b) / 2 for a, b in zip(s, s[1:])]
    return mids + [s[-1] + 0.01] if s else []


def fit(rows):
    """rows: list of (score, hits, label). Returns (reuse_at, partial_at)."""
    scores = [r[0] for r in rows]
    cands = candidates(scores)
    best = None
    for partial_at in cands:
        for reuse_at in cands:
            if reuse_at <= partial_at:
                continue
            cost = sum(COST[label][tt.decide(score, hits, reuse_at, partial_at)]
                       for score, hits, label in rows)
            margin = min(abs(score - t) for score in scores for t in (reuse_at, partial_at))
            key = (cost, -margin)
            if best is None or key < best[0]:
                best = (key, reuse_at, partial_at)
    return best[1], best[2]


def confusion(pairs):
    m = {g: {p: 0 for p in ORDER} for g in ORDER}
    for label, verdict in pairs:
        m[label][verdict] += 1
    return m


def report(title, pairs):
    m = confusion(pairs)
    print(f"\n{title}\n")
    print(f"{'':>10}" + "".join(f"{p:>10}" for p in ORDER))
    for g in ORDER:
        print(f"{g:>10}" + "".join(f"{m[g][p]:>10}" for p in ORDER))

    def pr(cls):
        tp = m[cls][cls]
        said = sum(m[g][cls] for g in ORDER)
        actual = sum(m[cls][p] for p in ORDER)
        return tp, said, actual

    for cls in ("REUSE", "GAP"):
        tp, said, actual = pr(cls)
        p = f"{tp}/{said} = {tp/said:.0%}" if said else "n/a"
        r = f"{tp}/{actual} = {tp/actual:.0%}" if actual else "n/a"
        print(f"{cls:<5} precision {p:<16} recall {r}")
    cost = sum(COST[label][verdict] for label, verdict in pairs)
    print(f"Total cost {cost}   (gaps called REUSE: {m['GAP']['REUSE']})")


def main():
    itt = Path(sys.argv[1] if len(sys.argv) > 1 else "sample_itt.md")
    lib = Path(sys.argv[2] if len(sys.argv) > 2 else "answer_library.json")
    gold = Path(sys.argv[3] if len(sys.argv) > 3 else "gold_labels.json")

    library = json.loads(lib.read_text(encoding="utf-8"))
    labels = json.loads(gold.read_text(encoding="utf-8"))["labels"]
    _, extracted, _ = ingest.extract(itt)
    matched = tt.match_answers(extracted, library)

    rows = [(r["reuse_score"], r["distinctive_hits"], labels[r["ref"]]["label"])
            for r in matched if r["ref"] in labels]
    print(f"{len(rows)} labelled requirements")

    reuse_at, partial_at = fit(rows)
    print(f"\nThresholds fitted on all labels: REUSE >= {reuse_at:.3f}, "
          f"PARTIAL >= {partial_at:.3f}")
    print(f"Thresholds in tender_triage.py : REUSE >= {tt.REUSE_STRONG}, "
          f"PARTIAL >= {tt.REUSE_PARTIAL}")

    report("In-sample (fitted and scored on the same labels)",
           [(label, tt.decide(s, h, reuse_at, partial_at)) for s, h, label in rows])

    held_out = []
    for i, (s, h, label) in enumerate(rows):
        r_at, p_at = fit(rows[:i] + rows[i + 1:])
        held_out.append((label, tt.decide(s, h, r_at, p_at)))
    report("Leave-one-out (each requirement scored by thresholds fitted without it)",
           held_out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
