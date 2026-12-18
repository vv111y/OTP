# F2.1 · Evidence behind the December 2026 reports

Reviewed on **2026-12-18**. Dates below distinguish when an event reportedly occurred from when evidence became public. A first-party statement establishes what its author reported. Independent confirmation of a technical result requires a separate assessment of the same claim and assumptions. Missing access alone is inconclusive.

## 2 December · NSA migration guidance

**Primary evidence.** The [NSA press release, article 4662430](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/) records the recommendation and its publication on 2026-12-02. This press-room copy worked when the [primer](../../docs/foundations.md) link returned an article error. The agency describes earlier disclosures and collection of encrypted traffic without dating those events.

**Property and limits.** The agency urges faster post-quantum migration for US National Security Systems. Two concerns matter here. Recorded traffic may outlive the protection of its key exchange. Firmware signatures may depend on hardware trust anchors that are difficult to replace. The release provides no demonstration of traffic decryption, forged updates or a date when either becomes feasible.

**Reassess** if NSA supersedes article 4662430 with revised scope or priorities. Revisit which deployment assumptions apply to [device updates](../../hardware/design/data-flow.md). The recommendation itself is a policy record. Failed independent replication of an underlying technical finding would weaken that rationale while leaving the published guidance and the hardware replacement concern in place.

## 5 December · Joint laboratory disclosure

**Primary evidence.** The [OpenAI and Anthropic statement](https://openai.com/index/joint-statement-recent-advances-cryptography/) was published on 2026-12-05. It places discoveries in the preceding months and connects them to the 2 December announcement. The labs withhold the discovery timeline and give no exact notification date. Count the two announcements as linked evidence.

**Property and limits.** The labs report separate findings about mathematical weaknesses in deployed cryptography while testing unreleased models. They say these findings spare NIST post-quantum standards and pose no immediate public threat. The statement leaves the affected schemes and methods unspecified. It cannot establish which confidentiality or authenticity guarantees change, whether both groups found the same weakness, or its practical cost.

**Reassess** when an attributable disclosure identifies a scheme and security property in a [comparison baseline](../../docs/applications.md). Revisit that baseline only. If an independent assessment with equivalent access fails to reproduce the finding, mark that finding disputed and withdraw any risk estimate relying on it.

## 18 December · Report on elliptic-curve research

**Secondary evidence.** Robert McMillan's [Wall Street Journal report](https://www.wsj.com/tech/ai/chinese-researcher-stirs-encryption-fears-with-claim-of-ai-breakthrough-81947eca) appeared on 2026-12-18. The indexed article was available during review. Direct access failed.

**Primary evidence.** [Kaiyi Zhang's account](https://www.kaiyizhang.com/articles/discrete-logarithms.html) places the work between 11 and 15 December. [Hexagon record 2612.02490v1](https://hexagonmath.org/2612.02490v1) dates version 1 to 2026-12-15. Its provenance section describes substantial AI involvement and limits on human review at that version.

**Property and limits.** The theoretical claim concerns an assumption behind elliptic-curve key agreement and signatures. The author's own assessment gives no practical advantage at the illustrated deployed size. These sources do not demonstrate recovery of a session secret or a forged signature. The record does not establish a connection to the labs' private findings.

**Reassess** on a documented independent review of that version's full claim. Even a confirmed theoretical result requires separate evidence of feasibility for a named deployment before revising its risk estimate. A failed replication under matching assumptions would downgrade the theoretical claim to disputed and remove it as support for changing the elliptic-curve comparison.

None of these reports establishes the [operational assumptions](../../docs/threat-model.md) of a pad system. Continue comparing provisioning, endpoint exposure and update risks alongside computational security.
