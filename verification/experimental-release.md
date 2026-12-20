# V3.3 · Experimental software manifest

**Research only · 19 December 2026 · [#82](https://github.com/vv111y/OTP/issues/82).** The independent rerun passed **282 tests** and reproduced the expected failures, including repeated release after rollback. No use case has operational approval. Use synthetic inputs only.

## Source and identity

| Input | Recorded value |
| --- | --- |
| [vv111y/OTP revision](https://github.com/vv111y/OTP/commit/27b734aec1414df45c7f0187aff115c0e274fb598229eba9a6cf41c6825c7042) | `27b734aec1414df45c7f0187aff115c0e274fb598229eba9a6cf41c6825c7042` |
| Git tree (SHA-256) | `76000d94d14115ef034341892e7cccbefbd4539b8197fc613f7ce0362cc9986a` |
| [File digests](experimental-release.sha256) | 202 files including 93 Python files, three JavaScript modules and five JSON inputs. This report and its list postdate that tree. |
| Ownership | Original software, synthetic fixtures and documentation by OTP contributors, © 2026, [MIT at the pinned revision](https://github.com/vv111y/OTP/blob/27b734aec1414df45c7f0187aff115c0e274fb598229eba9a6cf41c6825c7042/LICENSE). Retain the notice. Referenced works and separately supplied tools retain their own terms. |
| [Sprint 3](../docs/sprints/sprint-3.md) | 80 of 98 tasks done at this revision, including 38 of 39 offline assignments in this sprint. All six conditional branches had evidence. Accepting V3.3 leaves 17 tasks open. |

The supervisor matched all files to upstream blobs. I made a separate, clean temporary copy from that snapshot, ran the existing software and controls without edits, then recomputed the Git tree from file bytes, modes and names. It matched. I wrote none of the software or tests evaluated here.

## Independent offline run

From a checkout containing this report and the pinned Git tree, export that tree to a fresh directory. This keeps the later [digest list](experimental-release.sha256) outside the tested files.

```sh
set -e
tree=76000d94d14115ef034341892e7cccbefbd4539b8197fc613f7ce0362cc9986a
work=$(mktemp -d)
cp verification/experimental-release.sha256 "$work/"
mkdir "$work/source"
git archive --format=tar "$tree" | tar -xf - -C "$work/source"
cd "$work/source"
```

On Linux x86-64 I used [CPython 3.12.16](https://github.com/python/cpython/blob/v3.12.16/LICENSE) (PSF license and bundled notices), standard library only. The first two checks verify listed bytes and exact regular file membership with GNU tools. Repeat them after running.

```sh
set -e
sha256sum --strict --quiet -c ../experimental-release.sha256
find . -type f -printf '%P\0' | LC_ALL=C sort -z | xargs -0 sha256sum | cmp - ../experimental-release.sha256
export PYTHONDONTWRITEBYTECODE=1
python3 -B --version
python3 -B roadmap.py --check
python3 -B epochs.py docs/sprints/sprint-3.json --check
python3 -B epochs.py docs/sprints/sprint-3.json
python3 -B -m unittest discover -s tests -v
```

Both checks passed. The graph showed 11 projects, 34 milestones, 98 tasks and three ready. Only V3.3 was dispatchable in epoch 10. D2.1 and E2.2 lacked confirmed fixtures. All 282 tests in 53 modules passed without skips. The supervisor also passed all 282 with `python3 -BS -m unittest discover -s tests -v`, disabling site initialization.

### Controls run separately

```sh
python3 -B -m unittest discover -s tests -p test_allocation.py \
  -k test_four_step_schedules -k test_negative_control_authority_rollback -v
python3 -B -m unittest discover -s tests -p test_software_fault_boundaries.py \
  -k test_recovery_and_detached_observation -v
```

- **Positive, [L1.2](../tests/test_allocation.py).** With a surviving ledger, all 4,096 four-step schedules matched the predicted cursor and disjoint outputs.
- **Negative, L1.2.** Rolling the authority back to 2 after `[0,2)` and `[2,6)` released `[2,5)`. The external observer detected reuse at 2 after release. Failure to detect it would invalidate the control.
- **Composition, [V2.4](../tests/test_software_fault_boundaries.py).** A clean restart released `[6,10)`. Stale or mixed local state halted. Restoring the authority too repeated `[2,6)`, debit 2 and display 1. Four observer variants left decisions unchanged.

### Demonstrations

All 30 commands exited successfully. The test suite also exercises modules without command-line demos.

```sh
set -e
export PYTHONDONTWRITEBYTECODE=1
for module in allocation capacity \
  experiments.lifecycle.live experiments.lifecycle.emission \
  experiments.lifecycle.search experiments.lifecycle.storage_faults \
  experiments.authentication.receiver experiments.authentication.restart \
  reference.entropy.extractor experiments.entropy.health experiments.entropy.conditioning \
  reference.communications.exchange experiments.communications.relay \
  reference.communications.interop reference.communications.message \
  reference.communications.structured_interop experiments.communications.files \
  experiments.communications.media_voice experiments.communications.media \
  experiments.communications.pairwise_groups experiments.endpoints.markers \
  experiments.recovery.xor workloads.media workloads.encoded workloads.replenishment \
  workloads.break_even workloads.network_admin workloads.site_tunnel workloads.onward_web \
  workloads.networks
do
  printf '\n%s\n' "$module"
  python3 -B -m "$module"
done
```

## Evidence by owner

The project links identify the accepted sources and reports. In the test column each name expands to `tests/test_NAME.py`. Counts assign each test to one family. The observations below are checks on these particular fixtures. The run did not independently validate proofs, external reports or design choices.

| Accepted work | Inputs and observed boundary | Tests passed |
| --- | --- | --- |
| [F1.1–F1.2, F2.1–F2.2, F3.1–F3.2](../docs/projects/foundations.md) | [Transcript and metadata](../research/proofs/) fixtures. Correct choices out of 12 rose from 8 with the prior to 9 with timing and 12 with ordinary metadata. [Evidence revisions](../research/evidence/) remain documentary. | 4 · transcript, metadata |
| [B1.1–B1.2, B2.1–B2.3, B3.3–B3.4](../docs/projects/capacity.md) | [Capacity](../capacity.py), [message and media JSON, encoding, logistics and cost models](../workloads/). The illustrative voice pool lasted 15,625 days. The separate encoded file fleet required 22,967,742 usable bit/s under assumed costs and deadlines. | 28 · capacity, workloads, profile_receiver, media_workloads, encoded_workloads, replenishment, break_even |
| [L1.1–L1.2, L2.1–L2.3, L3.1, L3.4](../docs/projects/lifecycle.md) | [Allocation](../allocation.py), [live copy, emission, search and storage](../experiments/lifecycle/). Of 6,134 prefixes per mode, splitting permission from output allowed reuse on 176. Serialized independent emission had zero within this bound. | 38 · allocation, live, emission, search, storage_faults |
| [A1.1–A1.2, A2.1–A2.2, A3.1–A3.2](../docs/projects/authentication.md) | [Receiver and restart](../experiments/authentication/), [tags and five frozen vectors](../reference/authentication/). Two failures exhausted the symbolic receiver. Trusting a stale snapshot permitted two displays. | 33 · receiver, restart, tag_vectors, reference_tags |
| [E1.1–E1.3, E2.1, E2.3, E3.1, E3.3](../docs/projects/entropy.md) | [Extractor](../reference/entropy/extractor.py), [monitor and conditioning](../experiments/entropy/), [pairing manifest](../experiments/provisioning/manifest.py). Alarm and interruption released zero bytes. Replacement released 32 synthetic bytes. A predictable alternating stream passed monitoring. | 26 · extractor, entropy_health, conditioning, manifest |
| [C1.1–C1.2, C2.1–C2.3](../docs/projects/communications.md) | [Codec and relay](../experiments/communications/), [exchange and process peers](../reference/communications/). Ciphertext and tag edits each cost an attempt. The genuine record displayed on the last attempt and replay failed. | 28 · codec, exchange, relay, interop |
| [C3.1–C3.6](../docs/projects/communications.md) | [Binary profile](../specs/communications/binary-profile.md), file, media and group fixtures. A 3,025-byte file completed tail first with 4,391 wire bytes including retry. Reverse voice exceeded its loss limit. The team sent 840 pairwise frames for 280 messages. | 27 · binary_profile_spec, files, media_voice, media, pairwise_groups, group_costs |
| [C4.1–C4.8](../docs/projects/communications.md) | [Message profiles](../specs/communications/), structured peers, negotiation, requests and coordination. A time interval spanning expiry withheld eligibility. Both simulated interruptions left the action uncertain. | 45 · message_profile_spec, message_semantics_spec, message, structured_interop, negotiation, requests, coordination, coordination_results |
| [D1.1–D1.2](../docs/projects/device.md) | [Data paths and parts comparison](../hardware/design/) only. No board selected or exercised. | 0 |
| [H1.1–H1.2, H2.1, H3.1](../docs/projects/endpoints.md) | [Relay marker](../experiments/endpoints/markers.py) detected its control. Four captured records had no marker hit. [Usability protocol](../research/usability/protocol.md) only. | 3 · endpoint_markers |
| [R1.1–R1.2, R2.1–R2.2, R3.1–R3.2](../docs/projects/recovery.md) | [XOR fixture](../experiments/recovery/xor.py) reconstructed 256/256 and 128/128 cases. The biased case left only eight compatible values for a surviving B share. Threshold and archive checks are separate below. | 5 · recovery_xor |
| [I1.1–I1.2, I2.1–I2.5, I3.1–I3.4](../docs/projects/infrastructure.md) | [Network workloads](../workloads/) counted six site pad trips at 512 slots and refused unprovisioned origin B. [Storage comparison and guides](../research/infrastructure/) remain conditional. SSH is separate below. | 16 · network_admin, site_tunnel, onward_web, networks |
| [V1.1–V1.2, V2.1, V2.3–V2.4](../docs/projects/assurance.md) | [Original claims](claims.md), [text](interoperability.md), [structured and binary](structured-boundaries.md), [faults](software-fault-boundaries.md). Independently calculated bytes matched. A genuinely tagged malformed profile spent its range without presentation. | 7 · independent_interop, structured_boundaries, software_fault_boundaries |
| Repository checks | [Roadmap](../roadmap.py), [epoch reader](../epochs.py), [plans](../docs/sprints/) and project links. | 22 · project, roadmap, epochs, sprint3_plan |

## Separate opt-in runs

The supervisor repeated these four witnesses at the same revision on 19 December. They are outside the 282 tests. No external system or real data entered the runs.

**[I3.1](../research/infrastructure/negotiation.md).** In a disposable Linux environment as an ordinary eligible account, run `python3 -B -m experiments.infrastructure.negotiation` from the export root. Use only the fixture’s loopback listener and disposable identities. The environment supplied OpenSSH_10.0p2 Debian-7+deb13u4 (client, server and key generator, `/usr/share/doc/openssh-client/copyright`, BSD-style and other component terms) and [OpenSSL 3.5.10](https://github.com/openssl/openssl/blob/openssl-3.5.10/LICENSE.txt) (Apache-2.0).

Both preferred and required offers selected `mlkem768x25519-sha256` and authenticated. The compatible classical offer authenticated with `curve25519-sha256`. A strict mismatch found no exchange. The wrong host pin stopped before mutual NEWKEYS. Changing only the authorized key caused user authentication to fail after mutual NEWKEYS. These results establish local negotiation only.

**[R2.2](../experiments/recovery/threshold.md), [R3.1](../research/recovery/drill.md), [R3.2](../research/recovery/restore.md).** Use [Node v24.24.0](https://github.com/nodejs/node/blob/v24.24.0/LICENSE) (MIT and bundled notices), the same Python and the [R2.1 source selection](../research/recovery/selection.md). The external Privy `shamir-secret-sharing` 0.0.4 sources at `b59534d03e66d44ae36fc074aaf0684aa39c7505` are [Apache-2.0](https://github.com/privy-io/shamir-secret-sharing/blob/b59534d03e66d44ae36fc074aaf0684aa39c7505/LICENSE) and excluded from this tree.

For each row use a fresh private offline directory outside the checkout. Stage only these two regular files and the indicated [OTP files](../experiments/recovery/). Use no installed packages or startup hooks. Create the local Web Crypto binding and stop unless both SHA-256 values match. Then run only that row’s command.

```sh
printf '%s' '{"name":"shamir-secret-sharing","type":"module","exports":{"./csprng":"./src/csprng.ts"}}' > package.json
sha256sum -c - <<'PINS'
f5096daf3155502c27d0b7a703fa61e0bf26fda348f2a2f216872bf49498e050  src/index.ts
dd5a6ad19d75c5ba0fa34bb7ab606e6e2d06784caa69eb78be2dc4a755966be3  src/csprng.ts
PINS
```

| OTP files | Command | Observed |
| --- | --- | --- |
| R2.2 · `threshold.mjs` | `node --permission --allow-fs-read="$PWD" threshold.mjs` | Six pairs matched. Six each of single, duplicate and truncated inputs failed. Six corrupt and nine mixed pairs returned wrong bytes. Random index collisions may instead reject mixed pairs. |
| R3.1 · `drill.mjs` | `node --permission --allow-fs-read="$PWD" drill.mjs` | B+C recovered G1. All three new pairs matched G2. Retained A+B copies still recovered G1 only. |
| R3.2 · `restore.py`, `restore.mjs` | `python3 -I -B restore.py` | Both generations restored two files totaling 275 bytes from a 10,240-byte USTAR. All new pairs opened both new images. Altered tags failed. Both known old images were removed. |

The library alone could return plausible incorrect values. These drills rely on a separate trusted inventory and expected results. They establish no independent custody, crash-safe rotation, erasure, or recovery of communication state.

## Claims still withheld

| Open tasks | Evidence needed before extending the claim |
| --- | --- |
| D2.1, D2.2 | Measure retained allocation and refusal, then dedicated I/O and relay isolation on a disposable device. |
| E2.2, E3.2 | Characterize a physical source across temperature and restart. Observe normal and failed handoffs with two devices and consenting operators. |
| L3.2, L3.3 | Compare external releases to durable state through real power cuts. Establish what remains recoverable on the selected medium and copies. |
| B3.1, B3.2 | Apply measured usable throughput to refill schedules and compare costs under matched deadlines. |
| H2.2, H3.2 | Check capture controls on a real endpoint and score consenting operators on the measured setup. |
| D3.1, D3.2, D3.3, D3.4 | Select a design from measurements, document layout, repeat firmware builds, exercise the assembly and independently rebuild and inspect a second setup. |
| V2.2, V3.1, V3.2 | Replay integrated failures on a named build, obtain independent mathematical, software, hardware and usability reviews, then decide each use case separately. |

## Withdrawal and reporting

Withdraw the affected result if a source or license attribution fails, a pinned run diverges, a required control fails or a claimed boundary breaks. Examples include a changed tag reaching display, observer edits changing releases, or a stale image accepted with an intact authority. Preserve the discrepancy, flag dependent claims and require a corrected, independently reproduced revision before reinstatement. If a fixture becomes unavailable, mark its rerun unverified until the identified inputs return. Never substitute a simulation for a measurement.

Follow [SECURITY.md](../SECURITY.md). For a public model error, [open an issue](https://github.com/vv111y/OTP/issues) with the revision, expected result and smallest synthetic reproduction. For sensitive concerns use GitHub **Security → Report a vulnerability** if offered. Otherwise request a private contact route publicly without details and wait. Never include real secrets, private messages or raw logs.
