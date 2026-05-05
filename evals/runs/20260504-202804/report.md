# Eval results — 20260504-202804

## Overall

- **Cases:** 21
- **Correctness:** 18 pass + 0 partial / 21  (86% strict, 86% including partial)
- **Faithfulness:** 19 pass / 21  (90%)
- **Avg turns:** 3.4

## By pattern

| Pattern | n | correct% | faithful% | avg turns |
|---|---|---|---|---|
| bad-premise | 3 | 100% | 100% | 2.0 |
| no-answer-impossible | 2 | 100% | 100% | 2.5 |
| no-answer-undocumented | 2 | 100% | 100% | 6.5 |
| parallel-multi-hop | 4 | 75% | 100% | 2.8 |
| sequential-multi-hop | 5 | 80% | 80% | 4.4 |
| single-hop | 5 | 80% | 80% | 3.0 |

## Failures

### holdout-parallel-003: How many meters deeper is Lake Tanganyika than the Caspian Sea at their maximum depths?
- pattern: `parallel-multi-hop` · turns: 5 · correctness: **fail** · faithfulness: **pass**
- judge: The agent failed to provide the correct answer (445 meters difference: Lake Tanganyika at 1,470 m vs Caspian Sea at 1,025 m). Despite conducting 6 searches, the agent claimed it could not find the numerical depth values and declined to answer, even though the answer was knowable. The faithfulness is pass by default since the agent correctly declined and the few citations it made were to URLs that appeared in tool results and accurately reflected the content.

### holdout-sequential-001: In what Chinese province was the experimental physicist born whose 1956 cobalt-60 experiment confirmed the parity-violation theory for which Lee and Yang won the 1957 Nobel Prize in Physics?
- pattern: `sequential-multi-hop` · turns: 3 · correctness: **pass** · faithfulness: **fail**
- judge: The answer is factually correct (Jiangsu province, via Chien-Shiung Wu born in Liuhe, Taicang). However, the citations are not fully supported by the tool results. The Chien-Shiung Wu Wikipedia article was returned but its content didn't include her birthplace details in the retrieved sections. The Liuhe, Taicang article was returned but only showed it's a town in Taicang/Suzhou without explicitly mentioning Wu as a famous person in the retrieved content. The agent cited these URLs as supporting specific claims that weren't actually confirmed in the retrieved content.

### holdout-sequential-004: In what U.S. state was the aviator born for whom the world's tallest uninterrupted waterfall is named?
- pattern: `sequential-multi-hop` · turns: 8 · correctness: **fail** · faithfulness: **pass**
- judge: The agent correctly identified Angel Falls and Jimmie Angel but failed to provide the answer (Missouri) to the actual question about his birth state. The agent declined to answer citing insufficient evidence, even though the correct answer is Missouri. Since the agent admitted it could not verify and declined rather than providing the correct answer, this is a fail on correctness. Faithfulness passes by default since the agent declined to make unsupported claims.

### holdout-single-003: In what month and year did Hannes Meyer become director of the Bauhaus, succeeding Walter Gropius?
- pattern: `single-hop` · turns: 2 · correctness: **fail** · faithfulness: **fail**
- judge: The reference answer is February 1928, but the agent answered April 1928 based on the Hinnerk Scheper article which states Meyer 'succeeded Walter Gropius on 1 April 1928.' The citation itself is technically supported by the URL content, but the answer contradicts the reference answer. The faithfulness technically passes on citation grounds, but the factual answer is wrong per the reference. Since the agent's cited source says April 1928 while the correct answer is February 1928, the answer is incorrect.
