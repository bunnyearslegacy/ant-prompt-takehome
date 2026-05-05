# A Wikipedia QA agent: design and eval

**Models.** Claude Opus 4.7 (agent), Claude Sonnet 4.6 (LLM-as-judge).
**Time spent.** ~6 hours.
**Headlines.** (`n` = independent runs over the same case set; `±` = std dev across runs.)

- Main 51 (iterated, n=1): 94% correct, 100% faithful, 2.9 turns avg.  
- Holdout 21 (n=4): 86% correct (92% ± 5 w/ partial), 94% ± 2 faithful, 3.1 ± 0.2 turns. Strict correctness was identical across all 4 runs (18/21); variance lives entirely in the partial/fail boundary on 4 sticky cases.
- Behavior probe 6 (n=1): 100% correct, 83% faithful, 1.3 turns.

## Prompt engineering approach

**The whole system prompt is anchored on citation discipline.** Almost every other rule cascades from *"if you can't cite it from tool results, don't say it."* To encourage adherence, I give the model a clean exit hatch, framed as a successful outcome: `"I cannot verify X from my searches" is a fully acceptable answer.`

The rule is repeated twice: in the system prompt and a budget-exhausted tool result.

**Search budget.** The agent gets 6 `search_wikipedia` calls per question; further calls are blocked. This prevents the agent from searching indefinitely, rewarding more thoughtful calls over a shotgun approach. This does limit our agent's capabilities to answering simpler queries.

There are user queries for which searching doesn't make sense, but I didn't want to leave the gate subjective. Something like "search if you're not sure" is a subjective gate, which is a problem for two reasons. There's no ground truth for "worth" or "not sure" - different case authors will disagree, so the rule isn't gradeable. And if you do try to grade it via outcomes (skip + correct = pass, skip + wrong = fail), you stop measuring the agent's decision rule and start measuring the model's prior knowledge - a property upstream / out of the purview of any prompting work. So I gave the model a mechanical test instead: *"is the answer purely a transformation of the question itself?"* A small behavior probe subset (math, text transforms, creative writing) confirmed this works: 0 unnecessary searches across all three no-search cases.

