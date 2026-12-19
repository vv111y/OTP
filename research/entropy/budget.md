# E1.2 · Conditional entropy budget for one retained block

This is a **hypothetical calculation, not an estimate of any physical source**. The [source models](sources.md) identify observations and faults that may invalidate its assumptions. Neither source has earned any pad bits.

## Candidate, selection and observer

Consider a fixed-length candidate block $X$ of $n=100000$ raw bits, before deciding whether to retain it. Let $Z$ denote the classical observer's information at this stage: design, observable environment and timing, restart history, discarded events, previous attempts, previous outputs and any other relevant public transcript. For either source, choose a candidate boundary at which all earlier selection (for example, the exclusion of ambiguous detector clicks) is already accounted for by the model. Include such selection information in $Z$; do not apply a bound for preselection samples to a differently distributed retained stream.

Assume, for illustration only, that at **every** reachable observer value and bit prefix,

$$
\max_{b\in\{0,1\}}\Pr(X_i=b\mid Z=z,X_{<i}=x_{<i})\le 3/4.
$$

The prefix includes all earlier bits, even if the observer did not actually see them. This is a joint predictability assumption, not a claim of independent bits. The product rule bounds the probability of every whole block given $z$ by $(3/4)^n$. Define classical average guessing probability and conditional min-entropy by

$$
p_g(X\mid Z)=\sum_z \Pr(Z=z)\max_x \Pr(X=x\mid Z=z),\qquad H_{\min}(X\mid Z)=-\log_2 p_g(X\mid Z).
$$

Hence $H_{\min}(X\mid Z)\ge\lfloor n\log_2(4/3)\rfloor=41503$ bits. Fair individual marginals would not suffice: a block consisting of copies of one unknown fair bit has at most one bit of entropy. Shared clocks, power, detectors and fixed restart states can couple samples and channels. Do not add their separate estimates without a joint bound.

Now let $A=1$ mean the whole candidate passes the retention rule. Discard partial or rejected blocks; release no extracted bits from them. Suppose the chance of accepting a candidate is at least $2^{-a}$ with $a=1$ in this model. Selection may depend on $X$ and $Z$. On the retained distribution,

$$
\begin{aligned}
p_g(X\mid Z,A=1)&=\frac{\sum_z\max_x\Pr(X=x,Z=z,A=1)}{\Pr(A=1)}\\
&\le\frac{p_g(X\mid Z)}{\Pr(A=1)}.
\end{aligned}
$$

The acceptance event therefore costs up to $a$ bits of the **guaranteed lower bound**, not a claim that exactly $a$ bits were lost. On that accepted distribution suppose a further public diagnostic/selection record $L$ has at most $2^l$ possible values, with $l=256$ (e.g. a fixed 256-bit record, including any release metadata not already in $Z$). Summing maxima over at most $2^l$ values of $L$ bounds the increase in guessing probability by a factor $2^l$. Denote the final observer information by $E=(Z,L)$ on $A=1$. The retained entropy bound is

$$
k=\max(0,\lfloor n\log_2(4/3)\rfloor-a-l)=41246\text{ bits}.
$$

Selection is charged separately from additional disclosed information; do not count a disclosure both here and in the initial predictability assumption. The prefix bound and acceptance floor must be re-established for each eligible attempt conditional on its history if this procedure is repeated after failures. Unknown selection probabilities, unbounded release timing or records, unaccounted correlations, an exposed buffer, or a repeatable restart sequence would defeat credit; halt rather than substitute the illustrative parameters. No entropy is assigned to rejected samples or to the event of passing a check.

## Extractor and error convention

For the retained distribution, choose a fresh public uniform binary Toeplitz hash seed $S$, independent of the pair $(X,E)$, and set $Y=T_S X$ over the binary field. For an $m\times n$ matrix the entries are $T_{ij}=S_{n-1+i-j}$, with $0\le i<m$ and $0\le j<n$. There are $n+m-1$ seed bits. This is a two-universal family: for distinct inputs their difference $d$ is nonzero. If its first set bit is at $j$, each consecutive row of $T_S d$ has a new uniform pivot $S_{n-1+i-j}$ plus terms of smaller index. Thus $T_S d$ is uniform and the collision probability is $2^{-m}$.

