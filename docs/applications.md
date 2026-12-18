# Where would a one-time pad help?

A pair of people who can meet today may need to exchange a secret years from now. That gap makes advance distribution worth studying. It also gives a thief years to acquire unused material. Compare both risks against the [threat model](threat-model.md).

## Hypotheses to test

These are proposed trials. Before each one, publish the workload, adversary, replenishment interval, delivery deadline and acceptable cost. Use synthetic traffic. Record abandoned sends, manual steps and exposure after loss alongside throughput. Reject any design that reuses material for fresh encryption.

| Use case | Starting hypothesis | Evidence that would change the assessment |
| --- | --- | --- |
| Personal and family messages | Two regular contacts could manage occasional sensitive texts. | A phone replacement or missed meeting strands a correspondent before the next planned exchange. |
| Confidential R&D | Small teams could protect selected long-lived research notes. | A departing member can still read new traffic, or reissuing pairwise material exceeds the team's budget. |
| Emergency communication | Pre-positioned material could support short alerts over an intermittent relay. | [The symbolic receiver displays a late first alert](../research/endpoints/decisions.md#first-delivery-can-already-be-late). This fails the emergency profile even with correct replay rejection. A candidate must also deliver genuine alerts by the deadline. |
| Voice, video and files | Voice should outlast video on the same pad. Large files may dominate both. | Measure actual encoded bytes, fresh authentication costs and losses in both directions. Revisit the ranking if required quality or transfer frequency changes it. |
| Remote administration | Hybrid SSH should make unattended recovery easier. | A pad design restores service within the same deadline after a server rollback without local intervention or weaker identity checks. |
| Network storage and disk encryption | Bulk pads should be costly for frequently rewritten volumes. | Count every changed block and retained snapshot. Reconsider if an offline workload fits its custody budget and improves protection after theft. |
| VPNs and general web traffic | Advance distribution appears impractical across changing peers. | Demonstrate provisioning for new peers within budget and identify exactly where protection ends. A tunnel to a gateway still leaves the onward path to evaluate. |
| Compromised endpoints | Separating the relay can contain compromise of the relay alone. | A synthetic plaintext marker reaches the relay's screen, logs, clipboard, backups or AI context. Compromise of trusted input or display invalidates the premise. |

The baseline's emergency result limits that design's use. Study [optional message metadata and coordination](coordination.md) as a separate profile for sender-declared validity, recipient decisions and requested responses. Assess both human and software actors. Publish the baseline's failure even if a later policy handles expired information safely. None of these features guarantees timely delivery.

## Comparison systems

- **Messaging.** Compare [Signal's hybrid Triple Ratchet](https://signal.org/blog/spqr/) with pre-positioned material. Measure which future messages remain exposed after a temporary compromise ends. Compare [safety numbers](https://support.signal.org/hc/en-us/articles/360007060632-What-is-a-safety-number-and-why-do-I-see-that-it-changed) in person with a known contact and repeat after a key change.
- **Infrastructure.** Record the negotiated [OpenSSH hybrid key agreement](https://www.openssh.org/pq.html) separately from host and user authentication. Compare [WireGuard](https://www.wireguard.com/protocol/) with and without an independently provisioned 32-byte symmetric secret per peer. This reusable secret adds protection but provides [no post-quantum forward secrecy by itself](https://www.wireguard.com/known-limitations/).
- **Endpoint exposure.** An OS assistant may see text after decryption. On macOS 27, [Signal recommends](https://signal.org/blog/protecting-your-privacy/) adding Signal to **System Settings → Siri → Excluded Apps**. Test proactive access separately from screenshots and other capture paths.

## Recovery-key custody

For an offline recovery key `S`, the [two-share XOR construction](https://joyofcryptography.com/ss/) stores `R` and `S XOR R` separately. With a fresh independent uniform `R` of the same length, either share alone reveals nothing about `S`. Losing either prevents reconstruction.

Compare a vetted 2-of-3 Shamir implementation across independent locations. Any two valid shares recover the key, so one can be lost. Any two stolen shares also suffice. Test every pair with dummy data, then model corrupted shares and correlated site failures. [Threshold secrecy](https://csrc.nist.gov/glossary/term/key_share) covers the shares. Archive encryption, share integrity and the reconstruction device each need separate review. Never restore spent pad material as part of a recovery drill.
