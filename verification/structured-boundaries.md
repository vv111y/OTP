# V2.3 · Independent checks of the structured and binary paths

The [two checks](../tests/test_structured_boundaries.py) passed against
[revision d662cb8](https://github.com/vv111y/OTP/commit/d662cb8fb3971a5fd8fa1477a48b83c5776ba3af772a7e19e78ce24372524eb8)
with Python 3.12.16 on 19 December 2026. The reviewer did not author the
tested implementations. All 184 files in the isolated input tree matched
the Git blob IDs for tree `93836ba9f72e3ad7641c297f4ae3e9d38c384382cf177c6667dedd9dbce3ef5b`.
Only the test driver came from outside that revision.

## Reproduce

Run from a checkout containing this check and the earlier revision.

```sh
set -eu
base=$(mktemp -d)
trap 'rm -rf "$base"' EXIT
git archive d662cb8fb3971a5fd8fa1477a48b83c5776ba3af772a7e19e78ce24372524eb8 | tar -x -C "$base"
PYTHONPATH="$base" python3 -B -S tests/test_structured_boundaries.py -v
python3 -m unittest discover -s tests -p test_structured_boundaries.py -v
```

Each trial provisions synthetic A→B material only, with no reverse
capacity. The check supplies public SHAKE-256 bytes labelled by context.
It constructs the inner bytes from literals and standard base64, packs the
[v1 header](../specs/communications/envelope.md) directly and XORs the
specified data slice. For each [A3.1 row](../research/authentication/vectors.md)
it sums the indexed matrix bits at set header and ciphertext positions,
then applies the slot mask. Zero padding adds nothing. Every original
wire record matched byte for byte, including the 16-byte tag. Expected
values use no implementation encoder, tag routine, counters or partition
helper.

## Same text, different eligibility

In two separately reset [coordination trials](../research/communications/coordination.md),
A sent a 42-byte request-shaped string under text/1 before negotiating
message/1. The string includes the three UTF-8 bytes of `Aé`, expiry 90
and a device response request. Each trial used the following sequence.

| Event at B | Core result | Application result |
| --- | --- | --- |
| Restore the old profile checkpoint with the same workflow revision | Refused before handoff. All four message attempts remain. | Halted until the latest mapping returns. No parse. |
| Delayed text after recovery | Text slot 0 spent, [0,42). Its one attempt is used. | Literal text, no metadata or structured parse. |
| Edited final tag byte of the new request | One debit, no spend. Three attempts remain. | No parse, presentation or pending action. |
| Original request at 80 | Slot 0 spent, [0,42). Two attempts remain. | Receiver child parses after commit. Request pending. |
| Same content freshly allocated at 81 | Slot 1 spent, [42,84). One attempt remains. | Duplicate logical request. Second reference cannot act. |
| Genuine record missing the final inner LF | Slot 2 spent, [84,125). No attempts remain. | Third decode sees the commit. Profile refused without presentation. |

The last record came from the lower-level test sender, so it had a
genuine reference tag. The [structured receiver](../research/communications/structured-interop.md)
reported the committed snapshot at each parser entry. Three fresh structured
records cost 125 data bytes, 12,495 authentication bytes and 284 wire bytes.
The separate text record cost 42, 4,165 and 95 respectively. The edited
delivery incurred no new sender allocation.

At 82 B consented to the original action. Interruption just before the
simulated effect produced a false observer bit and interruption just after
it produced true. Both recovered as uncertain. A second action at 83 was
refused even though expiry was 90. Neither trial changed the spent map
or used a reverse slot.

## Tail first, then replay

The [binary trial](../research/communications/files.md) supplied all 256
byte values repeatedly up to 3,024 bytes and appended one `ff` byte.
The two [binary/1](../specs/communications/binary-profile.md) records
used 4,096 and 68 protected bytes. The tail committed slot 1 at [4096,4164)
and staged one byte without releasing content. An identical retry left
one attempt and one parse. The head committed slot 0 at [0,4096) on
the last attempt. The child returned all 3,025 original bytes in order,
retained one terminal ID and released staging. The sender spent 4,164
data bytes and 8,330 authentication bytes. Wire demand was 4,149 + 121
+ 121 = 4,391 bytes including the retry.

No discrepancy was observed in these traces. The child processes survive
the simulated workflow interruption. The driver supplies identity, consent,
time and the latest checkpoint. These checks establish no disk persistence,
physical isolation, real secrecy, trusted clocks or exactly-once external
action.
