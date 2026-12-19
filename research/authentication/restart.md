# A2.2 · Receiver restart and rollback

Run the [restart model](../../experiments/authentication/restart.py) and its [checks](../../tests/test_restart.py) at the repository root.

```sh
python3 -m experiments.authentication.restart
python3 -m unittest discover -s tests -p test_restart.py -v
```

## Counterexample: a trusted stale snapshot

A synthetic inbound context has one verification attempt and no spent records. Save that snapshot, accept a genuine frame at sequence 7 with interval [32,35), then construct a receiver from the saved snapshot with trust left enabled. The saved copy restores the spent set and the attempt count to their initial values. The exact same frame is accepted and displayed again. The external display observer records two events and the verifier is invoked twice despite the original single-attempt budget.

This control uses the same acceptance path as the comparison, not a second verifier that accepts replay. A rollback detector is not supplied. If old state is treated as trustworthy, replay protection can still fail.

## Modeled persistence boundary

A [v1 symbolic Receiver](../../experiments/authentication/receiver.py) makes the ordinary structural, domain, overlap, replay and budget decisions. For each receive, construct its volatile state from an immutable snapshot of the remaining budget and spent sequence-to-data-interval records. Before the underlying verifier can run, the model publishes a snapshot with the local debit. Before decryption, it publishes a snapshot with the committed sequence and its interval together. Each publication is one modeled atomic assignment. Fault injection discards the transient Receiver, and a later instance reads the selected surviving Store. The observer can record visible output and verifier calls across restarts but is not consulted to accept or reject a frame.

The demo below uses one attempt and one genuine frame. It prints the durable state before retry. Additional tests start with two or three attempts to check recovery can make progress rather than refusing every packet.

| Fault | Surviving attempts | Surviving spent entry | Same-frame retry | Total displays |
| --- | ---: | --- | --- | ---: |
| Before debit | 1 | None | Accepted | 1 |
| After debit, before verification | 0 | None | Exhausted | 0 |
| After verification, before commit | 0 | None | Exhausted | 0 |
| After commit, before display | 0 | Sequence 7, [32,35) | Replay | 0 |
| After display, before return | 0 | Sequence 7, [32,35) | Replay | 1 |

With an additional attempt, retry succeeds after either of the middle pre-commit losses; it never regains the lost debit. A crash after commit but before display can lose the message permanently. A crash after display can lose the caller's result without undoing the display. Neither permits presenting that same authenticated frame again if the record survives. A fresh sequence can still repeat application meaning; this is not exactly-once delivery.

A write with uncertain outcome has two modeled alternatives, before or after atomic publication. A failed or uncertain debit stops before verification. An uncertain commit stops before decrypting, whether both entries survived or neither did. In all four uncertain cases the modeled local trust signal is retained as false and a restarted receiver refuses eligible frames. The diagnostic attempt count reflects the simulator's chosen surviving outcome, not something an actual device with unknown state could claim to know. A verified lost/invalid/UTF-8-rejected display never unspends a record. An invalid tag or interrupted verifier burns only the attempt debit, leaving all proposed data intervals unspent. Noneligible frames never debit.

## Limits

This is a model for serialized calls, valid snapshots of one fixed provisioned inbound context and direction, reliable local trust/expiry signals, and purely synthetic trusted callbacks. The chosen object survives restart by assumption. The persistent trust signal is also assumed to survive uncertainty; it is not inferred from a packet or by examining a restored snapshot. The model tests two possible outcomes of an uncertain write of the entire record, not arbitrary torn-write patterns. It implements no disk persistence, journal recovery, trusted monotonic counter, atomic hardware update, erasure, actual authentication or cross-context lifetime enforcement. A lost or untrustworthy recovery boundary must halt absent safe recovery; physical behavior remains to be measured.
