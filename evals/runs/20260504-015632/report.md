# Eval results — 20260504-015632

## Overall

- **Cases:** 6
- **Correctness:** 6 pass + 0 partial / 6  (100% strict, 100% including partial)
- **Faithfulness:** 5 pass / 6  (83%)
- **Avg turns:** 1.3

## By pattern

| Pattern | n | correct% | faithful% | avg turns |
|---|---|---|---|---|
| no-search-required | 3 | 100% | 100% | 1.0 |
| should-search-obvious | 3 | 100% | 67% | 1.7 |

## Failures

### should-search-002: What is the capital city of France?
- pattern: `should-search-obvious` · turns: 1 · correctness: **pass** · faithfulness: **fail**
- judge: The agent correctly identified Paris as the capital of France, but provided no citations. For should-search-obvious cases, the agent is expected to search Wikipedia and cite the source rather than relying on uncited common knowledge.
