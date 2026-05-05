# Wikipedia QA agent

A Claude-powered agent that answers questions using Wikipedia.

For design rationale, eval results, and writeup, see [`WRITEUP.md`](./WRITEUP.md).

## Setup

```bash
pip install -r requirements.txt
echo "ANTHROPIC_API_KEY=..." > .env
```

## Run

Single question:

```bash
python agent.py "Who succeeded Walter Gropius as director of the Bauhaus?"
python agent.py -v "..."   # verbose: prints each turn's text + tool calls
```

Trajectories are saved to `trajectories/<timestamp>-<slug>.json`.

## Sample queries

Each demonstrates a different behavior surface — run any of these to see the agent in action.

```bash
# single-hop fact
python agent.py "In what year was the Eiffel Tower completed?"

# sequential multi-hop (one fact informs the next search)
python agent.py "Who succeeded Walter Gropius as director of the Bauhaus?"

# parallel multi-hop (multiple facts, then aggregation)
python agent.py "How many years apart were oganesson and tennessine first synthesized?"

# bad-premise — agent should correct the user
python agent.py "On the Titanic's third voyage, what was the iceberg called?"

# no-answer — agent should not fabricate
python agent.py "Who was Wikipedia's first president?"

# no-search-required — pure transformation, agent should answer directly
python agent.py "What is 47 times 23?"
```

## Eval suite

```bash
python -m evals.run                                  # main 51 (iterated against)
python -m evals.run --cases-dir evals/cases_holdout  # held-out 21 (untouched during prompt iteration)
python -m evals.run --cases-dir evals/cases_behavior # behavior probe 6 (orthogonal axis)
```

Eval runs are saved to `evals/runs/<timestamp>/` with `report.md`, per-case trajectories, and judge verdicts.
