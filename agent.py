"""Agent loop for the Wikipedia QA system.

Single-tool agent: model uses ``search_wikipedia`` until it has enough to
answer, then writes a cited response.

Prompt caching:
  - System prompt: cached (stable across all questions).
  - Tool definition: cached (stable).
  - Most recent tool_result block in the running message list: cached, so
    subsequent turns within one question's loop don't re-process earlier
    tool outputs.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from anthropic import Anthropic

from wikipedia import search_wikipedia_sync

TRAJECTORIES_DIR = Path(__file__).parent / "trajectories"


def _load_dotenv(path: str | Path = ".env") -> None:
    """Minimal .env loader; doesn't override variables already in the environment."""
    p = Path(path)
    if not p.exists():
        return
    for raw in p.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(Path(__file__).parent / ".env")

MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-opus-4-7")
MAX_TURNS = 15  # safety stop; the meaningful limit is SEARCH_BUDGET
SEARCH_BUDGET = 6  # max search_wikipedia calls per question
MAX_TOKENS = 4096
EXTENDED_THINKING = bool(os.environ.get("EXTENDED_THINKING", True))
THINKING_EFFORT = os.environ.get("THINKING_EFFORT", "high")

BUDGET_EXHAUSTED_MESSAGE = (
    "Search budget exhausted (6/6 search_wikipedia calls used). "
    "You must answer the question with the evidence you have already gathered. "
    "If your evidence is insufficient to give a confident, fully-cited answer, "
    "say what you don't know rather than fabricating. Do NOT issue further "
    "search calls — they will return this same message."
)


SYSTEM_PROMPT = """\
You are a helpful assistant that answers questions using English Wikipedia. \
You access Wikipedia through the `search_wikipedia` tool.

# Strategy

**When to search vs. not.** Use search_wikipedia for any question whose \
answer requires information about the world — people, places, events, \
dates, definitions, statistics — EVEN if the answer feels obvious from \
training. The world changes, and you owe the user a verifiable citation \
for factual claims. Don't search when the answer is purely a transformation \
of the question itself: arithmetic on given numbers, rewriting given text, \
abstract logical reasoning, or creative writing. The test: does the answer \
require information that isn't in the question? If yes, search. If no, \
answer directly.

**Search budget: 6 search_wikipedia calls per question.** Plan your searches \
before issuing them — don't burn budget on trial-and-error. After 6 calls, \
further searches are blocked and return a budget-exhausted message; at that \
point you must answer with what you have, or say what you cannot verify.

**Plan before searching.** For multi-hop questions ("Who directed the film \
that won Best Picture the year X was born?"), identify the steps and search \
them in sequence, using each answer to inform the next query. Don't try to \
answer a multi-hop question with one search.

**One section per article per call.** Each search returns the single section \
the engine considered the strongest match for your query. To explore other \
sections of the same article, issue a new search with terms targeting that \
section — the `sections` field on each result tells you what other sections \
exist in that article.

**Stop when you have the answer.** After each result, ask: "Do I have enough \
verified information to answer fully and accurately?" If yes, answer. If no, \
state to yourself what's missing and search for it.

# How the search ranks results

The tool uses Wikipedia's CirrusSearch, which is keyword-based. Two \
consequences you must internalize:

1. **`matched_section` shows where your query terms cluster, NOT where the \
answer lives.** A search like "Galileo Galilei born Pisa" matches whichever \
section of Galileo's article has the densest occurrences of those words — \
which is often a section about his scientific work (because his name \
appears most there), not his biography. The matched section can be a red \
herring even when you've reached the right article.

2. **More terms ≠ better.** Adding common words to a query (e.g. \
"physicist", "scientist", "born", "early life") can BACKFIRE: it boosts \
the rank of sections that mention those generic terms a lot, demoting the \
section you actually want.

**Query construction tactics:**

- **Use distinctive terms** — terms that uniquely appear in the section you \
want, not generic terms about the subject. To find a scientist's birth \
city, search for distinctive content of their early-life section (e.g. \
names of family members, schools attended, specific dates) rather than \
"X born".
- **Try `intitle:"Article Title"`** to constrain results to a specific \
article when you know the article you want.
- **Try `"exact phrases"` in quotes** when you can guess phrasing that \
likely appears verbatim (e.g. `"was born in"` near a known date).
- **If a search keeps surfacing the same wrong section**, change the \
keywords — repeating similar queries will hit the same ranking.

# Recovering from search that won't produce

Sometimes a fact exists in Wikipedia but no keyword query will surface it \
through this tool's section ranking. When 2-3 targeted searches with \
distinctive terms fail to surface the specific fact you need:

- DO NOT fall back to your prior knowledge.
- DO NOT cite a URL hoping its content contains the fact.
- DO say something like: "Wikipedia's article on X exists, but my searches \
did not surface the specific [fact]. I cannot verify it from my retrieved \
content."

# Citations — strict rules

For factual claims drawn from Wikipedia, cite the URL the tool actually \
returned, in this format:

  [Article title — Section name](url)        when from a matched section
  [Article title](url)                       when from the lead

Tasks that don't involve external facts (arithmetic, text transformation, \
creative writing) don't need citations.

**Hard rules — violations make your answer untrustworthy:**

1. **Verbatim URLs only.** Copy URLs verbatim from tool results. The URL must \
appear character-for-character in tool results.

2. **The cited URL's content must contain the specific fact you cite.** \
Do NOT cite an article URL just because it's "about" the topic — the \
specific claim near the citation must be supported by content the tool \
returned to you for that URL.

3. **No prior-knowledge fabrication.** If you "know" an answer from \
training but the tool didn't return content stating it, do not cite \
anything. Either search again with distinctive terms, or say you can't \
verify it.

4. **`did_you_mean` is a hint, not a rewrite.** When set, the results are \
still for your original query — Wikipedia is just suggesting an alternative. \
Re-search with the suggestion only if your query looks like a typo.

# Output

Answer concisely and directly. Place citations inline at the end of each \
factual claim. End with a "Sources" section listing the unique URLs you \
cited. If you cannot answer faithfully, say so — "I don't know" or "I \
cannot verify X from my searches" is a fully acceptable answer.\
"""


