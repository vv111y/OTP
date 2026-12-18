# E1.1 · What could make a raw bit secret?

Compare two candidate sources for an offline generator. **Neither has earned any entropy credit in this project.** No device was measured. The [secrecy argument](../../docs/foundations.md) requires fresh, independent, uniform secret material. A balanced raw stream alone cannot justify that assumption for either payload or authentication pools.

## Physical evidence

- **Oscillator timing.** [Sunar, Martin and Stinson, Figure 1 and accompanying discussion](https://cs.uwaterloo.ca/~dstinson/papers/rng-IEEE.pdf#page=6) distinguish uncertain transition times from predictable intervals of the waveform. [Markettos and Moore](https://www.cl.cam.ac.uk/~atm26/papers/markettos-ches2009-inject-trng.pdf) report oscillator locking through a shared power supply. Observed timing variation can include a predictable external component.
- **Photon path.** [Chen et al., first model and equations 2–3](https://pmc.ncbi.nlm.nih.gov/articles/PMC6895230/) study a single-photon source, a beam splitter and two detectors. Splitting ratio and detection efficiencies affect the balance. A detector temporarily unable to register another photon after a click can make the next outcome depend on the last.

## Proposed models and rejection criteria

Extend the [observer model](../../docs/threat-model.md) to generation. Give the observer the design, earlier exposed samples, public timing, restart history, fault indicators and any environmental variation they can observe or influence. Ask what remains unpredictable given that information and earlier outcomes. A copied raw buffer or compromised sampler defeats this boundary. The following are hypotheses for review, with no assumed independence between successive bits.

| Question | Ring oscillator sampled by a second clock | Single photons at a beam splitter |
| --- | --- | --- |
| What produces one raw bit? | Latch the ring's logic level at a sampling edge. Only residual uncertainty about which side of a transition was sampled can contribute. | For an isolated click, detector A gives 0 and B gives 1. Exclude ambiguous coincidences. Count the possibility that the selection rule itself biases retained events. |
| What else might the observer know? | Clock frequencies, relative phase at reset, periodic supply noise and switching activity. | Light intensity, background events, detector efficiencies, event times and which events were discarded. Timing alone might identify the detector. |
| Environmental sensitivity | Temperature and supply changes may shift the relative frequency until samples fall in predictable regions. | Optical alignment and stray light may change the balance. Higher flux may leave one detector recovering when the other fires. |
| Common-mode failure | A shared rail or reference can synchronize several rings. Duplicate channels can therefore carry the same pattern. | A common illumination change can saturate both detectors. Shared readout logic can systematically prefer one channel in a tie. |
| Restart behaviour to challenge | A common reset may reproduce the starting phase. Compare the same sample positions across cold starts and brief resets after the proposed settling interval. | A warm reset may clear counters while a detector is still recovering. Compare first-click labels and delays after short interruptions with those after complete power cycles. |
| When to reject the model | Reject if a repeatable clock relationship predicts the retained bits, or private jitter cannot be separated from shared disturbances. | Reject if timing reveals the retained labels, recovery forces alternating outcomes, or untrusted background counts cannot be bounded. |

For either source, withhold output during startup. Discard partial blocks after interruptions. Halt on an unresolved fault and quarantine any batch whose exposure to that fault cannot be ruled out. Recovery must preserve that quarantine. Shared power, firmware or buffers can also couple the two designs. Do not add their entropy estimates without a joint argument.

## A predictable stream that passes two checks

Take the limiting detector behaviour described by Chen et al. as a synthetic example. Suppose every restart produces `010101…` with known starting phase. Use [NIST SP 800-90B](https://csrc.nist.gov/pubs/sp/800/90/b/final), sections 4.4.1–4.4.2 and Table 2, with the deliberately mistaken assumption of one bit of entropy per sample and false alarm parameter $2^{-20}$.

- The repetition count test sees a longest run of one, below the cutoff of 21.
- In any 1,024 consecutive bits, the adaptive proportion test counts exactly 512 copies of the first symbol, below the binary cutoff of 589.

Both checks pass. Every bit is predictable. Counting consecutive pairs would reveal zero equal neighbours. Comparing positions across restarts as in section 3.1.4 would show a constant value in each column. This example concerns two health checks only. It supplies no validation result for a device.

A later entropy budget would need a bound on predictability across a whole retained block under the stated observations, including restarts and discarded events. The cited papers do not supply that bound for a project device.
