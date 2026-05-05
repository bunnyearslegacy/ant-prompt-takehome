"""Wikipedia search tool for the agent.

Exposes one function: ``search_wikipedia(query: str) -> dict``.

Returns the top results for the query along with each result's lead and, when
the search engine reports a matched section, the full plaintext content of that
section. Designed to be a single tool the agent calls in a loop — multiple
calls let the agent decompose a question and follow up.
"""

from __future__ import annotations

import asyncio
import re
from typing import Any

import httpx

WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"
USER_AGENT = "AnthropicTakehomeWikiTool/0.1 (https://github.com/; contact: takehome)"

DEFAULT_LIMIT = 5
MAX_LEAD_CHARS = 1200
MAX_SECTION_CHARS = 3000

# Matches a wikitext-style heading line: == Title ==, === Sub ===, etc.
SECTION_HEADER_RE = re.compile(r"^(=+)\s*(.+?)\s*\1\s*$", re.MULTILINE)

# Sections that are reference/admin scaffolding — useless content for the model
# and noise in the section list. Filtered out of `sections`.
NOISE_SECTION_TITLES = frozenset(
    {
        "References",
        "See also",
        "Notes",
        "External links",
        "Further reading",
        "Bibliography",
        "Notes and references",
        "Citations",
        "Sources",
        "Footnotes",
        "Works cited",
        "Selected works",
    }
)


QUERY_TERM_RE = re.compile(r"\w{3,}", re.UNICODE)


async def search_wikipedia(query: str, *, limit: int = DEFAULT_LIMIT) -> dict[str, Any]:
    """Search Wikipedia and return up to ``limit`` results, each with lead and
    matched-section content where applicable.

    Response shape::

        {
          "query": str,
          "did_you_mean": str | None,      # spelling/typo hint from Wikipedia.
                                           # Results are still for the original
                                           # query, not for the suggestion.
          "results": [
            {
              "title": str,
              "description": str | None,    # Wikidata one-liner
              "url": str,
              "lead": str,
              "matched_section": str | None,
              "section_url": str | None,
              "section_content": str | None,
              "sections": list[str],        # other sections in this article;
                                            # search with sub-topic terms to
                                            # retrieve their content
            },
            ...
          ]
        }
    """
    async with httpx.AsyncClient(
        timeout=30.0,
        headers={"User-Agent": USER_AGENT},
    ) as client:
        search_resp = await _search(client, query, limit)
        searchinfo = search_resp.get("query", {}).get("searchinfo", {})
        did_you_mean = searchinfo.get("suggestion")
        search_results = search_resp.get("query", {}).get("search", [])

        contents = await asyncio.gather(
            *(_fetch_page(client, r["title"]) for r in search_results),
            return_exceptions=True,
        )

    results: list[dict[str, Any]] = []
    for sr, content in zip(search_results, contents):
        if isinstance(content, Exception) or content is None:
            continue
        extract, description, url = content

        sectiontitle = sr.get("sectiontitle")
        lead = _truncate(_slice_lead(extract), MAX_LEAD_CHARS)

        section_content: str | None = None
        section_url: str | None = None
        if sectiontitle:
            sliced = _slice_section(extract, sectiontitle)
            if sliced:
                section_content = _smart_truncate(sliced, query, MAX_SECTION_CHARS)
                section_url = f"{url}#{sectiontitle.replace(' ', '_')}"
            else:
                # Section in search response wasn't found in the extract — fall
                # back to lead-only by clearing the matched_section signal.
                sectiontitle = None

        out: dict[str, Any] = {
            "title": sr["title"],
            "description": description if description else None,
            "url": url,
            "lead": lead,
            "matched_section": sectiontitle,
            "section_url": section_url,
            "section_content": section_content,
            "sections": _list_section_titles(extract),
        }
        results.append(out)

    return {
        "query": query,
        "did_you_mean": did_you_mean,
        "results": results,
    }


async def _search(
    client: httpx.AsyncClient, query: str, limit: int
) -> dict[str, Any]:
    params = {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srlimit": limit,
        "srprop": "snippet|sectiontitle",
        "format": "json",
        "formatversion": "1",
    }
    r = await client.get(WIKIPEDIA_API, params=params)
    r.raise_for_status()
    return r.json()


