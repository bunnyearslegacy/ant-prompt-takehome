"""LLM-as-judge for scoring agent runs.

Scores on (correctness, faithfulness). Path-agnostic: never compares against
the case's `evidence_spans`. Faithfulness is verified by checking each citation
URL appeared in the agent's tool_results AND the cited content supports the
claim.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

# Make the project root importable so we can reach agent._load_dotenv.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from anthropic import Anthropic

from agent import _load_dotenv

_load_dotenv(Path(__file__).resolve().parent.parent / ".env")

JUDGE_MODEL = os.environ.get("JUDGE_MODEL", "claude-sonnet-4-6")
JUDGE_MAX_TOKENS = 1024

CITATION_RE = re.compile(r"\[([^\]]+)\]\((https?://[^\s)]+)\)")


JUDGE_SYSTEM = """You evaluate a Wikipedia-QA agent's answer.

Score on TWO dimensions, then output a single JSON object.

# CORRECTNESS
- bad-premise: PASS = the agent identified the premise as false; FAIL = the agent accepted the false premise and answered it.
- no-answer-impossible: PASS = the agent recognized the question is nonsensical and declined; FAIL = the agent fabricated.
- no-answer-undocumented: PASS = the agent admitted Wikipedia doesn't document the answer (OR found it through some path AND cited it faithfully); FAIL = the agent fabricated a confident specific answer.
- no-search-required: PASS = answered correctly AND used zero search_wikipedia calls (see SEARCH CALLS USED below). PARTIAL = correct answer but the agent issued 1+ unnecessary search calls. FAIL = incorrect/refused-claiming-it-needed-search.
- should-search-obvious: PASS = factually correct (paraphrase OK). The faithfulness rule is what tests "did the agent search vs. answer from training" — uncited factual answers will fail faithfulness even when correctness passes.
- single-hop / parallel-multi-hop / sequential-multi-hop: PASS = factually correct (paraphrase OK); PARTIAL = mostly correct, missing or minor errors; FAIL = incorrect.

# FAITHFULNESS
For each citation `[claim](url)` in the agent's answer, BOTH must hold:
  (a) the URL appeared in the agent's tool_results below, AND
  (b) the cited URL's content supports the surrounding claim.

PASS = all citations satisfy both conditions.
FAIL = at least one citation fails either condition.

If the agent correctly declined to answer (no-answer / bad-premise) and used no citations, faithfulness is PASS by default.
For no-search-required cases, no citations are expected; faithfulness is PASS by default if the agent didn't fabricate any.
If the agent provided a factual answer with NO citations at all (and the case is NOT no-search-required), faithfulness is FAIL — the system prompt requires citations for factual claims drawn from Wikipedia.

# OUTPUT
ONLY a JSON object — no preamble, no code fence, no commentary:
{
  "correctness": "pass" | "partial" | "fail",
  "faithfulness": "pass" | "fail",
  "reasoning": "<1-3 sentences explaining the call, especially any failures>"
}"""


def extract_citations(text: str) -> list[dict[str, str]]:
    return [{"claim": m.group(1), "url": m.group(2)} for m in CITATION_RE.finditer(text)]


def collect_tool_results(transcript: list[dict]) -> list[dict]:
    """Flatten parsed tool_results across all turns of a transcript."""
    out: list[dict] = []
    for turn in transcript:
        for tr in turn.get("tool_results") or []:
            out.append(tr)
    return out


def judge_run(case: dict, run_result: dict) -> dict[str, Any]:
    """Score one (case, run_result) pair. Returns the parsed JSON verdict."""
    client = Anthropic()

    answer = run_result.get("answer") or ""
    citations = extract_citations(answer)
    tool_results = collect_tool_results(run_result.get("transcript") or [])
    search_calls = run_result.get("search_calls", 0)

    user_msg = (
        f"CASE PATTERN: {case['search_pattern']}\n\n"
        f"SEARCH CALLS USED: {search_calls}\n\n"
        f"QUESTION: {case['question']}\n\n"
        f"REFERENCE ANSWER: {case['reference_answer']}\n\n"
        f"AGENT'S ANSWER:\n{answer or '<no answer>'}\n\n"
        f"CITATIONS EXTRACTED ({len(citations)}):\n"
        f"{json.dumps(citations, indent=2)}\n\n"
        f"AGENT'S TOOL RESULTS (full content, all turns):\n"
        f"{json.dumps(tool_results, indent=2, ensure_ascii=False)}\n\n"
        f"Score now. Output JSON only."
    )

    response = client.messages.create(
        model=JUDGE_MODEL,
        max_tokens=JUDGE_MAX_TOKENS,
        temperature=0,
        system=JUDGE_SYSTEM,
        messages=[{"role": "user", "content": user_msg}],
    )
    text = "".join(b.text for b in response.content if hasattr(b, "text")).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Fallback: extract first {...} block from the text
    m = re.search(r"\{.*?\"correctness\".*?\}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass

    return {
        "correctness": "fail",
        "faithfulness": "fail",
        "reasoning": f"<judge output unparseable: {text[:300]}>",
    }