Use the unsmoothed classical strong leftover-hash bound with statistical distance (total variation, half the $L^1$ norm). See [Tomamichel, Schaffner, Smith and Renner, *Leftover Hashing Against Quantum Side Information*, IEEE Transactions on Information Theory 57(8), 2011, equation (6) and Theorem 6](https://arxiv.org/abs/1002.2436), DOI [10.1109/TIT.2011.2158473](https://doi.org/10.1109/TIT.2011.2158473). For clarity, here is the bound with the **actual** marginal of the observer and seed, rather than minimizing the distance over alternative observer states:

$$
\Delta\big((Y,S,E),(U_m,S,E)\big)\le\tfrac12\sqrt{2^{m-k}},
$$

where $U_m$ is independent uniform $m$-bit material. To see this, fix $E=e$, let $p_x=\Pr(X=x\mid E=e)$ and let $q_s$ be the resulting distribution of $Y$ for seed $s$. Two-universality yields $\mathbb E_s\sum_y q_s(y)^2\le 2^{-m}+\sum_x p_x^2$. Cauchy–Schwarz bounds $\sum_y|q_s(y)-2^{-m}|$ by $\sqrt{2^m\sum_y(q_s(y)-2^{-m})^2}$. Averaging over $s,e$ and using concavity of square root gives the inequality, since $\mathbb E_e\sum_x p_x^2\le p_g(X\mid E)\le2^{-k}$. It is a joint distance, averaged over seeds and observer values, not a guarantee for every individual seed or rare transcript. No bound against quantum side information is established here.

Budget a 128-bit entropy margin, round the output down to whole bytes, and emit nothing when that leaves fewer than eight bits:

$$
m=\max\left(0,8\left\lfloor\frac{k-128}{8}\right\rfloor\right).
$$

For positive output the distance is at most $2^{-65}$, which meets an illustrative single-block target of $2^{-64}$. The margin, target and original parameters are research choices, not approved system-wide error thresholds. The seed is public and can be longer than the output; its independent uniform generation is an additional requirement, not an entropy gain. Do not derive it from the same raw block, assume fixed hash constants supply this guarantee, allow adversarial seed selection, or selectively release outputs based on the seed. Require fresh independent seed bits per retained block; seed reuse, fault tolerance, output authenticity and actual generation are not established by this calculation.

## Calculation and sensitivity

| Hypothetical condition | Initial bound | After selection and disclosure | Output bits (bytes) | TV upper bound | Required seed bits |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prefix guessing $3/4$, acceptance $\ge1/2$, 256-bit record | 41,503 | 41,246 | 41,112 (5,139) | $2^{-68}$ | 141,111 |
| Guessing $4/5$, other assumptions unchanged | 32,192 | 31,935 | 31,800 (3,975) | $2^{-68.5}$ | 131,799 |
| Acceptance only $\ge1/16$ | 41,503 | 41,243 | 41,112 (5,139) | $2^{-66.5}$ | 141,111 |
| 1,024-bit record | 41,503 | 40,478 | 40,344 (5,043) | $2^{-68}$ | 140,343 |
| Known sequence (e.g. restart-aligned alternating bits), guessing 1 | 0 | 0 | 0 (0) | No output | 0 |

Reproduce the integer accounting using Python 3 (the ratio of powers avoids floating-point rounding in the entropy floor):

```sh
python3 - <<'PY'
n = 100_000
for label, num, den, select, leak in [
    ('base', 3, 4, 1, 256), ('more predictable', 4, 5, 1, 256),
    ('stricter selection', 3, 4, 4, 256), ('more leakage', 3, 4, 1, 1024),
    ('known', 1, 1, 1, 256),
]:
    k0 = ((den**n) // (num**n)).bit_length() - 1
    k = max(0, k0 - select - leak)
    m = max(0, ((k - 128) // 8) * 8)
    print(label, k0, k, m, m//8, n+m-1 if m else 0,
          f'2^-{1+(k-m)/2:g}' if m else 'no output')
PY
```

The zero-output case is a negative control: a known alternating sequence may pass the two health checks in [E1.1](sources.md) but cannot yield secret output. The base example's 5,139 bytes would cover one [A1.2 candidate](../authentication/bounds.md) byte-aligned fresh authentication slot (4,165 bytes), leaving 974 bytes for payload, **only** as an illustrative joint near-uniform input budget. The authentication and payload partitions must remain disjoint, and splitting does not give separately independent exact uniform keys. The more-predictable example cannot even fund one such full authentication slot. Seed provisioning costs are not included in secret output; no device throughput, net generation rate or system capacity is established.

The [exact OTP secrecy argument](../../docs/foundations.md) requires genuinely uniform, independent and never-reused secret pad material. Extracted output under the stated hypotheses is only statistically close to uniform with respect to the specified observer. Replacing ideal joint secret bits by these bits changes the resulting distributions by at most the stated distance under the same subsequent processing of $(Y,S,E)$ (and independent auxiliary randomness), not necessarily after conditioning on a rare transcript. This does not cover processing that exposes additional unmodeled raw-source information. This does not achieve exact perfect secrecy or the ideal authentication bound without an additional error term. For a multi-block system one would need justified conditional assumptions on the full history and an explicit composition/error budget. This note neither supplies those guarantees nor certifies a generator, extractor implementation or health tests. Physical measurements and validated models are still required before granting any entropy credit.
