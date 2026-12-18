# A1.2 · A forgery budget for v1 text

With at most $Q$ verification attempts over the whole trial, the probability of **ever verifying a frame the sender has not yet emitted for that slot** is at most $\min(1,Q/2^{128})$ under the assumptions below. Count a match even if a later check prevents display. An exact copy of a genuine frame falls under [replay and expiry policy](../../specs/authentication/acceptance.md). The bound says nothing about delivery time, availability or payload secrecy.

## Construction and cost

Use Wegman–Carter authentication with a fresh binary Toeplitz matrix and fresh mask per slot. [Nguyen and Roscoe, Annex A, equation 5](https://www.cs.ox.ac.uk/files/4592/digest.pdf#page=18) describes the matrix hash in row-vector form. [Portmann, Definition 2 and equation 3](https://arxiv.org/pdf/1202.1229#page=4) gives the XOR difference property and masked construction. [Verification feedback can leak information](https://arxiv.org/abs/1202.1229). We recycle neither secret across slots and derive the retry bound separately.

Take the original [v1 header and ciphertext](../../specs/communications/envelope.md), 37 bytes plus $N$ bytes with $1\le N\le4096$. Exclude the tag. Append $4096-N$ zero bytes **inside the hash only**. The length field in the header keeps this encoding injective even for ciphertext ending in zeros. Read bytes most significant bit first into a column $X$ of $n=8(37+4096)=33064$ bits.

For each `(context_id, direction, sequence)`, the trusted pair shares independent uniform secret bits $K$ of length $n+127$ and $R$ of length 128. Require independence across slots, contexts, directions and purposes, including payload pads, and from the relay's initial information. With zero-based indices and arithmetic over the binary field, compute

$$
T_{ij}=K_{n-1+i-j},\qquad 0\le i<128,\quad 0\le j<n,\qquad
\operatorname{tag}(X)=TX\oplus R.
$$

Pack the 128 result bits in increasing row order, most significant bit first. The 16-byte wire tag costs **33,191 + 128 = 33,319 secret bits** per fresh slot, or 4,165 bytes with one unused bit if byte-aligned. Even three payload bytes incur this cost. The [voice capacity example](../../docs/capacity.md) assumes a different cost. In the [personal text profile](../../workloads/messages.json), 12 frames per direction per day for 60 days would consume 720 slots or 2,998,800 authentication bytes per direction, alongside 124,800 data bytes. Filling its full 768-slot reserve would require 3,198,720 authentication bytes per direction.

The sender must reserve and retire a unique slot and payload interval even on abandonment. Stop fresh sends when either pool runs out. Never wrap indices or issue a second frame under that slot, including after a live copy or restore. Retransmit only identical saved bytes. A receiver can check the same slot repeatedly against its original secrets.

## Why adaptive retries are covered

Assume an unbounded relay that can select frames adaptively, observe all original transmissions and learn every verification verdict. Require trusted provisioning and state. Honest senders choose inputs independently of the slot secrets given the transcript. Exclude all other leakage of authentication secrets, including through timing, faults or partial comparisons.

For distinct inputs let $D=X\oplus X'$ and let $j$ be its first set bit. Row $i$ of $TD$ contains $K_{n-1+i-j}$ plus terms of lower index. That pivot increases with each row and never occurred in an earlier row. Each output bit is therefore fair even given all previous output bits. **Every** fixed difference of tags has probability $2^{-128}$, including zero.

Compare the real trial with a reference run using the same secrets, sender, scheduling and relay randomness. Keep the same debits, interruptions and receiver rules, but let verification in the reference run pass only exact previously emitted frames for that slot. Before the first unauthorized match the two histories agree.

At each charged attempt on the reference path, fix the candidate and condition only on the observable reference history so far. Its refusal decisions reveal no secret comparisons. Other slots use independent keys.

- Before the first genuine transmission for this slot, the mask makes any candidate's correct tag uniform. Do not condition on future transmissions.
- After one genuine pair, its tag leaves the Toeplitz matrix uniform because each matrix admits exactly one compatible mask. For any changed input, the difference argument applies. Changing only the tag cannot succeed.

The first unauthorized match must occur at one of these reference attempts. A union bound over at most $Q$ such opportunities gives the claim. Real rejections can exclude guesses, so the conditional success probability after failures need not stay at $2^{-128}$.

## Budget for the symbolic receiver

Preassign finite caps per inbound context and direction. Their sum across all receivers and replacement batches must fit the lifetime allowance $Q$. A single slot can consume its entire domain's cap. For example, at most $2^8$ such domains with $2^{24}$ attempts each give $Q=2^{32}$ and error at most $2^{-96}$.

Apply A1.1 in order. Pre-verification refusals spend no attempts. Serialize and durably debit before each check, including genuine traffic, failures, repeats and interrupted checks. Never refund a debit. A failed tag leaves the claimed slot and interval available. The last debit may finish. At zero, stop verification in that domain. Persist budgets and spent records across restart, halt on uncertainty and never replenish by restoring a snapshot.

In the A1.1 walkthrough, wrong direction costs zero. A bad tag then a genuine frame at sequence 7 use both remaining attempts. The replay costs zero. The allowance for those two attempts contributes at most $2^{-127}$. These verdicts are synthetic. A reset to two attempts after every restart would remove the finite cap and invalidate this calculation.
