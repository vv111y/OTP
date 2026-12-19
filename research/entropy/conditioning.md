# E2.3 · Synthetic conditioning and batch quarantine

Run `python3 -m experiments.entropy.conditioning` and
`python3 -m unittest discover -s tests -p test_conditioning.py -v`.

The [conditioner](../../experiments/entropy/conditioning.py) runs one serialized
synthetic batch at a time. The [health monitor](health.md) consumes every
admitted byte most significant bit first. Windows must be byte aligned and
fit the [reference extractor](extractor.md). Startup bytes are discarded.
Repetition runs continue across window boundaries. Only a complete passing
continuous window reaches extraction.

At start the caller supplies one synthetic seed string per planned continuous
window. For a window of n bits and output of m bits, each seed has n + m − 1
bits, or zero when m is zero. Leading zeros are retained. The model calls the
reference operation in window order and stages only the resulting byte counts.
It never returns a raw or conditioned value. A successful explicit finish
commits the entire count once. Partial completion, extra input, invalid
extraction input, alarm and interruption quarantine the whole batch.
Restart requires an unused identity, explicit modeled clearance after failure,
and new startup windows. Completed identities also remain retired.

## Accounting and reproduction

The ledger stores immutable final entries plus a snapshot of any active batch.
Raw bytes count admitted bytes, including startup and the full byte containing
an alarm. Tested bits stop at the triggering bit. Unread trailing bytes and
excess input are outside the admitted count. Startup bytes are a subset of
raw bytes. On failure the entire admitted raw count is classified as
quarantined, including the already discarded startup prefix. Conditioned bytes
equal the sum of staged, quarantined and released output counts. Raw input
and derived output are separate accounting dimensions.

| Demo batch | Raw bytes | Tested bits | Conditioned bytes | Quarantined raw | Quarantined output | Released output |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Repetition alarm | 387 | 3,093 | 64 | 387 | 64 | 0 |
| Interrupted | 263 | 2,104 | 32 | 263 | 32 | 0 |
| Cleared replacement | 256 | 2,048 | 32 | 0 | 0 | 32 |

Every demo batch discards 128 startup bytes. In the first, two 128-byte
windows stage 32 bytes each. The next 21 consecutive ones trigger the alarm
three bytes into the next window. No prefix survives. The second loses one
whole staged window and seven unfinished raw bytes. The replacement begins
from zero. The [controls](../../tests/test_conditioning.py) also check an
anchored proportion failure at continuous bit 785 of a later window, a run
across startup, fragmented input, actual extraction arguments and failed
attempts to reuse earlier identities.

The predictable alternating pattern and repeated public seed deliberately
illustrate that even successful completion earns **zero entropy credit**.
No independent seed supply or [conditional source budget](budget.md) is
established. All history survives only inside the model instance. An explicit
interruption models batch abandonment with the ledger intact. Process loss,
physical erasure, source repair, durable custody and the E2.2 bench measurements
remain untested.
