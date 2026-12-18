# V1.2 · What the reproduction establishes

Both [V1.1 transcripts](reproduction.md) matched byte for byte when rerun from a Git archive of `75d8cd6` on Python 3.12.16 with site packages disabled. Counts and task states refer to that revision. Task IDs identify owners.

| Claim | Evidence | Assumption | What would contradict it |
| --- | --- | --- | --- |
| V1.1 · Clean checkout and synthetic inputs | [Run record](reproduction.md#clean-checkout) and demo sources | Only the original run can attest to checkout status. | Original status shows an edit, or a demo reads real traffic. |
| V1.1 · Both demos reproduce with the standard library. | Compare `python3 -S allocation.py` and `python3 -S capacity.py` with the two recorded outputs. | Unmodified archive, Python 3.12.16, no extra modules on the import path | One output byte differs or a demo requires a third-party import. |
| V1.1 · Ready, roadmap valid, 24 tests passed | [Roadmap and discovery commands](reproduction.md#clean-checkout) | Same interpreter and discovery root | L1.2 or B1.2 is incomplete, the graph check fails, or discovery yields a different count or a failure. |

## Allocation between calls

[L1](../docs/01-allocation.md) snapshots one [sender](../allocation.py) between calls, with no pending reservation. A process-local lock serializes updates. Cursor assignment models a durable commit before release. The [tests](../tests/test_allocation.py) keep output history outside restores. `check_outputs` examines releases after the fact.

| Claim | Evidence | Assumption | What would contradict it |
| --- | --- | --- | --- |
| L1.1 · Restore repeats `[0,3)` locally and yields `[3,6)` with the ledger. | [First two releases](reproduction.md#allocation) | Initial backup, requests of three, shared cursor survives | The shared sender repeats position 0 or local retry starts at 3. |
| L1.1 · Losing a reservation wastes three positions per run. | [Loss and retry](reproduction.md#allocation), `test_crash_and_retry` | Cursor survives interruption before output | Loss adds output or retry reclaims the skipped range starting at 6 with the ledger or 3 locally. |
| L1.2 · Both rollback controls detect overlap. | `test_negative_control_local_rollback`, `test_negative_control_authority_rollback` | Restore local cursor to 0 or deliberately reset the ledger to 2 | The observer misses reuse at 0 or 2, or the allocator consults observer history. |
| L1.2 · All 4,096 schedules match expected cursor and disjoint outputs. | `test_four_step_schedules` | Eight events, four steps, six positions, sender takes two and peer one | Any of 16,384 steps has a wrong cursor, missing output, overlap or out-of-bounds release. |
| L1.2 · Two clones complete 64 disjoint reservations. | `test_concurrent_clones` | Two workers, 128 positions, requests of two, one observed interleaving | A returned interval is missing from output or two releases overlap. |

**Unsupported claim (L3.2).** A physical ledger preserves every committed reservation across power loss. L1 has no storage medium. A [power-cut trial](../docs/projects/lifecycle.md) recovering a cursor below a committed interval’s end would refute this claim.

**Live copies (L2.1).** [Reserve, clone, then emit from each copy](../experiments/lifecycle/live.py). Two distinct operations use `[0,3)` while the cursor stays at 3. Repeating identical saved bytes is a retransmission. Neither model guarantees exactly-once delivery after a lost reply.

## Capacity

The [calculator](../capacity.py) and [tests](../tests/test_capacity.py) count full days at steady demand without refills. All units are decimal.

| Claim | Evidence | Assumption | What would contradict it |
| --- | --- | --- | --- |
| B1.1 · The five [one-way workloads](../docs/capacity.md#ideal-payload-limits) last 10,000,000, 100,000, 69,444, 444 and 100 days in table order. | `test_decimal_baselines` | One data byte per payload byte, no overhead | Any row with daily bytes `b` and days `d` fails `d*b <= 10**12 < (d+1)*b`. |
| B1.2 · Voice costs 19,200,000 data and 3,200,000 authentication bytes per direction daily. | [Independent calculation](reproduction.md#capacity), `test_voice_authentication_limits_duration` | 180,000 audio + 18,000 cover + 2,000 discarded = 200,000 reservations at 96 (80 + 8 + 8) data and 16 authentication bytes each | With those inputs, either daily total differs from `200000 * 96` or `200000 * 16`. For example, omitting discarded reservations would yield only 3,168,000 authentication bytes. |
| B1.2 · Data covers 20,833 days. Authentication runs out after 15,625 days with 100 GB data left per direction. | [Day balances](reproduction.md#capacity), `test_voice_authentication_limits_duration` and the separate pool control `test_directions_cannot_borrow` | Separate 400 GB data and 50 GB authentication pools per direction | Data funds day 20,834 or either direction funds day 15,626 despite a 3,200,000-byte authentication deficit. |

The 16-byte voice debit is hypothetical. [A1.2](../research/authentication/bounds.md) budgets 4,165 secret bytes per byte-aligned **text** slot for a 16-byte tag. B1 establishes no authentication guarantee and measures no traffic, entropy throughput or media lifetime.
