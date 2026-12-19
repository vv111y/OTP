# C2.1 — synthetic two-endpoint exchange

Run from the repository root:

    python3 -m reference.communications.exchange
    python3 -m unittest discover -s tests -p test_exchange.py -v

This reference composes actual bytewise XOR, the existing v1 codec and the
A2.2 receiver. It is a synthetic executable model, not a cryptographic
communications product. The independently fixed test vectors are:

| Direction | UTF-8 plaintext bytes | Data pad bytes | Ciphertext bytes |
|---|---|---|---|
| 0 (A to B) | 763121 | d783e2 | a1b2c3 |
| 1 (B to A) | e29c93 | 010203 | e39e90 |
| 0, after burning first 3 bytes and first slot | 616263 | 010203 | 606060 |

For the first two vectors, sequence and offset are zero, length is three,
context is 000102030405060708090a0b0c0d0e0f. For the third vector, sequence
is one, offset is three. The tests fix the entire encoded records, including
the 16 zero tag bytes, without deriving expected bytes from the encoder.

## Allocation and emission model

Provision one immutable synthetic backing byte block once for exactly one
paired context. Its four half-open regions are data 0, authentication 0,
data 1, authentication 1. The example capacities of six data bytes and two
authentication slots per direction yield regions [0,6), [6,8336),
[8336,8342), and [8342,16672). Authentication slots debit the illustrative
4,165 bytes each from A1.2, not actual cryptographic key use; the verifier
does not read the authentication bytes. Identical byte values at two
positions are not overlapping allocations, nor evidence of entropy.
Matching data-pad copies are available at each direction's sender and
opposite receiver. The v1 wire exposes its header, ciphertext and dummy tag;
it does not receive either pad copy, original text or local decisions.

For each valid fresh send, one protected modeled engine advances both
directional cursors before any output. It exposes neither a reservation
handle nor a first-output permission to the local caller. Copied Endpoint
handles share this engine. Abandonment burns both allocations without
release; a lost receipt after release has the same local timeout. Retry
publishes only the most recently saved immutable complete frame; it neither
reencrypts nor allocates. A new successful reservation clears previous saved
material. Modeled sender restart loses the saved frame but retains the
protected cursors. Exhaustion of either pool prevents any fresh output,
without rolling cursors back. No new sender state is derived from receiver
acceptance, relay history or external acknowledgements.

A trusted first-release oracle recognizes exactly the frames emitted by
the protected sender and does not consult the relay log. Publishing arbitrary
bytes to the opaque wire does not enroll them. The oracle deliberately
provides an ideal symbolic verdict while every wire tag is all zero.
It is not a distributed verification mechanism, tag construction, or
evidence of forgery resistance. A3.2/C2.3 must supply and integrate actual
verified authentication before any such claim.

## Receiver and local handoff

The recipient presents incoming opaque bytes to the existing A2.2 restart
model. The model performs v1 parsing, domain and pool checks, durable-modeled
attempt debit, symbolic verification, and spent-interval commit; only then
does the decrypt callback perform actual XOR, followed by strict UTF-8
decoding. The returned immutable local Decision carries the local peer label
and committed text on acceptance (the inherited field name is display).
The internal callback called display by A2.2 is intentionally non-presenting
here; the reference renders nothing automatically. This accepted Decision
is C4.2's future post-commit/pre-presentation handoff for local interpretation.
There is no automatic reply to the sender. A2.2's AFTER_DISPLAY injected
fault refers to the non-presenting callback in this wrapper, not an actual
rendering event.

Tests observe the committed debit before verifier invocation and committed
spent interval before decryption; crash after commit yields no result,
performs no XOR, and a retry is refused as replay. A deliberately mismatched
receiving pad is a negative provisioning control: an authentic-symbolic
frame producing invalid UTF-8 is spent but yields no text. Forged, altered,
malformed and wrong-domain inputs are refused with inherited attempt behavior.

## Scope and limits

Calls in this model are serialized and non-reentrant, and protected cursor
advance, first release/oracle enrollment, attempt debit and spend commit
are modeled trusted events. Relay clients may copy and submit bytes, not
inspect trusted Python internals or override wire callbacks. Duplicate
provisioning of another SyntheticPair from the same material, reflection,
direct state duplication, rollback or cloning the protected engine,
concurrency, and process/power-loss durability are outside this model;
the earlier L2.3 counterexample still applies where those assumptions fail.
There is no real key generation, entropy evidence, physical pad storage,
erasure, recovery, filesystem persistence, network transport or actual
authentication. These results do not justify operational use, physical
isolation, metadata confidentiality or a security guarantee.
