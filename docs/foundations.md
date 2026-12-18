# F1 · What a one-time pad can guarantee

Suppose someone records a message today and can afford unlimited computation decades from now. What could they learn from the recording? The answer depends on which parts of the communication they can observe.

## Why study this now?

Three developments in December 2026 motivated this investigation.

- **2 December.** The [US National Security Agency](https://www.nsa.gov/Press-Room/News-Highlights/Article/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/) urged national security systems to accelerate post-quantum migration. It cited collection of encrypted traffic for later decryption and the difficulty of updating hardware trust mechanisms.
- **5 December.** [OpenAI and Anthropic](https://openai.com/index/joint-statement-recent-advances-cryptography/) reported mathematical weaknesses identified independently with unreleased models. The labs said these findings left NIST post-quantum standards unaffected and posed no immediate threat to the public.
- **18 December.** [The Wall Street Journal](https://www.wsj.com/tech/ai/chinese-researcher-stirs-encryption-fears-with-claim-of-ai-breakthrough-81947eca) reported a separate claim of AI-assisted theoretical progress concerning elliptic-curve cryptography. The report described no practical break of deployed systems.

These developments raise a question about how long computational assumptions will hold. They provide no evidence that a particular pad device is safe. Compare each proposed design with maintained post-quantum and hybrid alternatives under the same failure conditions.

## Perfect secrecy, conditional on what is visible

Let $M$ be an $n$-bit message and $Z$ the observer's background information, including any known traffic context. The parties must share a secret $n$-bit pad $K$ that is uniformly random, independent of the pair $(M,Z)$ and used only once. Send $C=M\oplus K$.

For any fixed message and context, exactly one pad produces each possible ciphertext. All of those pads have the same probability. Thus $P(C=c\mid M=m,Z=z)=2^{-n}$. Bayes' rule gives [Shannon's perfect secrecy](https://doi.org/10.1002/j.1538-7305.1949.tb00928.x) in conditional form.

$$
P(M=m\mid C=c,Z=z)=P(M=m\mid Z=z),\qquad I(M;C\mid Z)=0.
$$

If a model already assigns a 90% chance to a particular reply given the timing and participants, observing the ideal ciphertext leaves that estimate at 90%. Timing alone may have been highly informative. Length, tags, error responses, device logs and later disclosure of pad material all need separate analysis.

A deterministic generator expanding a 256-bit seed into a gigabyte can produce at most $2^{256}$ distinct outputs. It cannot sample uniformly from all gigabyte strings. A deterministic generator can still support computational security. The perfect-secrecy proof requires fresh entropy for every payload bit.

## Integrity and freshness require separate evidence

An [unauthenticated pad](https://link.springer.com/chapter/10.1007/978-3-031-33386-6_1) allows an intermediary to alter the message. A candidate design should authenticate the ciphertext and an unambiguous encoding of the direction, conversation, pad identity, position, length and sequence number. A genuine old packet still has a valid tag. The receiver must remember prior deliveries across restarts and reject replays before releasing plaintext.

[Wegman–Carter authentication](https://arxiv.org/abs/1202.1229) can bound forgery risk even against an adversary with unlimited computing power. The analysis requires an appropriate keyed universal hash family and a fresh, independent secret mask for each new tag. Keep these secrets separate from payload material. Any reuse of the hash key must follow the proof's assumptions, including how the receiver handles attempts and exposes verification results.

For a construction with composable error $\varepsilon$ per round, budget at most $q\varepsilon$ across $q$ covered rounds. For example, $2^{20}$ rounds at $2^{-100}$ give a bound of $2^{-80}$. This is illustrative. A proposal must justify the bound for its message sizes and verification policy, account for rejected attempts and determine when to stop. Tag length alone cannot establish that budget.

[Experiment 01](01-allocation.md) tests just one prerequisite, unique allocation across recovery. The [threat model](threat-model.md) records what remains outside that test.
