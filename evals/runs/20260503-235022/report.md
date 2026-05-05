# Eval results — 20260503-235022

## Overall

- **Cases:** 18
- **Correctness:** 17 pass + 0 partial / 18  (94% strict, 94% including partial)
- **Faithfulness:** 14 pass / 18  (78%)
- **Avg turns:** 2.9

## By pattern

| Pattern | n | correct% | faithful% | avg turns |
|---|---|---|---|---|
| bad-premise | 1 | 100% | 100% | 2.0 |
| no-answer-impossible | 2 | 100% | 100% | 2.0 |
| parallel-multi-hop | 3 | 100% | 67% | 2.7 |
| sequential-multi-hop | 9 | 100% | 78% | 3.2 |
| single-hop | 3 | 67% | 67% | 3.3 |

## Failures

### parallel-010: How many years apart were the FIFA World Cup finals in which West Germany defeated Hungary and in which Brazil defeated Italy 4-1?
- pattern: `parallel-multi-hop` · turns: 3 · correctness: **pass** · faithfulness: **fail**
- judge: The answer is factually correct (16 years apart: 1954 and 1970). However, the citation for the 1954 final uses a malformed URL ('https://en.wikipedia.org/wikiki/1954_FIFA_World_Cup_final' with 'wikiki' instead of 'wiki'), which did not appear in the tool results (the actual URL was 'https://en.wikipedia.org/wiki/1954_FIFA_World_Cup_final'). This fails the faithfulness condition that the cited URL must have appeared in the agent's tool results.

### sequential-010: In what country was the Portuguese navigator born who, in 1520, became the first European to sail through the strait that today separates the South American mainland from Tierra del Fuego?
- pattern: `sequential-multi-hop` · turns: 2 · correctness: **pass** · faithfulness: **fail**
- judge: The answer is factually correct (Portugal is the answer, Magellan was Portuguese). However, the citation used (Cebu#Report_from_the_Magellan_Expedition) only describes Magellan as a 'Portuguese explorer' but does not specifically support the claim about his birthplace in Portugal. More critically, the cited content does not document that he was 'born in Portugal' — it only calls him a 'Portuguese explorer.' The citation is being used to support a birthplace claim it doesn't actually make.

### sequential-013: In what city was the husband of Marie Curie born?
- pattern: `sequential-multi-hop` · turns: 3 · correctness: **pass** · faithfulness: **fail**
- judge: The answer is factually correct (Pierre Curie was born in Paris). However, the Pierre Curie Wikipedia article returned in the tool results does not explicitly mention Paris as his birthplace in the retrieved content, yet the agent cites it as if it does. The agent even acknowledges this uncertainty in its reasoning but still makes the citation claim. Since the cited URL's content does not support the specific claim about Paris as birthplace, faithfulness fails.

### single-011: How many points did Jim Thorpe score to win the decathlon at the 1912 Stockholm Olympics — an Olympic record that stood for nearly two decades?
- pattern: `single-hop` · turns: 6 · correctness: **fail** · faithfulness: **fail**
- judge: The agent failed to provide an answer, only stating it had one search left and would try to find Thorpe's exact total. No answer of 8,413 points (or any point total) was given, and no citations were provided despite the question requiring a factual answer.