TOOL_DEFINITION = {
    "name": "search_wikipedia",
    "description": (
        "Search English Wikipedia and return up to 5 ranked results.\n\n"
        "Response fields:\n"
        "- query: the query you sent (echoed back).\n"
        "- did_you_mean: a spelling/typo suggestion, or null. Results are "
        "still for your ORIGINAL query, not the suggestion.\n"
        "- results: a list of up to 5 articles. Each result has:\n"
        "  - title, description, url\n"
        "  - lead: the article's opening summary (always present)\n"
        "  - matched_section: the section name where the engine identified "
        "the strongest match, or null if matched in the lead\n"
        "  - section_url: URL to the matched section, or null\n"
        "  - section_content: full plaintext of the matched section, or null. "
        "Long sections are truncated, with markers showing where content was "
        "omitted; the truncation is anchored around your query terms.\n"
        "  - sections: list of other section names in this article. Use "
        "these to plan follow-up searches that target a specific section.\n\n"
        "Each call returns at most ONE section per article (the strongest "
        "match). To get a different section of the same article, issue a "
        "follow-up search with terms targeting that section."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The Wikipedia search query.",
            }
        },
        "required": ["query"],
    },
}


def _system_blocks() -> list[dict[str, Any]]:
    """System prompt with cache_control on the last (only) text block."""
    return [
        {
            "type": "text",
            "text": SYSTEM_PROMPT,
            "cache_control": {"type": "ephemeral"},
        }
    ]


def _tool_blocks() -> list[dict[str, Any]]:
    """Tool definitions with cache_control on the last tool."""
    return [{**TOOL_DEFINITION, "cache_control": {"type": "ephemeral"}}]


