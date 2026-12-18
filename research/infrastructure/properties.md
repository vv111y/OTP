# I1.2 · What survives a credential leak?

**Public documents checked 2026-12-18.** These are conditional protocol comparisons for the [application trials](../../docs/applications.md). No service, account, installed client or negotiated connection was inspected. A release default cannot establish what two peers used.

## Establishment and identity

| Protected path | How the peers establish keys | What binds the peer |
| --- | --- | --- |
| Signal, one-to-one Triple Ratchet session | PQXDH combines elliptic-curve Diffie–Hellman (DH, here X25519) with a post-quantum encapsulation. The Triple Ratchet mixes Double Ratchet and sparse post-quantum message keys. | Assume known contacts compare safety numbers in person and repeat after a change. The association with a person comes from that independent check. PQXDH revision 3 still relies on classical authentication. |
| OpenSSH, client to server | Assume the peers select `mlkem768x25519-sha256`. They hash the ephemeral ML-KEM-768 and X25519 secrets together. | The client checks the server's signature against a previously trusted host key. The server separately verifies an authorized user's signature bound to the session. Assume Ed25519 for both here. Hybrid key exchange alone selects neither signature. |
| WireGuard, tunnel peer to peer | `Noise_IKpsk2_25519_ChaChaPoly_BLAKE2s` uses static and ephemeral Curve25519 DH. The optional symmetric input is 32 zero bytes when absent. | Each peer trusts a provisioned static public key. Allowed IP ranges bind that key to inner addresses. A tunnel peer can be a gateway for many users. |
| WireGuard with a per-peer pre-shared key (PSK) | Same exchange with an independent uniform 32-byte secret for this pair, provisioned separately and mixed into the response before transport keys are derived. | The initiator checks the PSK-dependent response. The responder confirms the initiator's PSK possession only on receiving the first valid transport packet under the new keys. It may be empty. Neither check identifies a person. |

## Forward secrecy and recovery

First give a passive recorder the protocol transcript, then the listed long-term credential after old traffic keys and ephemeral secrets have been erased. Separately, let an observer briefly copy live session state and then lose access. Assume honest peers, fresh randomness and intact cryptographic assumptions. Recovery concerns **future** traffic after that snapshot. It cannot retract copied plaintext or end continuing control of an endpoint.

| System | Later credential leak and recorded traffic | After a temporary state compromise |
| --- | --- | --- |
| Signal | Identity key theft enables impersonation without revealing erased message keys. Under classical assumptions, using and deleting either a curve or a post-quantum one-time prekey protects the initial secret against later theft of the recipient's identity key and remaining prekeys. Without either, leaking the recipient's identity and both matching signed prekey secrets exposes the initial secret. | Retained skipped keys can expose earlier messages. Fresh exchanges can restore secrecy against a now-passive observer. With ML-KEM Braid, the post-quantum bound requires two new sparse key outputs to be mixed in. Loss can delay these beyond two messages. A stolen identity key still requires replacement and verification. |
| OpenSSH | A later host or user signing-key leak does not yield the old hybrid exchange secret. It risks future impersonation wherever that key remains trusted. | A copied traffic key exposes its key period. A fresh authenticated exchange can restore traffic secrecy against a passive observer. Rekeying preserves the session identifier and existing authorization. Stolen credentials and unauthorized sessions require separate action. |
| WireGuard without PSK | Static private keys alone do not reveal old transport data while ephemeral DH holds. The responder's private key does expose initiator public keys in recorded handshakes. | A fresh honest handshake replaces exposed transport keys. A stolen static credential remains usable for impersonation until trust changes. |
| WireGuard with PSK | Even exposure of both static keys and the PSK leaves the ephemeral DH barrier under classical assumptions. The same initiator identity leak applies because the PSK enters later. | New handshakes refresh transport keys but reuse the PSK. A snapshot containing both static and symmetric credentials defeats the extra possession check until credentials change. |

**Change the recorder's capabilities.** If recorded Curve25519 exchanges later become solvable, ordinary WireGuard loses the protection of DH. A still-secret PSK adds a symmetric barrier. Exposure of that reused PSK as well removes the barrier for all recorded sessions using it. This gives no post-quantum forward secrecy from the PSK alone. It is a reusable key derivation input, unlike the fresh material consumed by a [one-time pad](../../docs/foundations.md).

The selected SSH hybrid retains an ML-KEM contribution under that scenario. For Signal, using and deleting a post-quantum one-time prekey still protects the initial secret against later theft of the recipient's identity key and remaining prekeys. Deleting only the curve one-time prekey no longer suffices. If the session used the last-resort post-quantum prekey, later theft of its private half reveals the initial secret once the curve fails. Later ratchets may limit the damage. These are computational claims about completed exchanges. They assume authentication held at the time.

## Metadata and endpoints

A network observer can compare visible addresses, timing and traffic volume in every case.

- **Signal.** The service needs a destination. Sealed sender reduces direct sender information available to the service. Timing and IP correlation remain possible. A network observer of the client-to-service link need not learn the recipient.
- **SSH.** Initial identification strings, algorithm offers and the server host public key are visible before transport encryption. The server receives the user identity and terminates the protected session.
- **Both WireGuard profiles.** Outer UDP endpoints, packet sizes, receiver indices and counters remain visible. A gateway sees decapsulated IP packets. Any onward protection depends on the next layer.

## Evidence and scope

- **Signal.** [PQXDH revision 3, updated 2024-01-23, §§2–4.10](https://signal.org/docs/specifications/pqxdh/), [ratchets revision 4, 2025-11-04, §§6–8](https://signal.org/docs/specifications/doubleratchet/) and [ML-KEM Braid revision 1, updated 2025-09-26](https://signal.org/docs/specifications/mlkembraid/). The [2025-10-02 rollout](https://signal.org/blog/spqr/) describes a transition. This comparison assumes the selected session uses the new ratchet. [Safety numbers](https://support.signal.org/hc/en-us/articles/360007060632-What-is-a-safety-number-and-why-do-I-see-that-it-changed), [automatic key verification, 2026-08-11](https://signal.org/blog/automatic-key-verification/) and [sealed sender, 2018-10-29](https://signal.org/blog/sealed-sender/) distinguish key consistency, contact verification and routing.
- **OpenSSH.** [10.0, 2025-04-09](https://www.openssh.org/txt/release-10.0) made the chosen exchange the preferred default. [10.6, 2026-10-06](https://www.openssh.org/txt/release-10.6) separately enabled a hybrid signature option. See [RFC 10042, August 2026, §§2 and 5](https://www.rfc-editor.org/rfc/rfc10042.html), [RFC 4253, §§4, 7 and 9](https://www.rfc-editor.org/rfc/rfc4253.html) and [RFC 4252, §7](https://www.rfc-editor.org/rfc/rfc4252.html).
- **WireGuard.** [Noise revision 34, 2018-07-11, §9](https://noiseprotocol.org/noise.html) specifies the PSK position. Compare the first and second messages in the [WireGuard protocol](https://www.wireguard.com/protocol/) with [cryptokey routing](https://www.wireguard.com/) and [known limitations](https://www.wireguard.com/known-limitations/). These project pages are unversioned. The comparison covers the named handshake, without an external key rotation service.
