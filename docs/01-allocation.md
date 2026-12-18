# Experiment 01 — Can recovery reuse a pad interval?

Model one direction of a single finite, synthetic pad. Use half-open integer intervals. The same physical material keeps its identity through restoration and cloning.

## Question and design

Can two sends, separated by a crash or a restoration of the sender, consume overlapping positions? Model process crashes and storage rollback separately. Contrast a local cursor with a shared, atomic reservation authority that survives independently of the restored sender. The latter is an assumption to evaluate, not a device or a service to deploy.

## Acceptance criteria

1. Exercise failure before reservation, after a durable reservation and after output but before acknowledgement. On retry, discard any uncertain range. Ordinary completion and exact exhaustion must work. Invalid requests fail without consuming material.
2. Restore an old local snapshot and reproduce the overlap with a local-only cursor. An observer outside the snapshot detects reuse independently of the allocator. Include the observer's failure in a passing negative-control test.
3. Restore a sender and also fork two senders sharing the independent authority. After each event verify all released intervals are in bounds and disjoint. Refuse allocation when the authority is unavailable.
4. State exactly where the authority is assumed atomic and durable. Demonstrate the boundary by rolling back the authority itself. Distinguish a lost reservation from reuse.
5. Provide executable tests, a short trace and reproducible commands. Use only synthetic indices. No encryption, networking or real device access.
