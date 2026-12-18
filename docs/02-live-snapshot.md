# Experiment 02 — A snapshot taken between reservation and output

## Question

What happens if a live memory image is copied after a sender has obtained a reservation but before it releases any output? The assumption that snapshots only happen between calls no longer holds. Both copies may already possess permission to emit the same interval.

## Contributions

This is milestone [L2](projects/lifecycle.md). Take **one task per change**. L2.1 covers steps 1–2 and the distinction in step 5. L2.2 covers step 3 and tests the saved-packet case. L2.3 covers step 4 and the decision note. Keep the observer independent throughout.

## Acceptance criteria

1. Keep the original simulator as a regression baseline. Add a separate stepwise model with at most two senders, one synthetic pad, a shared ledger and an external observer. Model reserving, copying live state, releasing output, losing a response and restarting.
2. Produce the shortest trace that duplicates an interval with a monotonic reservation counter and a clonable pending reservation. Check the trace with an independent observer.
3. Compare that trace with a design where an independent component owns emission and will only emit once per reservation. Explicitly model the boundary between the decision and visible output. Include an ambiguous result and a deliberately unsafe split between checking and acting.
4. Enumerate bounded schedules and report the horizon, alphabet, number of paths explored, violations and wasted capacity. Include an availability check so that a design which refuses every request fails.
5. Distinguish a duplicate transmission of the same saved packet from using the interval again for a new operation. Do not implement encryption or any physical device.

## Deliverable

A repeatable command, regression tests and a decision note on whether the trusted component must cover more than a counter. Identify remaining assumptions about physical cloning, rollback, pending output and device compromise. A simulated atomic operation is a hypothesis for a later hardware study.