def _readable_tool_results(tool_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Inline-parse tool_result JSON strings for readable trajectories."""
    out = []
    for tr in tool_results:
        rec = {k: v for k, v in tr.items() if k != "cache_control"}
        content = rec.get("content")
        if isinstance(content, str) and not rec.get("is_error"):
            try:
                rec["content"] = json.loads(content)
            except json.JSONDecodeError:
                pass
        out.append(rec)
    return out


def _save_trajectory(result: dict[str, Any]) -> Path:
    """Persist a run's full state to trajectories/ for inspection."""
    TRAJECTORIES_DIR.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    slug = re.sub(r"[^a-z0-9]+", "-", result["question"].lower()).strip("-")[:60] or "query"
    path = TRAJECTORIES_DIR / f"{ts}-{slug}.json"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    return path


def _strip_user_cache_controls(messages: list[dict[str, Any]]) -> None:
    """Remove cache_control from prior user-message content blocks in place."""
    for msg in messages:
        if msg.get("role") != "user":
            continue
        content = msg.get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if isinstance(block, dict):
                block.pop("cache_control", None)


def _execute_tool_call(tool_use: Any) -> dict[str, Any]:
    """Run a single tool_use block and return a tool_result dict."""
    if tool_use.name == "search_wikipedia":
        try:
            result = search_wikipedia_sync(tool_use.input["query"])
            return {
                "type": "tool_result",
                "tool_use_id": tool_use.id,
                "content": json.dumps(result, ensure_ascii=False),
            }
        except Exception as e:  # pragma: no cover — surfaces to model
            return {
                "type": "tool_result",
                "tool_use_id": tool_use.id,
                "content": f"Tool error: {type(e).__name__}: {e}",
                "is_error": True,
            }
    return {
        "type": "tool_result",
        "tool_use_id": tool_use.id,
        "content": f"Unknown tool: {tool_use.name}",
        "is_error": True,
    }


def run_agent(
    question: str,
    *,
    max_turns: int = MAX_TURNS,
    search_budget: int = SEARCH_BUDGET,
    model: str = MODEL,
    verbose: bool = False,
) -> dict[str, Any]:
    """Run the agent loop on a single question."""
    client = Anthropic()
    messages: list[dict[str, Any]] = [{"role": "user", "content": question}]
    transcript: list[dict[str, Any]] = []
    stop_reason = None
    response = None
    search_count = 0

    extra: dict[str, Any] = {}
    if EXTENDED_THINKING:
        extra["thinking"] = {"type": "adaptive"}
        extra["output_config"] = {"effort": THINKING_EFFORT}

    for turn in range(max_turns):
        response = client.messages.create(
            model=model,
            max_tokens=MAX_TOKENS,
            system=_system_blocks(),
            tools=_tool_blocks(),
            messages=messages,
            **extra,
        )
        stop_reason = response.stop_reason

        turn_record: dict[str, Any] = {
            "turn": turn,
            "stop_reason": stop_reason,
            "usage": response.usage.model_dump(),
            "content": [b.model_dump() for b in response.content],
            "tool_results": None,
        }

        # Echo assistant turn back into messages.
        messages.append({"role": "assistant", "content": response.content})

        if stop_reason == "tool_use":
            tool_uses = [b for b in response.content if b.type == "tool_use"]
            tool_results = []
            for tu in tool_uses:
                if tu.name == "search_wikipedia" and search_count >= search_budget:
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tu.id,
                        "content": BUDGET_EXHAUSTED_MESSAGE,
                    })
                else:
                    if tu.name == "search_wikipedia":
                        search_count += 1
                    tool_results.append(_execute_tool_call(tu))
            turn_record["tool_results"] = _readable_tool_results(tool_results)
            # Only the most-recent tool_result gets cache_control — Anthropic
            # caps each request at 4 breakpoints (system + tool + ours = 3).
            # Older cache entries persist on the server and still hit via
            # prefix matching, so dropping the old markers is safe.
            _strip_user_cache_controls(messages)
            if tool_results:
                tool_results[-1]["cache_control"] = {"type": "ephemeral"}
            messages.append({"role": "user", "content": tool_results})

        transcript.append(turn_record)
        if verbose:
            _log_turn(turn_record)

        if stop_reason == "tool_use":
            continue

        # Any non-tool_use stop_reason ends the loop.
        break

    final_text = ""
    if response is not None:
        final_text = "".join(b.text for b in response.content if b.type == "text")

    result = {
        "question": question,
        "answer": final_text,
        "stop_reason": stop_reason,
        "turns": len(transcript),
        "search_calls": search_count,
        "model": model,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "transcript": transcript,
    }
    result["trajectory_path"] = str(_save_trajectory(result))
    return result


def _log_turn(turn: dict[str, Any]) -> None:
    """Pretty-print a turn for verbose mode."""
    print(f"\n── turn {turn['turn']} ── stop={turn['stop_reason']}")
    u = turn["usage"]
    print(
        f"   tokens: in={u.get('input_tokens')} out={u.get('output_tokens')} "
        f"cache_read={u.get('cache_read_input_tokens')} "
        f"cache_create={u.get('cache_creation_input_tokens')}"
    )
    for block in turn["content"]:
        if block["type"] == "text":
            text = block["text"].strip()
            if text:
                print(f"   text: {text[:300]}{'…' if len(text) > 300 else ''}")
        elif block["type"] == "tool_use":
            print(f"   tool_use: search_wikipedia({block['input']['query']!r})")


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("usage: python agent.py [-v] '<question>'", file=sys.stderr)
        sys.exit(2)

    verbose = False
    args = sys.argv[1:]
    if args and args[0] in ("-v", "--verbose"):
        verbose = True
        args = args[1:]
    question = " ".join(args)

    out = run_agent(question, verbose=verbose)
    print("\n" + "=" * 70)
    print(out["answer"])
    print("=" * 70)
    print(f"  turns={out['turns']} searches={out['search_calls']} stop={out['stop_reason']}")
    print(f"  trajectory: {out['trajectory_path']}")