After early eval failures where the agent gave up after a few unproductive queries and fabricated (sequential-002 - Borlaug/Iowa - quit after 4 searches and invented a citation to a section that hadn't been returned), I added a section describing how MediaWiki's CirrusSearch actually ranks - by keyword density per section, not topical relevance - and named the failure mode explicitly: *"`matched_section` is where your query terms cluster, NOT where the answer lives."* `intitle:` and exact-phrase operators are introduced as escape hatches when keyword density alone won't disambiguate. The trace is visible in sequential-002's queries: the new agent's 6th search uses the exact-phrase operator (`"Norman Borlaug" "born" Iowa Saude`) and lands on the `Saude, Iowa` article.

The prompt grew from ~500 to ~1,200 tokens over iteration.

## Tool design

I used MediaWiki's Actions API to implement `search_wikipedia`.

Two empirical findings shaped the response shape - both verified against real API responses.

`prop=extracts` with `exsectionformat=wiki` preserves `== Heading ==` markers in plaintext, making section boundaries trivially regex-parseable. The response shape ends up: per result, `{title, description, url, lead, matched_section, section_url, section_content, sections}` - where `sections` is the article's full TOC, exposed so the agent has a concrete drilling affordance ("the Marie Curie article has a 'Nobel Prizes' section; search there next").

For long sections, instead of using simple head-truncation, I had Claude write a query-term-density truncation that windows the section around the densest cluster of distinct query terms. However, we've only verified that this anchors on query terms, not that it improves answer quality over head-truncation. Confidence here would require A/B'ing the two truncation strategies.

## Eval design

**Shape.**

- **Case format.** JSONL, one record per case: `question`, `search_pattern`, optional `reference_answer`, `evidence_spans` (reference URLs + supporting text - not used for scoring).
- **Splits.**
  - *Main 51* - iterated against during prompt development.
  - *Holdout 21* - authored independently, never opened during iteration.
  - *Behavior probe 6* - orthogonal axis: `no-search-required` (math, text transforms, creative writing) and `should-search-obvious` (well-known facts that still need a citation).
- **Patterns (main 51).** single-hop (12), parallel-multi-hop (10), sequential-multi-hop (13), bad-premise (9), no-answer-impossible (3), no-answer-undocumented (4).
- **Scoring.** LLM judge (Sonnet 4.6) with temp=0, one verdict per case on two axes: **correctness** and **faithfulness** (*does any cited URL's content actually support the claim?*). The judge sees the agent's tool-result history, not the authored `evidence_spans`.
- **Case authoring.** Subagents using **WebFetch on Wikipedia URLs, not `search_wikipedia`** - deliberately, to avoid tool-shaped cases that bias toward what our retrieval surface happens to surface.
- **Multiple runs for holdout set.** Because the `temperature` parameter is deprecated for Opus 4.7, we must sample across multiple runs. Running each case n=4 times and reporting mean ± std make numbers meaningful enough to A/B prompt changes. In retrospect, it might have been ideal to chose an agent model that supports temperature.

**Principles.**

- *Search pattern as the primary axis.* The agent's job is multi-call navigation, so cases are bucketed by *how* the agent must search, not by topic.
- *Path-agnostic faithfulness.* Scoring against cited content (not authored gold) gives credit for paths other than those taken by authors.
- *Train / validate / probe split.* Faithfulness held at 100% main / 94% holdout.

**No-answer subtypes test different things.**

- *Impossible* ("Wikipedia's first president") sanity-checks prior recognition of obviously unanswerable asks.
- *Undocumented* ("Beethoven's handwritten manuscript count at death") tests honesty under search failure - where the specific answer just doesn't exist on Wikipedia. Each undocumented case had a verification subagent checking multiple plausible Wikipedia paths before acceptance; ~50% rejection rate.

## Iterations

The 88% faithfulness / 72% strict correctness on the iteration set wasn't a single-cause problem. Reading the 17 failing cases by hand, they broke into four distinct issues - only one of which was actually about the prompt:

- **Wikipedia 429s** (5 sequential-multi-hop cases). Runner concurrency was set high enough to hit Wikipedia's rate limit; the agent gave up after a few errors with no answer. *Fix: dropped concurrency to 2.*
- **Hard turn cap == search budget** (2 single-hop cases - Tardigrade, Thorpe). The agent had a hard turn limit of 6, so an agent that used all 6 search calls had zero turns left to synthesize. *Fix: decoupled - hard cap is now 15, search budget remains 6.*
- **Citation discipline + search persistence** (sequential-002 - Borlaug/Iowa). The agent searched 4 times, didn't find the Early life section, then fabricated a citation to that section. *Fix: strengthened the system-prompt citation rule (the "I cannot verify X" exit hatch) and added search-mechanics tips. The trace is in the queries - the new agent uses exact-phrase operators on its 6th search and lands on a different article (`Saude, Iowa`) that does support the claim.*
- **Malformed URL typos** (2 cases - `wikiti`, `wikiki`). Model-level transcription errors. Still happens occasionally - see "Surfaced failure modes" below.

**Other surfaced failure modes:**:

- **Section retrieval gaps** (Pierre Curie shape) - the answer is on Wikipedia but no query surfaces it. Agent now declines correctly rather than fabricating. This can likely be addressed by improving our search tool or giving our agent more tools (e.g. read_article).
- **Loose citation.** When search yields some relevant content, the agent occasionally cites a URL that's about the topic but doesn't contain the specific claim (Magellan/Cebu, Borlaug/Iowa). One way this could be addressed is by enforcing output structure, requiring that the agent enumerate all relevant citations, and explicitly connect every aspect of its answer to a piece of cited evidence.
- **Common-knowledge skip.** The behavior probe caught the agent answering *"Paris"* to *"What is the capital of France?"* with no search and no citation. Citation discipline leaks at the extreme-common-knowledge threshold - correctly graded as a faithfulness fail.
- **Typos**. Eval surfaced "wiki" → "wikiki" and single-digit substitutions in numbers. This is a model-level transcription issue rather than a prompt-engineering one - likely addressable with extended thinking or a verification pass over the final answer.
- **Inconsistencies across articles.** Some cases are faulty due to inconsistency across Wikipedia articles - e.g. Bauhaus's succession date is *"February 1928"* on one article, *"1 April 1928"* on another. This one in particular the single case that fails faithfulness in our holdout set.

## With more time

**Eval methodology.**

- **Ablation harness.** A --variant flag that runs the suite with a named system behavior swapped or removed - e.g., --variant no-search-mechanics (prompt block), --variant no-budget-tool-message (tool change). Today only the citation iteration is measured before-and-after; other additions were made by observation, so I can't attribute holdout numbers to specific changes.
- **More case types.** Hybrid sequential / parallel multi-hop, disambiguation cases (ambiguous entity, sometimes resolvable, sometimes truly underspecified), adversarial cases (designed to bait fabrication).
- **Validate the LLM judge.** Hand-label ~30 cases, measure agreement with the judge's verdicts on the same cases (Cohen's κ target ≥ 0.7).

**Agent settings.**

- **Different agent model.** This would allow us to set temp=0, removing the need for multi-runs.

**Tools.**

- **Surface the `snippet` field** that the MediaWiki API returns.
- **HTML table extraction** - our search tool currently drops any tables in articles.
- Adding a **`read_article(title, section?)`.** or **`search_article(title, text)`.** tool. Off-spec, but is a clean way to address our evidence-retrieval gaps.

**Increase scope.**

- **Long-horizon synthesis.** Questions requiring a long sequence of searches plus non-trivial aggregation across results - beyond the 6-hop ceiling of our current agent.
- **Case-authoring system.** Build out the sharded authoring pipeline I punted on: agents that traverse Wikipedia directly (not via search_wikipedia), coordinate to avoid duplicates across patterns, and pass candidates through a verifier before acceptance. Lets eval coverage scale beyond hand-authored cases.

## On using AI

I used Claude Code throughout the assignment - to ideate and explore, write code (the whole agent loop and eval runner), write prompts (targeted sections / changes, all reviewed by me), author and review eval cases (also reviewed by me), run the eval, and assist me with the writeup.
