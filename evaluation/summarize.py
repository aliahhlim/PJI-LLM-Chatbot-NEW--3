#!/usr/bin/env python3
"""Turn the marked sheet into the numbers for Chapter 4 (formulas from the report, section 3.4).

  Accuracy  (Eq 3.1) = correct responses / total test questions x 100
  Precision (Eq 3.3) = TP / (TP + FP)      TP = correct answers, FP = incorrect answers
  Recall    (Eq 3.4) = TP / (TP + FN)      FN = answerable questions the chatbot did not answer (no_answer)
  F1        (Eq 3.5) = 2PR / (P + R)
  Response time (Eq 3.2) = average seconds from question to displayed answer (retrieval + generation)

Precision, recall and F1 use the questions whose answer IS in the knowledge base (types direct, malay, vague).
Questions that are NOT in the knowledge base (near_miss, out_of_scope) are correct only when the chatbot declines
('no_answer'); an invented answer there counts as a hallucination.
'partial' answers are counted as wrong in the STRICT columns and as correct in the LENIENT columns.

Usage:  python evaluation/summarize.py evaluation/results/<run>
"""
from __future__ import annotations

import csv
import statistics
import sys
from pathlib import Path

MARKS = {"correct", "partial", "incorrect", "no_answer"}
ANSWERABLE = {"direct", "malay", "vague"}


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ratio(a: float, b: float) -> float:
    return a / b if b else 0.0


def f1(p: float, r: float) -> float:
    return ratio(2 * p * r, p + r)


def score(rows: list[dict], lenient: bool) -> dict:
    """rows: joined result+mark rows of ONE model."""
    tp = fp = fn = 0
    correct_total = 0
    for r in rows:
        mark, answerable = r["mark"], r["type"] in ANSWERABLE
        good = mark == "correct" or (lenient and mark == "partial")
        if answerable:
            if good:
                tp += 1
            elif mark == "no_answer":
                fn += 1
            else:
                fp += 1
        if (answerable and good) or (not answerable and mark == "no_answer"):
            correct_total += 1
    p, rc = ratio(tp, tp + fp), ratio(tp, tp + fn)
    return {"accuracy": 100 * ratio(correct_total, len(rows)), "precision": p, "recall": rc, "f1": f1(p, rc),
            "tp": tp, "fp": fp, "fn": fn}


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    run_dir = Path(sys.argv[1])
    results = {(r["question_id"], r["model"]): r for r in read_csv(run_dir / "results.csv")}
    key = {k["row_id"]: k for k in read_csv(run_dir / "key.csv")}
    sheet = read_csv(run_dir / "marking_sheet.csv")

    problems = [s["row_id"] for s in sheet if s["mark"].strip().lower() not in MARKS]
    if problems:
        sys.exit(f"{len(problems)} row(s) have no valid mark (use {sorted(MARKS)}): {', '.join(problems[:15])}"
                 f"{' ...' if len(problems) > 15 else ''}")

    by_model: dict[str, list[dict]] = {}
    for s in sheet:
        k = key[s["row_id"]]
        res = results[(k["question_id"], k["model"])]
        by_model.setdefault(k["model"], []).append(
            {**res, "mark": s["mark"].strip().lower(), "halluc": 1 if s["hallucination"].strip() == "1" else 0})

    summary, by_unit = [], []
    for model, rows in sorted(by_model.items()):
        strict, lenient = score(rows, False), score(rows, True)
        unanswerable = [r for r in rows if r["type"] not in ANSWERABLE]
        called = [r for r in rows if r["fallback"] == "0"]
        times = [int(r["total_ms"]) / 1000 for r in called]
        gens = [int(r["gen_ms"]) / 1000 for r in called]
        toks = [int(r["output_tokens"]) for r in called if r["output_tokens"]]
        summary.append({
            "model": model, "model_id": rows[0]["model_id"], "questions": len(rows),
            "accuracy_strict_%": round(strict["accuracy"], 1), "accuracy_lenient_%": round(lenient["accuracy"], 1),
            "precision_strict": round(strict["precision"], 3), "recall_strict": round(strict["recall"], 3),
            "f1_strict": round(strict["f1"], 3), "precision_lenient": round(lenient["precision"], 3),
            "recall_lenient": round(lenient["recall"], 3), "f1_lenient": round(lenient["f1"], 3),
            "TP": strict["tp"], "FP": strict["fp"], "FN": strict["fn"],
            "hallucination_rate_unanswerable_%": round(100 * ratio(sum(r["mark"] != "no_answer" for r in unanswerable), len(unanswerable)), 1),
            "answers_flagged_hallucination": sum(r["halluc"] for r in rows),
            "answered_by_model": len(called),
            "avg_response_s": round(statistics.mean(times), 2) if times else "",
            "median_response_s": round(statistics.median(times), 2) if times else "",
            "avg_generation_s": round(statistics.mean(gens), 2) if gens else "",
            "avg_output_tokens": round(statistics.mean(toks)) if toks else "",
        })
        for unit in sorted({r["unit"] for r in rows}):
            part = [r for r in rows if r["unit"] == unit]
            by_unit.append({"model": model, "unit": unit, "questions": len(part),
                            "accuracy_strict_%": round(score(part, False)["accuracy"], 1),
                            "accuracy_lenient_%": round(score(part, True)["accuracy"], 1)})

    for name, rows in (("summary.csv", summary), ("summary_by_unit.csv", by_unit)):
        with (run_dir / name).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    print(f"\nRESULTS ({run_dir.name})\n")
    for s in summary:
        print(f"== {s['model']}  [{s['model_id']}]   {s['questions']} questions")
        print(f"   Accuracy   strict {s['accuracy_strict_%']}%   lenient {s['accuracy_lenient_%']}%")
        print(f"   Precision  {s['precision_strict']}   Recall {s['recall_strict']}   F1 {s['f1_strict']}   (strict;  TP={s['TP']} FP={s['FP']} FN={s['FN']})")
        print(f"   Precision  {s['precision_lenient']}   Recall {s['recall_lenient']}   F1 {s['f1_lenient']}   (lenient)")
        print(f"   Hallucination on questions not in the documents: {s['hallucination_rate_unanswerable_%']}%   (answers flagged: {s['answers_flagged_hallucination']})")
        print(f"   Response time avg {s['avg_response_s']} s, median {s['median_response_s']} s  (over {s['answered_by_model']} answers generated by the model)\n")
    print(f"Saved: {run_dir / 'summary.csv'} and {run_dir / 'summary_by_unit.csv'}")


if __name__ == "__main__":
    main()