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

Some documents give their questions no reference at all. For those the ground
truth lists "items", each with one or more phrases taken from the question as
the buyer wrote it. An extracted requirement is credited to an item if it
contains one of that item's phrases, and each requirement can be credited to
one item only, so a single block of text that swallows a whole page cannot
score as every question on it.

A document made of several documents bound together (instructions, a form, a
contract and a specification in one file) has the verdict COMPOSITE. It has no
single right classification, so it is left out of classification accuracy. Its
items still count towards extraction.

Usage:
    python evaluate_ingest.py real/docs real/ground_truth.json
    python evaluate_ingest.py real/unseen/docs real/unseen/ground_truth.json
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


def flat(text):
    """Lower case, one space between words, plain quotes and dashes."""
    text = str(text).lower()
    for a, b in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'),
                 ("\u2013", "-"), ("\u2014", "-")):
        text = text.replace(a, b)
    return " ".join(text.split())


def match_items(items, requirements):
    """One-to-one assignment of extracted requirements to ground-truth items.

    Returns ({item index: requirement index}). Maximum bipartite matching, so
    the result does not depend on the order the items are listed in.
    """
    texts = [flat(f"{r['ref']} {r['question']}") for r in requirements]
    can = [[j for j, t in enumerate(texts) if any(flat(p) in t for p in item["any"])]
           for item in items]
    owner = {}                              # requirement index -> item index

    def place(i, seen):
        for j in can[i]:
            if j in seen:
                continue
            seen.add(j)
            if j not in owner or place(owner[j], seen):
                owner[j] = i
                return True
        return False

    for i in range(len(items)):
        place(i, set())
    return {i: j for j, i in owner.items()}


def main():
    doc_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "real/docs")
    truth = json.loads(Path(sys.argv[2] if len(sys.argv) > 2
                            else "real/ground_truth.json").read_text())["documents"]

    print(f"{'document':<22} {'actual':<13} {'verdict':<13} {'true Q':>7} {'found':>6} {'right':>6}")
    print("-" * 82)

    scored = verdict_right = classified = 0
    contracts = contracts_refused = 0
    m_true = m_found = m_right = 0          # documents scored by matching refs
    c_true = c_found = 0                    # documents scored by count only
    phantom = 0                             # items from documents with no questions
    missing, notes, per_doc = [], [], []

    for name, expected in sorted(truth.items()):
        path = doc_dir / name
        if not path.exists():
            missing.append(name)
            print(f"{name:<22} MISSING FILE")
            continue

        verdict, requirements, _ = ingest.extract(path)
        scored += 1
        composite = expected["verdict"] == "COMPOSITE"
        ok = composite or verdict == expected["verdict"]
        if not composite:
            classified += 1
            verdict_right += ok
        if expected["verdict"] == "CONTRACT":
            contracts += 1
            contracts_refused += verdict != "QUESTION_SET"

        true_q, found_q = expected["questions"], len(requirements)
        right = ""
        if not true_q:
            phantom += found_q
        elif "refs" in expected or "items" in expected:
            credited = set()                # indices of requirements that are right
            n_right = n_want = 0
            lost = []
            if "refs" in expected:
                want = {norm(r) for r in expected["refs"]}
                got = [norm(r["ref"]) for r in requirements]
                hit_refs = set()
                for j, g in enumerate(got):
                    if g in want and g not in hit_refs:
                        hit_refs.add(g)
                        credited.add(j)
                n_right += len(hit_refs)
                n_want += len(want)
                lost += sorted(want - hit_refs)
            if "items" in expected:
                rest = [j for j in range(len(requirements)) if j not in credited]
                assigned = match_items(expected["items"], [requirements[j] for j in rest])
                for i, item in enumerate(expected["items"]):
                    if i in assigned:
                        credited.add(rest[assigned[i]])
                        n_right += 1
                    else:
                        lost.append(item["name"])
                n_want += len(expected["items"])
            m_true += n_want
            m_found += found_q
            m_right += n_right
            per_doc.append((name, n_right, n_want, found_q))
            right = str(n_right)
            extra = [requirements[j]["ref"] for j in range(len(requirements))
                     if j not in credited]
            if lost:
                notes.append(f"{name}: missed {', '.join(lost)}")
            if extra:
                notes.append(f"{name}: extracted but not a question: "
                             f"{', '.join(str(e) for e in extra[:12])}"
                             + (f" and {len(extra) - 12} more" if len(extra) > 12 else ""))
        else:
            c_true += true_q
            c_found += found_q
            right = "count"

        shown = "ok" if ok and not composite else ("not scored" if composite else "MISCLASSIFIED")
        print(f"{name:<22} {expected['verdict']:<13} {verdict:<13} {true_q:>7} "
              f"{found_q:>6} {right:>6}   {shown}")

    if not scored:
        # Without the documents every row reads MISSING FILE and a summary
        # would report 0%, which looks like a result and is not one.
        print(f"\nNo test documents found in {doc_dir}. Nothing to evaluate.")
        print("  They are not included in this repo. real/SOURCES.md says where "
              "to download them.")
        return 2

    print(f"\nDocuments scored        : {scored} of {len(truth)}"
          + (f"   (missing: {', '.join(missing)})" if missing else ""))
    if classified:
        print(f"Classification accuracy : {verdict_right}/{classified} = "
              f"{verdict_right/classified:.0%}"
              + (f"   ({scored - classified} composite not scored)"
                 if scored != classified else ""))
    if contracts:
        print(f"Contracts refused       : {contracts_refused}/{contracts}")
    if m_true:
        precision = f"{m_right}/{m_found} = {m_right/m_found:.0%}" if m_found else "n/a"
        print(f"Extraction, item by item: recall {m_right}/{m_true} = {m_right/m_true:.0%}, "
              f"precision {precision}")
        if len(per_doc) > 1:
            mean = sum(r / w for _, r, w, _ in per_doc) / len(per_doc)
            print(f"  per document, each weighted equally: recall {mean:.0%} "
                  f"over {len(per_doc)} documents")
            for name, r, w, f in per_doc:
                print(f"    {name:<34} {r:>3} of {w:<3} found, {f} extracted")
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
