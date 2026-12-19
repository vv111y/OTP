# E2.1 · Streaming binary health-control experiment

This [reusable monitor](../../experiments/entropy/health.py) accepts deterministic synthetic bits one at a time. It produces **aggregate counters and local stop decisions only**. It does not generate a pad, extract entropy, release samples, or validate a physical source. The hypothetical conditional bound and selection loss of [E1.2](budget.md) remain unestablished; passage of a health check does not justify substituting that bound.

## Checks and staged candidates

We reproduce the two test conventions and example cutoffs in [NIST SP 800-90B, §§4.4.1–4.4.2, Table 2](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-90B.pdf), as used for the [E1.1 negative control](sources.md#a-predictable-stream-that-passes-two-checks):

- **Repetition count (RCT):** consecutive occurrences of one symbol, starting at one for each new run. Stop upon reaching 21.
- **Adaptive proportion (APT):** nonoverlapping windows of 1,024 raw bits; count the window's initial symbol including that first sample. Stop as soon as its count reaches 589 (not after the entire window). The opposite symbol is not independently checked here. This is the anchored test, not a sliding or symmetric proportion test.
- These are example thresholds for the assumed one bit of entropy per sample and NIST's example false-alarm parameter 2^-20. The physical sources in E1.1 have not earned that assumption. The toy enumeration below uses its own deliberately smaller parameters. Neither example measures a device's false-alarm rate.

During startup both tests run, withholding and discarding the first full window. The RCT run survives startup and every APT window boundary. APT resets its anchor at each new window. If both tests first trigger on one sample, the RCT is the recorded reason. After startup only a full window passing both checks increases the staged-candidate counter. An incomplete window is not counted. The staged count is measured in raw samples, **not secret bits**, and is not the 100,000-bit candidate or extracted output from E1.2.

The model quarantines the entire currently staged batch on either alarm, an invalid sample, or an interruption/uncertain state. This is a conservative choice when exposure cannot be ruled out. It discards unfinished candidate progress and clears the count eligible for staging. The quarantine record retains the identifier, reason, examined count and previously staged and unfinished candidate counts, not the raw trace. It cannot retroactively recall material already used in a real system; this model never exports such material.

A stopped monitor rejects further samples. Recovery requires a new batch identifier and explicit modeled clearance, and reruns the startup tests. The old identifier remains retired in this monitor even after clearance. Clearance is an input representing an external recovery decision, not evidence of physical repair. All history is in one Python instance; surviving process or power failure, rollback protection, physical quarantine and retained-copy custody remain open. The monitor's counters are not a complete operational entropy-source design or implementation of all SP 800-90B requirements.

## Reproduce and challenge

From the repository root:

```sh
python3 -m experiments.entropy.health
python3 -m unittest discover -s tests -p test_entropy_health.py -v
```

The [tests](../../tests/test_entropy_health.py) include one-below/exact threshold checks, APT anchor/window semantics, a repetition spanning the startup/continuous boundary, continued monitoring, invalid samples and multiple startup windows.

| Trace | Result |
| --- | --- |
| Constant zero at startup | RCT alarm on sample 21; no staged samples |
| 1,024 alternating bits, then repeating `1110` | Startup discarded; APT alarm on continuous sample 785 (589 matches; total tested 1,809), no staged samples |
| Alternating bits for startup and one full continuous window, then 3 more bits | All checks pass; 1,024 raw candidate samples counted and 3 pending |
| Interruption at that point | Quarantines those 1,024 staged and 3 unfinished samples; candidate and pending counts become zero |
| Attempt to restart with old batch; then cleared fresh batch repeating the same alternating trace | Old batch refused; fresh batch reruns startup and the same alternation again passes, staging 1,024 samples |

The bias example never establishes a long run in continuous input; the proportion test detects it nevertheless. The known alternating pattern has zero conditional min-entropy when the phase is known. It always passes these two checks, including after aligned restarts; a fresh identifier does not give the underlying trace entropy. This is a deliberate undetected fault, not evidence of source success. Additional source-specific tests, measured restart behavior and conditioning assumptions are required.

### Exact false-alarm illustration

Use a separate deliberately small one-window model: eight independent fair bits (all 256 strings equiprobable), RCT cutoff 4, anchored APT cutoff 6. Start a fresh monitor for each string. This is a synthetic experiment with intentionally permissive alarm sensitivity, not the default thresholds. The code enumerates offline whole-window predicates and checks their union against the monitor's streaming first alarm.

| Whole-window predicates | Count out of 256 |
| --- | ---: |
| RCT only | 54 |
| APT only | 18 |
| Both | 40 |
| Neither | 144 |

There are **112/256 = 43.75%** false alarms in this toy fair-bit model (at least one test fails). The "both" category is an offline count over the complete input, not an observation that both tests run after a streaming halt. The overlap means the two failure probabilities must not simply be added. This fraction is exact for one toy startup window; it supplies no long-run default-parameter, repeated-restart, or physical false-alarm or entropy estimate.

E2.2 must use actual bench evidence for temperature, sampling rate, restart behavior, usable rate and uncertainty. No bench or entropy credit is claimed here. This monitor's staged counts are deliberately separate from extraction, offline pairing and distribution (E3).
