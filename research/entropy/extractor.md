# E1.3 · Synthetic seeded extraction

[The reference](../../reference/entropy/extractor.py) evaluates only the binary matrix operation in the [E1.2 budget](budget.md). Pass ASCII bit strings to `extract(block, seed, m=...)`. Bit zero is the leftmost character in every string, including the result. The input length n is 1 through 100,000. The output length m is an integer from 0 through n. For positive m supply exactly n + m − 1 seed bits. For the zero-output budget supply an empty seed and receive an empty string. Preserve leading zeros. The bound limits the size of this offline computation.

Entry (i, j) is seed bit n − 1 + i − j. The implementation stores input bit j at integer position n − 1 − j and seed bit k at position k. Shifting the seed right i places aligns the row. The parity of the masked bits gives output bit i.

## Reproduction

```sh
python3 -m reference.entropy.extractor
python3 -m unittest discover -s tests -p test_extractor.py -v
```

For input `101011` and seed `011010011`, the four rows in order are `010110`, `001011`, `100101`, `110010`. The counts of shared ones are 1, 3, 2, 2, yielding `1100`. The [checks](../../tests/test_extractor.py) also compare all 128 evaluations at n = 3, m = 2 with direct indexed sums. Each of 28 distinct unordered input pairs agrees on exactly 4 of 16 seeds. Fixing the seed to all zeros instead gives `00` for all eight inputs. An all-zero seed is a valid possible draw. The control fixes it deliberately and does not justify filtering seed draws.

## What must be supplied separately

An output length accepted by the function is only a dimension. Any distance claim requires a justified conditional min-entropy lower bound k for the retained block given the observer's information, including selection, diagnostic disclosure, restart and prior history. E1.2 assumes a fresh uniform seed independent of that retained input and side information. Its illustrative policy rounds k minus 128 bits down to whole bytes with a floor of zero. The tiny examples have no such output budget. No source, seed generator, health decision, release control, physical throughput or operational pad is provided.
