#!/usr/bin/env python3
"""Run the evaluation question set through one or more answer-generating models.

For every question the knowledge base is searched ONCE and every model receives exactly the same
context, system prompt and temperature (0), so differences come from the model only.

Usage (from the project folder, with the virtual environment active):
  python evaluation/run_eval.py --list-models llama            # see the model names a provider offers
  python evaluation/run_eval.py --run test1 --limit 5          # quick trial with 5 questions
  python evaluation/run_eval.py --run final                    # all questions, all models in models.json
  python evaluation/run_eval.py --run final --resume           # continue after an interruption
  python evaluation/run_eval.py --run final --force-llm        # also send weak context to the models
                                                               # (tests hallucination when retrieval is poor)
Then open  evaluation/results/<run>/marking_sheet.csv , fill in the 'mark' column and run summarize.py.
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("STREAMLIT_LOGGER_LEVEL", "error")
logging.getLogger("streamlit").setLevel(logging.ERROR)

RESULT_FIELDS = ["question_id", "unit", "type", "question", "model", "model_id", "answer", "fallback",
                 "retrieval_ms", "gen_ms", "total_ms", "input_tokens", "output_tokens",
                 "top_score", "n_chunks", "sources"]


def load_models(path: Path, wanted: list[str] | None) -> list[dict]:
    import llm
    entries = json.loads(path.read_text(encoding="utf-8"))
    if wanted:
        missing = set(wanted) - {e["name"] for e in entries}
        if missing:
            sys.exit(f"Unknown model name(s) {sorted(missing)}. Available: {[e['name'] for e in entries]}")
        entries = [e for e in entries if e["name"] in wanted]
    models = []
    for e in entries:
        cfg = {"name": e["name"], "provider": e["provider"], "model": e.get("model", ""),
               "base_url": e.get("base_url", ""), "api_key": os.getenv(e.get("api_key_env", ""), "")}
        if cfg["provider"] == "gemini" and not cfg["model"]:
            import services
            cfg["model"] = services.MODEL_NAME
        if cfg["provider"] == "openai_compat":
            if "PUT_MODEL" in cfg["model"] or not cfg["model"]:
                sys.exit(f"Model '{e['name']}': set a real model name in evaluation/models.json "
                         f"(run  python evaluation/run_eval.py --list-models {e['name']}  to see the options).")
            if not cfg["api_key"]:
                sys.exit(f"Model '{e['name']}': environment variable {e.get('api_key_env')} is empty. "
                         f"Add it to your .env file.")
        models.append(cfg)
    return models


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def get_context(question: str, cache: dict, refresh: bool) -> dict:
    """Search the knowledge base once per question (cached so reruns do not re-embed)."""
    import rag
    if question in cache and not refresh:
        return cache[question]
    started = time.perf_counter()
    results = rag.retrieve(question)
    cache[question] = {
        "retrieval_ms": int((time.perf_counter() - started) * 1000),
        "chunks": [{k: r[k] for k in ("title", "section", "category", "score", "text")} for r in results],
    }
    time.sleep(0.7)                                         # stay under the embedding rate limit
    return cache[question]


def run(args) -> Path:
    import llm, rag, services

    run_dir = HERE / "results" / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    results_path = run_dir / "results.csv"
    cache_path = run_dir / "retrieval_cache.json"

    questions = read_csv(Path(args.questions))
    if args.limit:
        questions = questions[:args.limit]
    models = load_models(Path(args.models_file), args.models.split(",") if args.models else None)
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}

    done = set()
    if results_path.exists():
        if not args.resume:
            sys.exit(f"{results_path} already exists. Use --resume to continue it or choose a new --run name.")
        done = {(r["question_id"], r["model"]) for r in read_csv(results_path)}
    new_file = not results_path.exists()

    print(f"Run '{args.run}': {len(questions)} questions x {len(models)} model(s): "
          f"{[llm.describe(m) for m in models]}")
    with results_path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        if new_file:
            writer.writeheader()
        for n, q in enumerate(questions, 1):
            todo = [m for m in models if (q["id"], m["name"]) not in done]
            if not todo:
                continue
            ctx = get_context(q["question"], cache, args.refresh_retrieval)
            cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
            relevant = [c for c in ctx["chunks"] if c["score"] >= rag.MIN_SCORE]
            use = relevant or (ctx["chunks"] if args.force_llm else [])
            top = max((c["score"] for c in ctx["chunks"]), default=0.0)
            sources = "; ".join(dict.fromkeys(f"{c['title']} > {c['section']}" for c in use))
            system_prompt = services.build_system_prompt(use) if use else ""
            print(f"[{n}/{len(questions)}] {q['id']} (top score {top:.2f}, {len(use)} chunks) {q['question'][:60]}")

            for m in todo:
                base = {"question_id": q["id"], "unit": q["unit"], "type": q["type"], "question": q["question"],
                        "model": m["name"], "model_id": llm.describe(m), "retrieval_ms": ctx["retrieval_ms"],
                        "top_score": round(top, 3), "n_chunks": len(use), "sources": sources}
                if not use:                                     # same fixed fallback for every model, no LLM call
                    writer.writerow({**base, "answer": services.FALLBACK_REPLY, "fallback": 1, "gen_ms": 0,
                                     "total_ms": ctx["retrieval_ms"], "input_tokens": "", "output_tokens": ""})
                    continue
                try:
                    started = time.perf_counter()
                    out = llm.generate(system_prompt, [{"role": "user", "content": q["question"]}], cfg=m, temperature=0)
                    gen_ms = int((time.perf_counter() - started) * 1000)
                except Exception as exc:
                    print(f"    ! {m['name']} failed: {exc}   (it will be retried with --resume)")
                    continue
                writer.writerow({**base, "answer": out.text, "fallback": 0, "gen_ms": gen_ms,
                                 "total_ms": ctx["retrieval_ms"] + gen_ms,
                                 "input_tokens": out.input_tokens or "", "output_tokens": out.output_tokens or ""})
                f.flush()
                print(f"    {m['name']:<10} {gen_ms / 1000:5.1f}s")
    return run_dir


def build_marking_sheet(run_dir: Path, questions_path: Path, seed: int = 7) -> None:
    """Blind marking sheet: models are hidden behind 'System A/B/..' and rows are shuffled."""
    rows = read_csv(run_dir / "results.csv")
    expected = {q["id"]: q["expected_answer"] for q in read_csv(questions_path)}
    names = sorted({r["model"] for r in rows})
    rng = random.Random(seed)
    letters = rng.sample([chr(65 + i) for i in range(len(names))], len(names))
    label = {n: f"System {letters[i]}" for i, n in enumerate(names)}
    rng.shuffle(rows)
    with (run_dir / "marking_sheet.csv").open("w", newline="", encoding="utf-8") as sheet, \
         (run_dir / "key.csv").open("w", newline="", encoding="utf-8") as key:
        ws = csv.writer(sheet)
        wk = csv.writer(key)
        ws.writerow(["row_id", "system", "question", "expected_answer", "answer", "mark", "hallucination", "notes"])
        wk.writerow(["row_id", "question_id", "model", "system"])
        for i, r in enumerate(rows, 1):
            rid = f"R{i:03d}"
            auto = r["fallback"] == "1"
            ws.writerow([rid, label[r["model"]], r["question"], expected[r["question_id"]], r["answer"],
                         "no_answer" if auto else "", "", "auto: fixed fallback reply, no model call" if auto else ""])
            wk.writerow([rid, r["question_id"], r["model"], label[r["model"]]])
    print(f"\nBlind marking sheet: {run_dir / 'marking_sheet.csv'}  ({len(rows)} rows)")
    print("Fill the 'mark' column with: correct | partial | incorrect | no_answer   (rows marked 'auto' are done)")
    print("Optional 'hallucination' column: 1 if the answer states facts that are not in the documents.")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", default=time.strftime("run_%Y%m%d_%H%M"), help="name of this run (a folder under evaluation/results)")
    ap.add_argument("--models", help="comma-separated names from models.json (default: all)")
    ap.add_argument("--models-file", default=str(HERE / "models.json"))
    ap.add_argument("--questions", default=str(HERE / "questions.csv"))
    ap.add_argument("--limit", type=int, help="only the first N questions (quick trial)")
    ap.add_argument("--resume", action="store_true", help="continue an interrupted run")
    ap.add_argument("--force-llm", action="store_true", help="send the top chunks to the models even when below MIN_SCORE")
    ap.add_argument("--refresh-retrieval", action="store_true", help="ignore the saved retrieval results")
    ap.add_argument("--list-models", metavar="NAME", help="print the model names offered by a provider in models.json")
    args = ap.parse_args(argv)

    if args.list_models:
        import llm
        entry = next((m for m in load_models_raw(Path(args.models_file)) if m["name"] == args.list_models), None)
        if not entry or entry["provider"] != "openai_compat":
            sys.exit("--list-models works for openai_compat entries in models.json")
        cfg = {"base_url": entry["base_url"], "api_key": os.getenv(entry["api_key_env"], "")}
        for name in llm.list_models(cfg):
            print(name)
        return

    run_dir = run(args)
    build_marking_sheet(run_dir, Path(args.questions))


def load_models_raw(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()