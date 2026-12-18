# Threat model

## Security claim under study

For a fixed-length message M and an independent, uniformly random, secret pad K of the same length, observing C = M XOR K alone does not change the probability distribution of M. An observer may still predict M from context. A deterministic expansion of a short seed does not supply the entropy required for that guarantee.

The claim concerns the ciphertext of a single use. Any larger claim must account for all observable outputs, including authentication tags, length, timing, error behaviour and retransmissions. Authentication requires its own mechanism and assumptions.

## Proposed boundary

The correspondent enters and reads text on a dedicated device. A separate networked computer or phone relays opaque traffic. The project has no such hardware yet. In experiment 01, only the allocation decision and the release of synthetic positions are represented.

| Event or actor | Desired behaviour | Open risk |
| --- | --- | --- |
| Passive recorder with arbitrary future computing power | No extra evidence of content from protected payload | Timing, length, identities and external context can still reveal information |
| Active relay | Reject modifications and replay before displaying plaintext | A relay can always delay or discard traffic |
| Power loss or ambiguous storage result | Consume uncertain positions permanently or halt | Atomicity of the real storage medium is unknown |
| Restored or duplicated sender | No position is released twice for new encryption | A copied live reservation may bypass an otherwise sound counter |
| Stolen device | Bound exposure of past and future material | A local copy of unused material may expose all future traffic using it |
| Compromised trusted input, display or firmware | Treat the endpoint as compromised | No confidentiality guarantee for plaintext exposed there |
| Duplicate or biased provisioning | Refuse demonstrably invalid batches and investigate | Health checks alone cannot establish independence, uniformity or absence of a hidden copy |

## Matters to keep separate

- Distinct directions and purposes require disjoint material. Renaming an existing pad cannot make its contents fresh.
- Retrying transmission of the same authenticated packet and encrypting a new message are different operations. The model treats every send request as new.
- A monotonic counter can prevent some rollback failures. It cannot revoke an already copied permission to emit. Specify whether a snapshot includes live memory.
- A test observer records violations. It is external to the sender and has no power to prevent them.
- Recovery shares can protect a stored key. The encrypted archive still depends on its own cipher and implementation.

## Reading

- [Katz, The One-Time Pad](https://www.cs.umd.edu/~jkatz/crypto/f02/lectures/crypto_notes.pdf) — definition and proof of perfect secrecy.
- [Lugrin, One-Time Pad](https://doi.org/10.1007/978-3-031-33386-6_1) — limits of key exchange, authenticity and integrity.
- [Signal, post-quantum ratchets](https://signal.org/blog/spqr/) — comparison for forward secrecy and recovery after compromise.
- [NIST, split knowledge](https://csrc.nist.gov/glossary/term/split_knowledge) — distinction between protecting key shares and protecting payloads.
