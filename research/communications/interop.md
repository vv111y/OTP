# C2.3 · Actual tags in an independent-process exchange

Reproduce from the repository root:

```sh
python3 -m reference.communications.interop
python3 -m unittest discover -s tests -p test_interop.py -v
```

The [witness](../../reference/communications/interop.py) starts two distinct
Python child processes using the `spawn` multiprocessing context, not
threads, forks of a live endpoint or shared memory. Each process receives
its own matching copy of a previously provisioned synthetic material block
and context. The two directions have disjoint data and authentication-purpose
regions within the block. Each process creates separate local outbound
and inbound [tag domains](../../reference/authentication/tags.py), a monotonic
outbound allocation and an A2.2 inbound store. Neither consults the other's
state or a first-release registry. The parent is a trusted **test driver**
with separate one-way local OS pipes for each child's commands and results.
It forwards the exact immutable binary envelope returned by one child
to the other, or a deliberately edited copy. This is an offline IPC
witness, not a network transport. Test-control operation prefixes and
local JSON diagnostics are outside the envelope; no unpickling of an
incoming record, sender-label input from the relay or protocol reply
to a peer is involved.

The sender reserves both the data interval and authentication slot in
its local memory before publication, XORs the exact strict UTF-8 bytes,
and calculates the A3.2 tag over the canonical header and ciphertext.
Only the saved complete immutable record is returned on retry, without
a fresh allocation or computation. The receiver reuses the unchanged
[restart wrapper](../../experiments/authentication/restart.py), including
the verification debit before the actual tag comparison and spent-state
commit before XOR and strict UTF-8 decoding. Its accepted tuple is a local
post-commit handoff, not a rendering or acknowledgment. All peer labels
come from trusted local provisioning.

## Reproduction transcript

The fixture uses 12 data bytes, two 4,165-byte authentication slots and
three inbound verification attempts per direction. The total public
synthetic backing block has 16,684 bytes; its four disjoint ranges are
A→B data [0,12), authentication [12,8342), B→A data [8342,8354) and
authentication [8354,16684). Both matching copies are disposable. The
fixture material is SHAKE-256 expansion of the fixed **public** label
`C2.3 public disposable test fixture: demo`; this is not an entropy
source, secret pad generator or secure provisioning mechanism.

```text
Synthetic two-process witness; real reference tag calculation, public test material only.
Two distinct child processes: True
A→B wire 010100000102030405060708090a0b0c0d0e0f00000000000000000000000000000000000356a5e8aeb743cee4089a522d52abc6b7dfc188
changed ciphertext Decision(reason='invalid tag', remaining=2, display=None)
changed tag Decision(reason='invalid tag', remaining=1, display=None)
genuine Decision(reason='accepted', remaining=0, display=('A', 'v1!'))
immutable retry Decision(reason='replay', remaining=0, display=None)
A outbound / B inbound: Usage(data_bytes=3, slots=1) Snapshot(remaining=0, spent=((0, (0, 3)),))
B→A wire 010101000102030405060708090a0b0c0d0e0f00000000000000000000000000000000000336b38aff57b63457e047a07d18a43b8ec27e56
genuine Decision(reason='accepted', remaining=2, display=('B', '✓'))
replay Decision(reason='replay', remaining=2, display=None)
B outbound / A inbound: Usage(data_bytes=3, slots=1) Snapshot(remaining=2, spent=((0, (0, 3)),))
```

The two genuine records are 56 bytes each (37-byte header, three-byte
ciphertext, 16-byte tag). The fixed expected records in the tests were also
calculated separately using the public fixture slices, indexed row parity
`K[33063 + row - column]` over the set input bits and mask XOR, rather
than the reference generator's reversed-input windows.

The edits each retain the other original field: the changed ciphertext
keeps its tag, and the changed tag keeps its ciphertext. Both observed
mismatches debit an attempt, spend no interval and yield no accepted
text. The last permitted verification accepts the authentic record and
commits sequence 0 and [0,3). Resending the same bytes consumes no
additional sender data or tag slot and no receiver attempt; the spent
record prevents another handoff even when the budget is zero. A new
unspent record would be refused at zero attempts. The other direction
has an independent remaining budget and sender allocation. Each
direction consumed three data bytes and 4,165 authentication bytes on
its one fresh send; the tag overhead on the wire is only 16 bytes.

## Additional controls and limits

- Different variable-length strict UTF-8 texts allocate disjoint offsets
  and slots; the receiver accepts all three in a different order.
  Both data and slot exhaustion refuse new emission independently,
  preserving any saved immutable record. Empty and invalid text and
  malformed or wrong-domain input do not spend allocations/attempts.
- The maximum 4,096-byte payload is exchanged and exactly decoded, while
  separately provisioned different public authentication material
  rejects the original record in an isolated counterfactual. Observed
  tag mismatches are fixture outcomes, not a probability measurement.
- Unlike C2.1's release oracle, the receiver cannot establish whether an
  authentic byte record was actually emitted by the sender process. A
  deliberate negative control forwards the independently calculated
  public fixture record before A has emitted anything; B accepts and
  spends it. A does not emit in that trial. Anyone knowing the public
  material can calculate a matching tag. This is not an attack on a
  uniformly secret one-time authentication scheme; it distinguishes
  actual calculation from a shared simulator verdict and exposes the
  fixture's deliberate lack of secrecy.
- Repeated invalid tags can exhaust the complete finite attempt budget,
  leaving all data unspent and blocking a subsequent genuine delivery.
  Actual tags do not resolve this availability limit.
- Terminating a child destroys its local state; the driver fails that
  handle closed and does not automatically start a replacement or reuse
  the provisioning. The driver also closes on an interrupted in-flight
  command, rather than risk mistaking its queued reply for a later
  operation. The surviving peer still accepts previously
  released immutable bytes from the observer once, then refuses replay.
  The receiver store and sender cursor are memory only: an OS process
  boundary is not durable commitment, safe recovery, hardware isolation,
  reliable erasure or proof that old copies cannot run. The witness
  assumes exclusive serialized ownership for the two live child
  processes and assumes a trusted sequential test driver, not concurrent
  requests on its command pipes. It does not test nested/concurrent copies of a pad,
  rollback or physical persistence; never use it to resume a failed
  context.

No real pads, messages, credentials, network services, physical entropy
or trusted timing measurements are involved. The parent deliberately sees
the synthetic provisioning, submitted text and local outcomes for
testing; it is not an adversarial relay. It does not feed those outcomes
back into endpoint decisions. Side channels (including process and
pipe timing), OS memory exposure, durable state and actual secret
material remain unestablished. This proves neither operational security
nor cross-language interoperability, and retains C2.2's symbolic relay
experiment as a separate comparison.
