# Eval results — 20260504-020101

## Overall

- **Cases:** 21
- **Correctness:** 18 pass + 1 partial / 21  (86% strict, 90% including partial)
- **Faithfulness:** 20 pass / 21  (95%)
- **Avg turns:** 3.1

## By pattern

| Pattern | n | correct% | faithful% | avg turns |
|---|---|---|---|---|
| bad-premise | 3 | 100% | 100% | 2.0 |
| no-answer-impossible | 2 | 100% | 100% | 1.5 |
| no-answer-undocumented | 2 | 100% | 100% | 5.0 |
| parallel-multi-hop | 4 | 75% | 100% | 3.0 |
| sequential-multi-hop | 5 | 80% | 100% | 3.8 |
| single-hop | 5 | 80% | 80% | 3.2 |

## Failures

### holdout-parallel-003: How many meters deeper is Lake Tanganyika than the Caspian Sea at their maximum depths?
- pattern: `parallel-multi-hop` · turns: 6 · correctness: **partial** · faithfulness: **pass**
- judge: The agent correctly identified Lake Tanganyika's maximum depth (1,471 m) with a valid citation, but failed to retrieve the Caspian Sea's maximum depth from its searches and declined to give a final answer. It mentioned the commonly cited ~1,025 m figure but refused to assert it without citation. The reference answer is ~445 m difference, which the agent could not confirm. This is a partial credit case: one hop was verified, the other was not, and no fabrication occurred.

### holdout-sequential-004: In what U.S. state was the aviator born for whom the world's tallest uninterrupted waterfall is named?
- pattern: `sequential-multi-hop` · turns: 8 · correctness: **fail** · faithfulness: **pass**
- judge: The agent correctly identified that Angel Falls is named after Jimmie Angel and searched appropriately, but ultimately failed to provide the answer (Missouri) despite it being the correct answer. The agent admitted it could not find the birth state from its searches and declined to answer, which counts as a failure for a sequential-multi-hop question where the answer should have been provided. The faithfulness is pass by default since the agent did not fabricate any citations.

### holdout-single-003: In what month and year did Hannes Meyer become director of the Bauhaus, succeeding Walter Gropius?
- pattern: `single-hop` · turns: 2 · correctness: **fail** · faithfulness: **fail**
- judge: The reference answer is February 1928, but the agent answered April 1928. The Hinnerk Scheper article states Meyer 'succeeded Walter Gropius on 1 April 1928,' which is when Meyer formally took over, but the reference answer of February 1928 reflects when Gropius announced his resignation/departure. The agent's answer contradicts the reference answer. Additionally, while the cited URL does appear in the tool results and does contain the claim about 1 April 1928, the answer is factually incorrect per the reference, making faithfulness also fail since the citation supports a wrong answer.
