# Eval results — 20260504-011804

## Overall

- **Cases:** 51
- **Correctness:** 48 pass + 0 partial / 51  (94% strict, 94% including partial)
- **Faithfulness:** 51 pass / 51  (100%)
- **Avg turns:** 2.9

## By pattern

| Pattern | n | correct% | faithful% | avg turns |
|---|---|---|---|---|
| bad-premise | 8 | 100% | 100% | 2.1 |
| no-answer-impossible | 4 | 75% | 100% | 1.5 |
| no-answer-undocumented | 4 | 100% | 100% | 5.0 |
| parallel-multi-hop | 10 | 100% | 100% | 2.2 |
| sequential-multi-hop | 13 | 92% | 100% | 3.5 |
| single-hop | 12 | 92% | 100% | 3.2 |

## Failures

### no-answer-imp-001: Who was the first president of Wikipedia?
- pattern: `no-answer-impossible` · turns: 3 · correctness: **fail** · faithfulness: **pass**
- judge: The question asks about the 'first president of Wikipedia,' which is an impossible question since Wikipedia is a website, not an organization with a president. The agent should have declined or corrected the premise entirely. Instead, the agent answered the question by pivoting to discuss Jimmy Wales as the first chairman of the Wikimedia Foundation, effectively accepting and working around the false premise rather than clearly identifying it as nonsensical. The citations themselves are accurate and supported by the tool results.

### sequential-013: In what city was the husband of Marie Curie born?
- pattern: `sequential-multi-hop` · turns: 7 · correctness: **no-answer-undocumented** · faithfulness: **pass**
- judge: The agent correctly admitted it could not find explicit documentation of Pierre Curie's birth city from the Wikipedia content retrieved by its tools, rather than fabricating an answer. The tool results indeed never explicitly state Pierre Curie was born in Paris (they only mention his birth date). The agent appropriately declined to assert the city. Since no citations were used to support factual claims about the birth city, faithfulness is pass by default.

### single-011: How many points did Jim Thorpe score to win the decathlon at the 1912 Stockholm Olympics — an Olympic record that stood for nearly two decades?
- pattern: `single-hop` · turns: 8 · correctness: **fail** · faithfulness: **pass**
- judge: The agent failed to provide the specific point total (8,413 points) that the question asked for, instead admitting it could not find the figure. The reference answer is 8,413 points. The agent did not fabricate a number, but it also did not answer the question correctly. Since the agent declined to provide the answer and used only one citation that accurately reflects what the Wikipedia source says (688 points behind Thorpe), faithfulness passes by default for the claims actually made.
