# V2.1 · Independent check of the two-process exchange

The [independent check](../tests/test_independent_interop.py) reproduced the
[C2.3 transcript](../research/communications/interop.md) bytes in both directions
and exercised a different delivery order on clean revision
`a3c6177afdd6e03524005b7725fef4cf2f87cd050fbccfc3672b8b2609492d16`
with Python 3.12.16. This evaluates the original text path before structured
integration. It uses only the public C2.3 fixture.

Run from a repository containing the check and the baseline commit.

```sh
set -eu
base=$(mktemp -d)
trap 'rm -rf "$base"' EXIT
git archive a3c6177afdd6e03524005b7725fef4cf2f87cd050fbccfc3672b8b2609492d16 | tar -x -C "$base"
(cd "$base" && python3 -B -S -m reference.communications.interop)
PYTHONPATH="$base" python3 -B -S tests/test_independent_interop.py -v
```

For the current checkout run `python3 -m unittest discover -s tests -p test_independent_interop.py -v`.
One test runs two trials, each with two distinct child processes and a parent.

## Expected bytes and decisions

The check supplies its own 16,684 public bytes from the published SHAKE label.
It packs the [header](../specs/communications/envelope.md) directly and XORs
UTF-8 bytes with the specified slice. It accumulates [A3.1 matrix columns](../research/authentication/vectors.md#reproduce)
for set input bits, starting with the slot mask. Right padding contributes no set bits.
The expected bytes use no implementation codec, tag routine, fixture helper,
reported partitions or sender counters.

| Sender | Text | Slot | Data interval | Wire bytes | Ciphertext and tag in hex |
| --- | --- | ---: | --- | ---: | --- |
| A | `v1!` | 0 | [0,3) | 56 | `56a5e8aeb743cee4089a522d52abc6b7dfc188` |
| B | `✓` | 0 | [0,3) | 56 | `36b38aff57b63457e047a07d18a43b8ec27e56` |
| A | `é` | 1 | [3,5) | 55 | `80dc016a3bed83306acaf8bb71dab51b5bec` |
| B | `x` | 1 | [3,4) | 54 | `547c83bd6c5144def1f810220f35c26b80` |

Both senders emit slot 0 before either receiver processes any frame.
Both directions have a 12-byte data pool, two slots and three attempts.
The observed [receiver decisions](../specs/authentication/acceptance.md)
were the same on each side.

| Arrival | Decision | Attempts left | Local effect |
| --- | --- | ---: | --- |
| Own outbound record reflected unchanged | wrong domain | 3 | No handoff |
| Own record with only direction byte changed to inbound | invalid tag | 2 | No handoff, slot 0 remains available |
| Genuine opposite sender, same slot and interval | accepted | 1 | Commit [0,3), exact sender and text |
| Byte-identical retry | replay | 1 | No second handoff |
| Genuine second record | accepted | 0 | Commit slot 1 and its exact interval, correct sender and text |

The relabeled record fits the inbound pool before either genuine delivery.
The debit distinguishes verification from rejection by direction or replay.
Each sender consumed 8,330 authentication bytes. A used five data bytes and B
used four. A third fresh send failed on both sides despite spare data.

## Observer boundary

The control reads no diagnostics until the end. In a fresh trial after the
first genuine deliveries the parent forces both returned usage counters
to zero, clears both spent histories and zeros the remaining attempts
on its local copies. The test verifies those edits actually took effect.
The second trial produced the same four records, decisions and final
balances as the control. Reallocation at offset zero, a second display or
loss of the final attempt would contradict this result.

In the [process implementation](../reference/communications/interop.py)
the state command serializes diagnostics and the parent rebuilds separate
objects. No command writes a diagnostic snapshot back. The trusted driver
still chooses requests and deliveries and could stop either child. This
check concerns detached observations under a fixed command sequence.
It establishes neither persistence nor isolation from a compromised host,
secret provisioning, a general tag guarantee or cross-language compatibility.
