# Research charter

**Started 2026-12-18 · Experimental · Synthetic data only**

## Intended use

Two trusted correspondents meet in person before separating. Later they exchange low-volume, high-value text over a relay they do not trust. The value of secrecy may outlast the algorithms used by today's services. The proposed device has its own display and input. Physical provisioning, device construction and the choice of transport remain open questions.

The research asks when an authenticated OTP system would justify its cost and risk. Assess it against a maintained hybrid end-to-end messenger and a system with an independently provisioned symmetric secret. Include the effect of losing a device containing future key material. Evaluate recovery-key custody separately.

## Criteria for a viable design

1. State the confidentiality assumptions, message-length leakage and maximum traffic volume. Account for fresh authentication material, gaps and losses along with payload.
2. Demonstrate how senders avoid reusing any pad position across failures. Include restoration of old persistent state, pre-output snapshots and cloned devices. When usage is uncertain, stop or retire the affected material.
3. Specify independent authentication, replay handling and what a recipient actually sees after corruption, delay or loss. Quantify forgery risk across the expected lifetime.
4. Show what trusted hardware, human checks and operational costs remain. Record where compromising one endpoint exposes future messages.
5. Obtain independent cryptographic and implementation review before considering real traffic. A simulation establishes only what follows from its assumptions.

## Decision rule

Proceed from models to a dummy-data bench prototype only if there is a credible way to maintain unique allocation offline and authenticate messages with bounded risk. If that requires continuous connectivity, unverified erasure or unrealistic user discipline, record the limitation and evaluate a smaller use case. A finding that deployment is impractical is a useful result.

## Scope

Exclude general internet tunnelling, bulk disk encryption and production deployment from the initial study. Keep the components independent so that failure-analysis tools can be reused with other key-management designs. No production keys, account access, private messages or hardware changes are needed.
