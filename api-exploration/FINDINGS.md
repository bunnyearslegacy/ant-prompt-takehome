# API exploration findings

Tested whether sub-topic queries surface dedicated topical sub-articles whose leads
serve as section-level summaries. Mixed results.

## Queries run
All against `/w/api.php` with `generator=search`, `prop=extracts|description|info`,
`exintro=1`, `explaintext=1`, `gsrlimit=5`. See `*.json` files.

## What worked

**Obama sub-topics** — sub-articles exist and search finds them:
- `"Barack Obama presidency"` → #1 `Presidency of Barack Obama`
- `"Barack Obama early life"` → #1 `Early life and career of Barack Obama`

Pattern: the entity is prominent enough that Wikipedia editors spun off dedicated
pages for major life phases / aspects, each with its own lead.

## What didn't work

**Marie Curie sub-topics** — no sub-articles, and main article gets demoted:
- `"Marie Curie early life"` → #1 **Pierre Curie**, #2 Marie Curie
- `"Marie Curie radioactivity"` → #1 Pierre Curie, #2 Marie Curie, #4 Induced radioactivity

Two failures compounding:
1. No "Early life of Marie Curie" article exists — the content lives as a *section*
   within the main article, not reachable via search of the section name.
2. MediaWiki search is keyword-based, not entity-aware. Adding "early life" to
   "Marie Curie" doesn't model the subject-aspect relationship — it just shifts
   keyword density, and Pierre's article apparently scores higher.

## Implications for the agent design

1. **The "multi-search via sub-topic" strategy is unreliable** for entities not
   prominent enough to have spawned sub-articles. We can't count on it to handle
   "tell me more about X" queries in general.
2. **Sub-topic queries can actively degrade results** by demoting the correct
   entity below related entities with stronger keyword overlap.
3. **Lead-only is insufficient** for any query needing detail beyond the article
   summary, when no relevant sub-article exists. The content is on Wikipedia,
   just not in the lead and not in a separate page.

This pushes back toward either:
- Adding a `read_article(title)` tool (literal spec violation, but solves the gap)
- Returning more than just `exintro` for the top result when the query strongly
  matches a single entity
- Living with the limitation and demonstrating it honestly in the eval suite

## Eval implications

Test cases should include:
- Entity with rich sub-articles (Obama, Lincoln) — agent should chain searches
- Entity without sub-articles (Marie Curie) — exposes the lead-only limit
- Sub-topic queries where keyword shift demotes the right answer — tests whether
  the agent recognizes a bad result and recovers
