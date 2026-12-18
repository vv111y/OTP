# L2.3 · Copying a live permission

**Decision.** A monotonic counter alone cannot prevent fresh reuse when sender memory can be copied. Keep exclusive control of the first visible release inside the trusted component. Returning a copyable permission after marking the interval spent failed in five steps.

Run the [search](../../experiments/lifecycle/search.py) and [controls](../../tests/test_search.py) from the repository root.

```sh
python3 -m experiments.lifecycle.search
python3 -m unittest discover -s tests -p test_search.py -v
```

## Matched schedules

Both [emission models](../../experiments/lifecycle/emission.py) start with empty sender slots A and B and four synthetic positions. Each reservation takes two consecutive positions. Either sender can reserve, check, copy its slot over the other, restart, emit, lose output after a claim, lose the reply after output, or retransmit its saved packet unchanged. This gives 16 actor/action pairs. The actor and step label each fresh operation.

Count each enabled nonempty prefix once through six steps, including prefixes that end in refusal. Extend a prefix only while both modes accept it. Timeouts allow further steps. A spent-interval refusal in either mode ends that comparison, so recovery after refusal is outside this search. Distinct histories remain separate even when they reach identical states.

- Require room and no pending interval for reservation, an unchecked reservation for checking and a checked one for all three emission outcomes. This imposes the same check step on both modes. Independent emission also accepts direct requests in [other tests](../../tests/test_emission.py).
- Skip copies between identical slots and restarts of empty slots. A copy from an empty slot can erase an occupied slot. Retransmission requires saved output.
- Restart clears only the selected slot. The ledger, spent set and external [observer](../../experiments/lifecycle/live.py) survive every restart and copy. The observer never decides which events can occur.

| Mode | Paths | At least one fresh output | Refusal | Fresh reuse |
| --- | ---: | ---: | ---: | ---: |
| Independent emission | 6,134 | 3,428 | 460 | 0 |
| Split check and action | 6,134 | 3,500 | 200 | 176 |

Columns can overlap. A path with reuse also made visible progress. These counts give no failure probabilities. The ordinary six-step control requires A and then B to each reserve, check and emit successfully. Both modes released `[0,2)` and `[2,4)` in order with no discarded positions. Refusing every request fails this control.

**Shortest split failure.** A reserves, A checks, A copies to B, A emits, B emits. Both actors release different operations over `[0,2)`. Independent emission refuses B. The matched search found no reuse through four steps and 16 violating paths at five. Either actor can start, either copy can emit first and both visible releases can independently lose their replies. The [original four-step trace](../../experiments/lifecycle/live.py) needs no separate check.

## Capacity cost

Sum positions across all path endpoints. Each endpoint partitions the reserved prefix into unique positions already released, still usable pending positions and unrecoverably wasted positions. Unreserved capacity is excluded. Count a copied range once, even if released twice. A saved retransmission adds no fresh output.

| Mode | Released | Pending | Wasted | Reserved total |
| --- | ---: | ---: | ---: | ---: |
| Independent emission | 7,032 | 5,384 | 8,988 | 21,404 |
| Split check and action | 7,176 | 5,272 | 8,956 | 21,404 |

Pending means some current slot could still make a first release if allowed to continue beyond the horizon. An unspent interval qualifies. In split mode a checked copy can also release despite the spent mark. A stale unchecked copy cannot. Losing the last usable slot before output wastes the interval. Losing output after an independent claim wastes it even with a checked copy. A lost reply after release counts as used. The timeout alone cannot distinguish the losses. The observer records visibility directly. Of the two timeout cases, only a lost reply leaves a saved packet for retransmission until restart.

## Remaining trust

The model assumes serialized calls, disjoint reservations, a shared ledger and spent set that cannot be copied or rolled back, and no alternative route to fresh output. It permits loss between claim and visibility. A hardware study must check that the claim survives power loss before any output escapes, including during partial writes, and that cloning or restoring a sender cannot duplicate a pending release through a buffer or device interface. A compromised emitter or physical copy of its state could invalidate those assumptions.

The bounds leave longer schedules, concurrent implementation details, partial output and recovery after device failure untested. This experiment establishes neither real hardware behaviour nor delivery, secrecy or authentication.
