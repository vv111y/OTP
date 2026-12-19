# A3.2 · Reference tag calculation and receiver witness

Run the [reference checks](../../tests/test_reference_tags.py) at the repository root:

```sh
python3 -m unittest discover -s tests -p test_reference_tags.py -v
```

This is an offline reference for synthetic values only, not a communication product. It adds an actual calculation to the symbolic acceptance/restart models, not new wire fields, a new construction, a key generator or a proof of operational security.

## Interface and trust boundary

[tags.py](../../reference/authentication/tags.py) calculates the [A1.2 construction](bounds.md) using the original v1 codec's exact header and ciphertext bytes. It does not include the wire tag in its input. It validates framing before hashing, accepts between 1 and 4,096 ciphertext bytes under the unchanged v1 envelope, and appends zeros to exactly 4,133 hash input bytes internally.

- `SlotMaterial.from_packed(packed)` requires 4,165 immutable bytes: 4,149 bytes holding 33,191 matrix-key bits in MSB-first order (ignore the last unused low bit), then the 16-byte mask. `SlotMaterial(matrix_key, mask)` is the equivalent two-field constructor. The pack matches the earlier byte-aligned accounting.
- `TagDomain(context_id, direction, slots)` takes a trusted, provisioned mapping of sequence indices to authentication slot material for one specific context and direction. The map is copied and frozen. A context must be 16 bytes, a direction 0 or 1, and indices lie in the uint64 space. No mapping comes from the incoming packet.
- `domain.generate(tag_input)` returns the 16-byte tag, raising `ValueError` on malformed/unprovisioned input. The sender can form the authenticated input with `encode(Frame(..., tag=bytes(16)))[:-16]`, generate the tag, then append it to those unchanged bytes.
- `domain.verify(tag_input, tag)` returns `False` for malformed input, wrong context or direction, an unprovisioned slot, or mismatch; otherwise it returns `True`. This is directly compatible with the existing `RestartableReceiver` verification callback. It checks tag width before calculation and uses `hmac.compare_digest` for the final comparison.

The tag domain is stateless. Sparse mappings allow the frozen vectors to address individual slots. A full inbound exchange must supply a matching slot map for its configured sequence capacity, and use the existing receiver checks for data interval, replay, context eligibility and attempt limit. Sender reservation/retirement and immutable retransmission remain lifecycle responsibilities: generating another fresh message with the same slot is forbidden even if this reference would compute its tag. The domain object is not a budget counter, rollback detector or safe key store.

Purpose separation is **provisioning**, not an additional field or string in the tag. Authentication bytes are allocated apart from payload pads, as in C2.1's disjoint region model. The type distinguishes the intended use of an authentication slot and checks its width; it cannot establish that a caller supplied independent entropy or disjoint physical material. Matching domain material at the two trusted peers is provisioned in advance. A packet cannot replenish the map, remap a context or select foreign slot material.

## Calculation evidence

The [five frozen A3.1 vectors](vectors.md) were produced by XORing packed columns; the earlier fixture check evaluates rows as indexed bit sums. The new implementation instead reverses the padded input bit vector. Since row `i` has key bits in reverse order from the contiguous window `K[i:i+n]`, taking the parity (population count modulo two) of the AND of that window and reversed input produces row `i`. Pack these 128 parities MSB first, then XOR with the independent 128-bit mask.

| Vector | Computed tag | Result using supplied tag |
| --- | --- | --- |
| one-byte | `52d0e768cf2a9b8ee2801325032b7efb` | Match |
| max-length | `e6b70ee6781a366f844ef6a553965b19` | Match |
| changed-offset | `c61abd9f3312a878dd86b20f5ec2cabf` | Mismatch |
| changed-tag | `52d0e768cf2a9b8ee2801325032b7efb` | Mismatch |
| empty-ciphertext | Not computed | Structural refusal |

The checks reproduce the literal computed tags and unmasked values. Additional cases reject offset, length, ciphertext and sequence changes with an unchanged tag, invalid version/type/direction and structural sizes, unprovisioned slots, invalid tag widths and context/direction changes. A record at sequence `2^64-1` and one data byte at offset `2^64-1` is structurally permitted; the exclusive interval end of `2^64` is valid. Larger intervals and slot indices are refused. Instrumentation checks malformed and unprovisioned candidates never invoke the hash.

The domain fixture partitions one public synthetic backing block into four disjoint context/direction regions, each containing its own data-purpose slice and two authentication slots. Correctly addressed tags match. Copying a record to a wrong domain, rewriting its context/direction while retaining the tag, or substituting another context/direction/slot's material or the data-purpose slice all fail in these fixtures. Each positive message has its own slot and data interval. These deterministic fixtures are reproducible controls, not samples from a secret entropy source or a proof that a particular physical provisioning is independent.

The correct-domain substitution checks exercise actual calculations, not just rejection of the domain label. Distinct valid-input differences can in principle collide for some keys: all changed-input refusals reported here are observed outcomes, not an absolute impossibility claim. Under the A1.2 assumptions about independent uniform secret material, unique emission, bounded attempts and excluded side leakage, the conditional unauthorized-match bound remains as stated there. This reference does not verify those assumptions or measure the bound.

## Receiver integration witness

The test sender constructs real XOR ciphertext for `v1!` using a separate synthetic data-purpose region, then computes its tag. The receiver uses the actual reference verifier through the unchanged [A2.2 restart wrapper](../../experiments/authentication/restart.py), and XORs the matching bytes only in the plaintext callback. The local event observer records snapshots at verification, decryption and display; it never informs a decision.

Start with two attempts and no spent entries. The genuine record has sequence 0 and data interval [5,8).

| Arrival | Result | Attempts left | Spent record | Local plaintext/display callbacks |
| --- | --- | ---: | --- | --- |
| Truncated | Malformed | 2 | None | Neither |
| Wrong direction | Wrong domain | 2 | None | Neither |
| Edited ciphertext, original tag | Invalid tag | 1 | None | Neither |
| Genuine after receiver wrapper restart | Accepted | 0 | 0, [5,8) | XOR, then one display of locally bound A and `v1!` |
| Exact replay after restart | Replay | 0 | Same | Neither |
| New genuine slot at zero attempts | Exhausted | 0 | Same | Neither |

The verification observer sees the attempt already debited. The successful plaintext and display callbacks both see the atomic spent entry already published. Repeating two bad tags instead consumes both attempts, leaves all data unspent, yields no plaintext or display, and blocks the later genuine frame. This preserves the budget-exhaustion availability counterexample.

With the actual verifier and two attempts, a simulated failure after debit but before verification or after successful verification but before commit burns one debit, spends nothing and produces no plaintext/display; retry can succeed using the remaining debit. Failure after commit but before plaintext/display leaves the interval spent; restart refuses the same frame as replay without displaying it. These are modeled atomic assignments, not tests of disk persistence or power loss.

## Limits and next gate

Python integers, bit operations, allocation and branching are **not** a constant-time implementation just because final tag comparison uses `compare_digest`. Timing, faults, memory isolation, physical entropy and erasure, rollback-resistant storage, lifecycle accounting across contexts, adaptive lifetime-budget enforcement and secure deployment are unestablished. All material in the tests is public. No real messages, credentials, external service or network are involved. C2.3 may use this verified tag API in its separate-process synthetic exchange; C2.1's symbolic demonstration remains unchanged as a comparison.