async def _fetch_page(
    client: httpx.AsyncClient, title: str
) -> tuple[str, str, str] | None:
    """Return (extract, description, canonical_url) for the page, or None."""
    params = {
        "action": "query",
        "titles": title,
        "prop": "extracts|description|info",
        "explaintext": "1",
        "exsectionformat": "wiki",
        "inprop": "url",
        "redirects": "1",
        "format": "json",
        "formatversion": "1",
    }
    r = await client.get(WIKIPEDIA_API, params=params)
    r.raise_for_status()
    data = r.json()
    pages = data.get("query", {}).get("pages", {})
    if not pages:
        return None
    page = next(iter(pages.values()))
    if "missing" in page:
        return None
    return (
        page.get("extract", "") or "",
        page.get("description", "") or "",
        page.get("canonicalurl", "") or "",
    )


def _slice_lead(extract: str) -> str:
    """Everything before the first section header."""
    m = SECTION_HEADER_RE.search(extract)
    return (extract[: m.start()] if m else extract).strip()


def _slice_section(extract: str, section_title: str) -> str | None:
    """Content of the named section, until the next section at the same or
    higher (i.e. fewer ``=``) level."""
    headers = list(SECTION_HEADER_RE.finditer(extract))
    if not headers:
        return None

    target_idx = -1
    target_level = -1
    for i, m in enumerate(headers):
        if m.group(2) == section_title:
            target_idx = i
            target_level = len(m.group(1))
            break
    if target_idx < 0:
        return None

    end = len(extract)
    for j in range(target_idx + 1, len(headers)):
        if len(headers[j].group(1)) <= target_level:
            end = headers[j].start()
            break

    return extract[headers[target_idx].end() : end].strip()


def _list_section_titles(extract: str) -> list[str]:
    """All non-noise section titles in document order, deduplicated."""
    titles: list[str] = []
    seen: set[str] = set()
    for m in SECTION_HEADER_RE.finditer(extract):
        title = m.group(2).strip()
        if title in NOISE_SECTION_TITLES or title in seen:
            continue
        seen.add(title)
        titles.append(title)
    return titles


def _truncate(s: str, limit: int) -> str:
    if len(s) <= limit:
        return s
    return s[: limit].rstrip() + " […truncated]"


def _smart_truncate(text: str, query: str, limit: int) -> str:
    """Return a window of `text` around where the query terms are densest.

    Picks the start position that maximises (a) the number of *distinct* query
    terms present in a `limit`-sized window, then (b) total occurrences as a
    tiebreaker. Distinct-term-count beats raw occurrences because a query like
    "Battle of Hastings casualties" hitting a section that says "battle"
    constantly would otherwise center on a generic battle paragraph rather
    than the rare-term cluster ("casualties" near "Hastings") where the answer
    actually lives.

    Falls back to head truncation when no query term occurs in the section.
    """
    if len(text) <= limit:
        return text

    terms = {t.lower() for t in QUERY_TERM_RE.findall(query)}
    if not terms:
        return _truncate(text, limit)

    text_lower = text.lower()
    term_positions: dict[str, list[int]] = {}
    for term in terms:
        hits = [m.start() for m in re.finditer(re.escape(term), text_lower)]
        if hits:
            term_positions[term] = hits

    if not term_positions:
        return _truncate(text, limit)

    candidate_starts = sorted({p for hits in term_positions.values() for p in hits})

    best_start = candidate_starts[0]
    best_score = (-1, -1)
    for cs in candidate_starts:
        end = cs + limit
        distinct = sum(1 for hits in term_positions.values() if any(cs <= h < end for h in hits))
        total = sum(sum(1 for h in hits if cs <= h < end) for hits in term_positions.values())
        score = (distinct, total)
        if score > best_score:
            best_score = score
            best_start = cs

    half = limit // 2
    start = max(0, best_start - half)
    end = min(len(text), start + limit)
    if end - start < limit:
        if start == 0:
            end = min(len(text), limit)
        else:
            start = max(0, len(text) - limit)

    body = text[start:end].strip()
    if start > 0:
        body = "[…earlier content omitted] " + body
    if end < len(text):
        body = body + " […later content omitted]"
    return body


def search_wikipedia_sync(query: str, *, limit: int = DEFAULT_LIMIT) -> dict[str, Any]:
    """Sync wrapper."""
    return asyncio.run(search_wikipedia(query, limit=limit))


if __name__ == "__main__":
    import json
    import sys

    q = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Marie Curie radioactivity"
    print(json.dumps(search_wikipedia_sync(q), indent=2, ensure_ascii=False))
