"""Eval orchestrator: run every case through the agent, judge each, write report.

Usage::

    python -m evals.run                              # all cases, default settings
    python -m evals.run --filter pattern:single-hop  # subset by pattern
    python -m evals.run --filter id:single-001       # one case
    python -m evals.run --no-judge                   # run only, score later
    python -m evals.run --run-id <id>                # resume an existing run
    python -m evals.run --force                      # re-run/re-score everything
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterable

# Project root on path so we can import agent.run_agent.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import run_agent  # noqa: E402

from .judge import judge_run  # noqa: E402
from .load import filter_cases, load_cases  # noqa: E402

EVALS_DIR = Path(__file__).resolve().parent
RUNS_DIR = EVALS_DIR / "runs"


def _run_one(case: dict, run_dir: Path, max_turns: int, force: bool) -> tuple[str, str]:
    traj_path = run_dir / "traj" / f"{case['id']}.json"
    if traj_path.exists() and not force:
        return case["id"], "skipped"
    try:
        result = run_agent(case["question"], max_turns=max_turns)
    except Exception as e:
        result = {
            "question": case["question"],
            "answer": "",
            "error": f"{type(e).__name__}: {e}",
            "transcript": [],
            "stop_reason": "error",
            "turns": 0,
        }
    traj_path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    return case["id"], "ran"


def _judge_one(case: dict, run_dir: Path, force: bool) -> tuple[str, str]:
    score_path = run_dir / "scores" / f"{case['id']}.json"
    if score_path.exists() and not force:
        return case["id"], "skipped"

    traj = json.loads((run_dir / "traj" / f"{case['id']}.json").read_text())
    try:
        if traj.get("error"):
            score = {
                "correctness": "fail",
                "faithfulness": "fail",
                "reasoning": f"agent error: {traj['error']}",
            }
        else:
            score = judge_run(case, traj)
    except Exception as e:
        score = {
            "correctness": "fail",
            "faithfulness": "fail",
            "reasoning": f"judge error: {type(e).__name__}: {e}",
        }
    score_path.write_text(json.dumps(score, indent=2, ensure_ascii=False))
    return case["id"], "scored"


def _parallel(items: Iterable, fn: Callable, concurrency: int):
    """Yield (item, fn(item)) results as they complete."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = {pool.submit(fn, it): it for it in items}
        for fut in concurrent.futures.as_completed(futures):
            yield futures[fut], fut.result()


