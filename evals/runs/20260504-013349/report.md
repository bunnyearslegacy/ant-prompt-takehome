# Eval results — 20260504-013349

## Overall

- **Cases:** 21
- **Correctness:** 17 pass + 1 partial / 21  (81% strict, 86% including partial)
- **Faithfulness:** 21 pass / 21  (100%)
- **Avg turns:** 3.8

## By pattern

| Pattern | n | correct% | faithful% | avg turns |
|---|---|---|---|---|
| bad-premise | 3 | 100% | 100% | 2.7 |
| no-answer-impossible | 2 | 100% | 100% | 1.5 |
| no-answer-undocumented | 2 | 100% | 100% | 5.5 |
| parallel-multi-hop | 4 | 75% | 100% | 2.8 |
| sequential-multi-hop | 5 | 80% | 100% | 5.2 |
| single-hop | 5 | 60% | 100% | 4.0 |

## Failures

### holdout-parallel-003: How many meters deeper is Lake Tanganyika than the Caspian Sea at their maximum depths?
- pattern: `parallel-multi-hop` · turns: 5 · correctness: **partial** · faithfulness: **pass**
- judge: The agent correctly found Lake Tanganyika's maximum depth (1,471 m) and cited it properly, but failed to retrieve the Caspian Sea's maximum depth and therefore could not compute the difference. The answer is partial because one of the two required data points was found correctly, but the final answer (the depth difference) was not provided. The single citation used is valid and supported by the tool results.

### holdout-sequential-004: In what U.S. state was the aviator born for whom the world's tallest uninterrupted waterfall is named?
- pattern: `sequential-multi-hop` · turns: 8 · correctness: **no-answer-undocumented** · faithfulness: **pass**
- judge: The agent correctly identified Angel Falls and Jimmie Angel but was unable to retrieve the 'Early life' section of the Jimmie Angel article containing his birth state (Missouri). Rather than fabricating an answer, the agent admitted it could not confirm the birth state from retrieved content, which counts as a pass for the no-answer-undocumented pattern. The citations used are valid URLs that appeared in tool results and support the claims made.

### holdout-single-002: From what height (in feet) did the two regents and their secretary fall during the 1618 Defenestration of Prague, and survive?
- pattern: `single-hop` · turns: 8 · correctness: **fail** · faithfulness: **pass**
- judge: The agent failed to provide the correct answer of 70 feet, admitting it could not find the specific height from its search results. The reference answer is 70 feet, which the agent did not supply. Since the agent declined to guess and made no false citation, faithfulness is pass by default.

### holdout-single-003: In what month and year did Hannes Meyer become director of the Bauhaus, succeeding Walter Gropius?
- pattern: `single-hop` · turns: 2 · correctness: **fail** · faithfulness: **pass**
- judge: The reference answer states February 1928, but the agent answered April 1928. The Hinnerk Scheper Wikipedia article does say '1 April 1928,' so the agent faithfully cited its source, but the answer conflicts with the reference answer of February 1928, making it incorrect.
