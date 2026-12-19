# F3.1 · What can a v1 transcript reveal?

The [single-use result](../../docs/foundations.md#perfect-secrecy-conditional-on-what-is-visible) concerns ciphertext, not a conversation's existence, traffic pattern or application responses. We formulate one conditional confidentiality claim for a finite two-party v1 trial. The [v1 encoding](../../specs/communications/envelope.md), [receiver decisions](../../specs/authentication/acceptance.md) and [A1.2 authentication design](../authentication/bounds.md) remain unchanged. This is a mathematical model, not a claim about the physical device or the symbolic verifier.

## Observer and conditioning information

Let $M$ denote the vector of original plaintext byte strings to be freshly encrypted; they can be correlated with each other. Let $Z$ be the relay's initial background information. Let $S$ be an exogenously fixed send script for the finite trial: number of fresh send opportunities, public endpoints, context and direction, lengths, slot/interval allocations, sender event times and whether a reservation is abandoned. It may be correlated with the messages (for example, urgent messages may be sent sooner). An emitted frame can subsequently be lost, delayed or replayed by the relay; receiving and relay event times are not assumed fixed if they result from the relay's public-history decisions. For the claim below, condition on $Z=z,S=s$ with positive probability, and require the secrets, independent fault choices and relay's randomness to have the distributions stated below given this conditioning. In particular, $S$ is not an arbitrarily chosen conditioning event obtained from a secret-dependent execution.

Consider one active store-and-forward relay, with unlimited computation. It sees original emissions and controls all deliveries, including malformed records, duplicated/delayed frames and modified or newly constructed candidates. For this conservative model, grant it the boolean result of each actual tag comparison, or a marker that no complete comparison occurred. This is a stronger observation than a deliberate protocol reply: A1.1 specifies no such reply on refusal. We do not grant it the receiver's local display, post-decryption status or arbitrary internal state. It can adapt its next delivery to everything it has observed.

| Observation | Meaning |
| --- | --- |
| Timing, count, order, endpoints/path and record boundaries | Traffic context; the relay knows the script in this conditional claim and observes send/delivery times and its own actions. There is no in-frame timestamp. |
| 37-byte header | Version, type, direction, context identifier, sequence, offset and ciphertext byte length. Context permits linking records; sequence and offset expose allocation information, including gaps. |
| Ciphertext $N$ bytes | Full encrypted UTF-8 payload, including its exact byte length. There is no length hiding in v1. |
| 16-byte tag | Full public candidate authentication tag, distinct from the much larger secret authentication material. |
| Comparison feedback | For each delivered candidate, whether a tag comparison completed and its boolean verdict if complete. Pre-verification refusals, interruption and budget limits may suppress comparisons. Repeated attempts can expose information about authentication material. |
| Retransmissions | Exact duplicate records, including their timing and count; a relay cannot infer from identical plaintext alone that two fresh encryptions must be identical. |

The observer can already have a strong prior $P(M\mid Z,S)$, based on the public metadata or known behaviour. The question is whether the rest of the defined observation $O$ changes this conditional prior. It is not whether $P(M\mid Z,S)=P(M\mid Z)$. In a real exchange some or all of $S$ may instead be learned from observation, in which case that learning is itself an incremental disclosure.

## Assumptions fixing the boundary

- Conditioned on $Z,S$, the pad vector consists of one independent uniform byte string of the required length for each fresh send opportunity, including all directions and contexts. It is independent of the entire offered plaintext vector. No overlapping or recycled positions are used, even after abandonment, uncertain delivery, restart or cloned state. No hidden copies, device compromise or later disclosure enter this trial.
- All A1.2 Toeplitz-matrix keys and masks (one independent uniform pair per eligible provisioned authentication slot, including slots never used by the honest sender) are mutually independent and independent of the pad vector, the messages and the relay's initial information given $Z,S$, including across direction, context, slot and purpose. Each original frame has one slot and a disjoint data interval; a saved-frame retry repeats the exact bytes, not a new encryption/tag computation. A fresh retry consumes new pad positions and a new slot; if it reuses the original meaning, $M$ may contain equal entries. Auth input is the original header and ciphertext, with A1.2's fixed, injective padding inside the hash. The sender chooses inputs independently of slot secrets given its past transcript, as required by A1.2.
- Before the relay acts, the offered message vector and the exogenous script are fixed; when losing requests or processing retries, the sender does not introduce a content-dependent response outside that script. Scheduling observations do not reveal private processing duration; fault/expiry/interrupt choices and timing are exogenous or functions of the relay's public observations, not of the hidden pad, authentication key or plaintext. The relay may choose routes, delays and retry/delivery actions adaptively using public observations and its own independent randomness. Any routing choices not made by the relay are determined by the conditioned script, the public history or independent exogenous choices.
- Trusted provisioning, serial verification, one lifetime cap $Q$ across eligible domains, durable debits before every comparison and atomic spent records before decryption are as in A1.2 and the receiver acceptance rule. The state determining whether a comparison occurs (pool limits, trusted-state/expiry decisions, spent sequence/range and attempts) is independent of decrypted contents given the public history and authentication material. In particular, invalid UTF-8 still leaves a verified slot and interval spent. A2.2 models, rather than physically establishes, persistence and refusal on uncertainty.
- No extra output from decrypting or displaying a candidate reaches the relay, even if a forged candidate happens to verify. In particular, local success or error after decryption, display time, recipient reactions, reply decisions/lengths, resource or timing side channels, logs, physical access, active faults that inspect hidden data, and later disclosure of material are excluded. A1.2 likewise excludes timing/fault/partial-comparison leakage of authentication secrets beyond verification verdicts.

These assumptions intentionally exclude a live application whose next send or response timing reveals what it just read. Those effects would require a separate traffic/application model; neither assigning an opaque context nor authenticating its header removes them.

## Conditional proof

For fixed $z,s$, write $n_i$ for the byte length of fresh opportunity $i$ and $N=\sum_i n_i$. For every complete permissible plaintext vector $m$, any full candidate ciphertext vector $c$ of those lengths determines precisely one pad vector $k=m\oplus c$. (Abandoned positions can be sampled too and never shown.) Our conditional pad assumption therefore gives

$$
P(C_{*}=c\mid M=m,Z=z,S=s)=2^{-8N}.
$$

Here $C_{*}$ is the vector of conceptual fresh ciphertexts, sampled even if only a subset is eventually emitted; it does not include retransmissions as additional fresh encryptions. The same equality holds for arbitrary distributions over the contents of the length-constrained messages. This is the finite-vector form of the [single-use proof](../../docs/foundations.md#perfect-secrecy-conditional-on-what-is-visible) and of [Shannon, *Communication Theory of Secrecy Systems* (1949), section 10, Perfect Secrecy](https://www.cs.virginia.edu/~evans/greatworks/shannon1949.pdf).

Let $A$ be the independent vector of authentication secrets and $U$ fix the exogenous receiver configuration (determined by $z,s$ or independently sampled), independent fault choices and the relay's independent randomness. Given $Z,S$, the random parts of $U$ are jointly independent of the vector of messages, pads and authentication secrets; actual event choices may depend on public history. Under the assumptions above, $(C_{*},A,U)$ is independent of $M$ given $Z,S$. Every component of $O$ is a function of $z,s,C_{*},A,U$:

1. Original emission selects a fresh script entry, attaches its public header and the deterministic A1.2 tag on header and ciphertext. The authentication computation needs no plaintext; the independent tag mask makes each fresh tag uniform for a fixed hash key and input, but the proof below does not presume that later feedback is independent of that key.
2. Saved-frame retransmission selects the exact already formed record. Public history selects the relay's next action and its timing. Once the relay's randomness is fixed, two equal public histories lead to the same next action.
3. The receiver's decision to compare uses its bounded public parsing and modeled state. Its comparison depends on the candidate's authenticated input, supplied tag and corresponding authentication secrets. A failed comparison retains its debit, and a verified candidate commits its sequence and interval before decoding. Thus both the modeled comparison feedback and the new state relevant to future comparisons can be computed without inspecting decrypted content. Even an unauthorized successful comparison has the same independence in this narrowly defined observation model. No post-decryption outcome feeds back into the script or observed timing.

Induction over the finite event order shows that $O=f(z,s,C_{*},A,U)$, including adaptive relay actions. This is not an assertion that authentication feedback is independent of authentication keys: fixing $A,U$ simply makes it possible to simulate that feedback from the ciphertext vector. For every possible observation $o$,

$$
\begin{aligned}
P(O=o\mid M=m,z,s)
&=\sum_{c,a,u:\,f(z,s,c,a,u)=o} P(C_{*}=c,A=a,U=u\mid z,s) \\
&=P(O=o\mid z,s).
\end{aligned}
$$

The sum writes the discrete case; with continuous public timing or exogenous variables use the corresponding probability measure on events. By Bayes' rule for any observed event of positive conditional probability,

$$
P(M=m\mid O=o,z,s)=P(M=m\mid z,s),\qquad I(M;O\mid Z,S)=0.
$$

This is conditional confidentiality, not an unconditional perfect-secrecy claim for full conversations. It does not require replacing the real authentication function by the symbolic receiver's oracle or treating each rejected guess as an independent event with probability $2^{-128}$.

**Separate integrity condition.** [A1.2](../authentication/bounds.md#why-adaptive-retries-are-covered) bounds the probability of ever verifying an unauthorized frame in the trial by `min(1,Q/2^128)` under its own assumptions. Its reference-history argument is necessary because real rejections can constrain later guesses. [Portmann's primary analysis](https://arxiv.org/abs/1202.1229) likewise identifies acceptance/rejection feedback as a source of information about authentication keys under reuse. F3.1 assumes independent data and authentication pools: the feedback does not by itself reveal plaintext in this model. It does not establish authentication, validate key reuse, bound the consequences of forgery outside the stated boundary, or assert that a forged plaintext cannot appear. The A2.1 symbolic verdicts offer no cryptographic evidence. Actual authentication vectors and implementations remain A3 work.

## Negative control: the prior changes before the ciphertext is interpreted

Give the relay initial prior $P(M=\texttt{A}\mid Z)=P(M=\texttt{BB}\mid Z)=1/2$. The messages are synthetic strict UTF-8 text of one and two bytes. Send at the same time in the same direction and context. For every pad and tag, the v1 record is 54 bytes for `A` and 55 bytes for `BB`. The public length field discloses the same difference. Observing the 54-byte record makes $P(M=\texttt{A}\mid Z,\text{length}=54)=1$ rather than $1/2$. The relay needs no computation on the secret material. If instead two one-byte messages are sent at different deterministic times according to their meaning, those times can distinguish them just as completely. In both cases the conditional theorem remains true: the metadata itself resolves the prior.

The same boundary fails when a downstream action leaks content, or if fresh encryption reuses a pad interval. For the latter case $C_1\oplus C_2=M_1\oplus M_2$, so two known candidate message pairs with different pairwise XOR values can be separated even at equal lengths. A copied permission or restored state that enables fresh reuse is not an exact retransmission; [L2.3](../lifecycle/live-results.md) exhibits the lifecycle counterexample. Conversely, a saved duplicate gives the same ciphertext and tag because it is a copy of the same observation, not a new OTP draw.

## Small reproducible observer witness

Run from the repository root:

```sh
python3 -m unittest discover -s tests -p test_transcript.py -v
```

The [test](../../tests/test_transcript.py) uses the existing v1 codec and A2.1 receiver. For two one-byte messages under all 256 one-byte synthetic pad values, it records the complete wire bytes and event schedule of a changed candidate, exact retry and replay, and only actual comparison feedback (no comparison produces a separate marker). The histogram of these observations is identical in the two equal-length cases, despite different local displays. A second check extracts the public size and length from real v1 encodings of the unequal-length counterexample. The witness uses a constant dummy tag and the exact-emission symbolic verifier, not A1.2 authentication. Enumeration proves neither a cryptographic tag bound nor the finite-vector theorem for arbitrary trials; that argument is the derivation above. It tests that the selected observer and v1 representation actually yield the stated small positive and negative controls.

The next proof question is how to model adaptation to traffic metadata without assuming a known exogenous schedule (F3.2/C2.2), and how application/coordination outputs can be permitted without silently enlarging this confidentiality claim. No operational security or availability conclusion follows.
