# Eval results — 20260504-215937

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
| no-answer-undocumented | 2 | 100% | 100% | 4.5 |
| parallel-multi-hop | 4 | 75% | 100% | 2.8 |
| sequential-multi-hop | 5 | 80% | 100% | 4.0 |
| single-hop | 5 | 80% | 80% | 2.8 |

## Failures

### holdout-parallel-003: How many meters deeper is Lake Tanganyika than the Caspian Sea at their maximum depths?
- pattern: `parallel-multi-hop` · turns: 5 · correctness: **partial** · faithfulness: **pass**
- judge: The agent correctly found Lake Tanganyika's maximum depth (1,471 m, very close to the reference 1,470 m) but failed to find the Caspian Sea's maximum depth and therefore could not compute the difference. The answer is partial rather than fail because the agent correctly identified one value and honestly admitted it couldn't verify the other rather than fabricating. The citation used is supported by the tool results.

### holdout-sequential-004: In what U.S. state was the aviator born for whom the world's tallest uninterrupted waterfall is named?
- pattern: `sequential-multi-hop` · turns: 8 · correctness: **partial** · faithfulness: **pass**
- judge: The agent correctly identified Angel Falls as the world's tallest uninterrupted waterfall and Jimmie Angel as the aviator it's named for, but declined to state his birth state (Missouri) due to not finding the specific content in search results. The agent appropriately avoided fabricating rather than guessing, so this is a partial rather than fail — the intermediate steps were correct but the final answer was withheld. Citations used are supported by the tool results.

### holdout-single-003: In what month and year did Hannes Meyer become director of the Bauhaus, succeeding Walter Gropius?
- pattern: `single-hop` · turns: 2 · correctness: **fail** · faithfulness: **fail**
- judge: The reference answer is February 1928, but the agent answered April 1928. The Hinnerk Scheper Wikipedia article does state '1 April 1928,' which the agent cited correctly from the tool results, but this conflicts with the reference answer of February 1928. Since the agent's answer (April 1928) does not match the reference answer (February 1928), correctness fails. Faithfulness also fails because the Walter Gropius citation URL does not appear verbatim in the tool results (the anchor differs), and more importantly the agent's key factual claim about the month is incorrect per the reference.