def write_report(run_dir: Path, cases: list[dict]) -> None:
    rows = []
    for c in cases:
        traj = json.loads((run_dir / "traj" / f"{c['id']}.json").read_text())
        score = json.loads((run_dir / "scores" / f"{c['id']}.json").read_text())
        rows.append(
            {
                "id": c["id"],
                "pattern": c["search_pattern"],
                "topic": c["topic"],
                "question": c["question"],
                "correctness": score.get("correctness"),
                "faithfulness": score.get("faithfulness"),
                "turns": traj.get("turns", 0),
                "reasoning": score.get("reasoning", ""),
            }
        )

    (run_dir / "results.json").write_text(
        json.dumps({"run_id": run_dir.name, "cases": rows}, indent=2, ensure_ascii=False)
    )

    n = len(rows)
    correct_pass = sum(1 for r in rows if r["correctness"] == "pass")
    correct_partial = sum(1 for r in rows if r["correctness"] == "partial")
    faith_pass = sum(1 for r in rows if r["faithfulness"] == "pass")
    avg_turns = sum(r["turns"] for r in rows) / n if n else 0.0

    out: list[str] = [
        f"# Eval results — {run_dir.name}\n",
        "## Overall",
        "",
        f"- **Cases:** {n}",
        f"- **Correctness:** {correct_pass} pass + {correct_partial} partial / {n}  "
        f"({correct_pass/n:.0%} strict, {(correct_pass+correct_partial)/n:.0%} including partial)",
        f"- **Faithfulness:** {faith_pass} pass / {n}  ({faith_pass/n:.0%})",
        f"- **Avg turns:** {avg_turns:.1f}",
        "",
        "## By pattern",
        "",
        "| Pattern | n | correct% | faithful% | avg turns |",
        "|---|---|---|---|---|",
    ]
    by_pat: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_pat[r["pattern"]].append(r)
    for pat in sorted(by_pat):
        rs = by_pat[pat]
        cp = sum(1 for r in rs if r["correctness"] == "pass") / len(rs)
        fp = sum(1 for r in rs if r["faithfulness"] == "pass") / len(rs)
        at = sum(r["turns"] for r in rs) / len(rs)
        out.append(f"| {pat} | {len(rs)} | {cp:.0%} | {fp:.0%} | {at:.1f} |")

    failures = [r for r in rows if r["correctness"] != "pass" or r["faithfulness"] != "pass"]
    out.extend(["", "## Failures", ""])
    if not failures:
        out.append("_None._")
    else:
        for r in failures:
            out.append(f"### {r['id']}: {r['question']}")
            out.append(
                f"- pattern: `{r['pattern']}` · turns: {r['turns']} · "
                f"correctness: **{r['correctness']}** · faithfulness: **{r['faithfulness']}**"
            )
            out.append(f"- judge: {r['reasoning']}")
            out.append("")

    (run_dir / "report.md").write_text("\n".join(out))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the eval suite")
    parser.add_argument("--filter", default=None, help="pattern:X | id:Y | topic:Z (comma-separated values OK)")
    parser.add_argument("--cases-dir", default=None,
                        help="directory of *.jsonl case files (default: evals/cases)")
    parser.add_argument("--max-turns", type=int, default=15,
                        help="hard safety cap on agent turns (default 15); "
                             "the meaningful limit is the search budget (6)")
    parser.add_argument("--concurrency", type=int, default=2,
                        help="parallel workers; >2 risks Wikipedia 429s")
    parser.add_argument("--no-judge", action="store_true",
                        help="run agent only; skip scoring")
    parser.add_argument("--force", action="store_true",
                        help="re-run/re-score even if outputs exist")
    parser.add_argument("--run-id", default=None,
                        help="reuse an existing run-id (resume mode)")
    args = parser.parse_args()

    run_id = args.run_id or datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = RUNS_DIR / run_id
    (run_dir / "traj").mkdir(parents=True, exist_ok=True)
    (run_dir / "scores").mkdir(parents=True, exist_ok=True)

    cases = filter_cases(load_cases(args.cases_dir), args.filter)
    print(
        f"Run {run_id}: {len(cases)} cases, "
        f"max_turns={args.max_turns}, concurrency={args.concurrency}"
    )

    print("\n[1/2] Running agent on each case...")
    for case, (cid, status) in _parallel(
        cases,
        lambda c: _run_one(c, run_dir, args.max_turns, args.force),
        args.concurrency,
    ):
        traj = json.loads((run_dir / "traj" / f"{cid}.json").read_text())
        marker = "ERR" if traj.get("error") else "ok"
        print(f"  [{marker}] {cid:<25} turns={traj.get('turns', 0):>2}  ({status})")

    if args.no_judge:
        print(f"\nDone (no judge). Trajectories at {run_dir}")
        return

    print("\n[2/2] Scoring with LLM-as-judge...")
    for case, (cid, status) in _parallel(
        cases,
        lambda c: _judge_one(c, run_dir, args.force),
        args.concurrency,
    ):
        score = json.loads((run_dir / "scores" / f"{cid}.json").read_text())
        c, f = score.get("correctness"), score.get("faithfulness")
        print(f"  [{cid:<25}] correctness={c:<7} faithfulness={f}  ({status})")

    write_report(run_dir, cases)
    print(f"\nDone. Report: {run_dir}/report.md")


if __name__ == "__main__":
    main()
