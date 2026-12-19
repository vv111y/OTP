# D · Isolated device and open hardware

Design a small auditable device with its own input, display, physical randomness, offline pairing and hardware protection against reuse. Assume a hostile host can control every transport byte.

**Boundary.** Own boards, firmware, interfaces, boot trust and bench evidence. Publish editable design sources, fabrication information and a bill of materials with explicit reuse terms before hardware release. Keep a model of a hardware property distinct from measuring it.

## D1 · Draw the trusted boundary

Every sensitive path has an owner and a failure response.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| D1.1 | done | F1.2 | [Device data paths](../../hardware/design/data-flow.md) | Trace input to display, entropy to storage, provisioning, release and the return path. Mark trust crossings, persistent copies, power, debugging and update interfaces. Include a compromised relay. |
| D1.2 | done | D1.1, H1.1 | [Architecture comparison](../../hardware/design/parts.md) | Compare two minimal architectures on trusted code, physical access, inspectability, power, cost, supply risks and replaceable components. Identify at least one missing measurement. |

## D2 · Build isolated bench fixtures

Test with dummy indices, visible markers and lab equipment under the operator's control.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| D2.1 | open | D1.2, L2.3 | `hardware/bench/allocator.md` | Specify the hardware commit and emission boundary. Demonstrate a retained monotonic state and a safe refusal on a disposable board. Keep on hold if no measurement is available. |
| D2.2 | open | D2.1, C1.2 | `hardware/bench/relay.md` | Exercise dedicated input and display through a constrained transport with dummy frames. Check both directions for unexpected data paths, malformed input and reset behaviour. |

## D3 · Publish a reproducible device prototype

An independent builder can reproduce and inspect one identified revision.

| Task | State | Needs | Output | Acceptance check |
| --- | --- | --- | --- | --- |
| D3.1 | open | D2.2, E3.2, L3.3 | `hardware/reference/board/` | Publish the schematic, editable board layout and parts list for one revision. Check design rules and identify closed components and reuse terms. |
| D3.2 | open | D3.1 | `hardware/reference/firmware/` | Publish the minimal firmware source and toolchain manifest. Rebuild twice from clean inputs and investigate any binary differences. |
| D3.3 | open | D3.2, C2.3 | `hardware/reference/assembly.md` | Bring up one documented revision and replay a valid and a rejected frame on the assembly with disposable material. Record deviations and functional checks. |
| D3.4 | open | D3.3, H2.2 | `hardware/reference/review.md` | Rebuild on a second setup. Document boot and update provenance, downgrade handling, debug state, tamper assumptions and untested physical leakage. |

[All subprojects](../../ROADMAP.md) · [Contribution guide](../../CONTRIBUTING.md)
