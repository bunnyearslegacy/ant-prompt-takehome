# Eval results — 20260504-203219

## Overall

- **Cases:** 21
- **Correctness:** 18 pass + 2 partial / 21  (86% strict, 95% including partial)
- **Faithfulness:** 20 pass / 21  (95%)
- **Avg turns:** 3.0

## By pattern

| Pattern | n | correct% | faithful% | avg turns |
|---|---|---|---|---|
| bad-premise | 3 | 100% | 100% | 2.0 |
| no-answer-impossible | 2 | 100% | 100% | 1.0 |
| no-answer-undocumented | 2 | 100% | 100% | 4.0 |
| parallel-multi-hop | 4 | 75% | 100% | 2.8 |
| sequential-multi-hop | 5 | 80% | 80% | 4.6 |
| single-hop | 5 | 80% | 100% | 2.4 |

## Failures

### holdout-parallel-003: How many meters deeper is Lake Tanganyika than the Caspian Sea at their maximum depths?
- pattern: `parallel-multi-hop` · turns: 5 · correctness: **partial** · faithfulness: **pass**
- judge: The agent provided the correct answer (445 m difference, with 1,470 m for Lake Tanganyika and 1,025 m for the Caspian Sea) but explicitly stated it could not verify these figures from its retrieved content and declined to assert them confidently. This is technically a no-answer-undocumented situation where the agent admitted it couldn't find the specific values in the returned content, which is partially correct behavior, but the agent did mention the commonly cited values. The citations used point to URLs that appeared in tool results, so faithfulness passes.

### holdout-sequential-004: In what U.S. state was the aviator born for whom the world's tallest uninterrupted waterfall is named?
- pattern: `sequential-multi-hop` · turns: 8 · correctness: **partial** · faithfulness: **fail**
- judge: The agent correctly identified Missouri as the likely answer but hedged extensively without confirming it, making it only a partial pass. The citation to the Jimmie Angel Wikipedia article is real and appeared in tool results, but the cited content does not include the birthplace/state information (the 'Early life' section content was never retrieved), so the citation does not actually support the birthplace claim, failing faithfulness.

### holdout-single-003: In what month and year did Hannes Meyer become director of the Bauhaus, succeeding Walter Gropius?
- pattern: `single-hop` · turns: 2 · correctness: **fail** · faithfulness: **pass**
- judge: The agent answered April 1928, citing the Hinnerk Scheper Wikipedia article which states '1 April 1928,' but the reference answer is February 1928. While the citation is faithful to the Wikipedia source used, the answer is factually incorrect per the reference.
