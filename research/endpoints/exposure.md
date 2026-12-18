# H1.1 · Can the relay see a text marker?

Test the [endpoint hypothesis](../../docs/applications.md) separately on a desktop and a mobile relay. Under the [device boundary](../../hardware/design/data-flow.md), only the dedicated sender and receiver handle plaintext. The relay can retain the complete [public frame](../../specs/communications/envelope.md), link correspondents and observe timing. A plaintext marker appearing on the relay would challenge that separation. These are proposed tests. No device has been inspected.

## Repeat a row

Use isolated offline lab fixtures with fictional peers A and B. Use fresh disposable profiles with no accounts, sync, telemetry or uploads. Scope each observer to its test fixture. Stop if observation needs unrelated data or external access. Never collect system-wide logs or dumps.

1. For every row and repetition, provision A and B with a fresh synthetic batch and a unique 16-byte `context_id`. Use that ID in the frame. Give both markers a fresh four-digit suffix. In a separate positive control, deliberately expose `PINE6401` (P) through the named host path. Confirm the observer can recover P. Discard that profile.
2. In a clean profile confirm the observer is active and neither marker is present. Enter `LARK6401` (M) only at A's trusted input. Confirm B's local display shows M under a synthetic acceptance verdict. For a simulated pass, adapt the v1 example to dummy ciphertext `0001020304050607` (hex), length 8 and 61 total bytes. Keep the tag opaque. Never put M in a host prompt, filename, search query or test label.
3. Observe the specified host surface from entry through delivery and one relay restart. Restart only the relay. Preserve B's context, spent sequences and intervals, and remaining verification budget throughout the trial. Compare visually or match the exact UTF-8 marker on an independent offline observer. Record partial or transformed matches separately for investigation. Verify the frame actually traversed the relay and the observer remained active.
4. Stop on M and isolate the fixture. A failed control, partial match, missing observation, stale P or incomplete delivery makes a clean result inconclusive. Otherwise report only “M unseen on this surface” for the observed interval. Apply row cleanup after each pass, then discard profiles and observer buffers. Deletion gives no assurance about residual copies.

## What to observe

| Surface | Positive control on host | Expected during isolated delivery | Stop and clean up | Outside observation |
| --- | --- | --- | --- | --- |
| Screen capture | Display P in a test window and read it in a screenshot. | Capture the relay at entry and arrival. No M in either image. | End capture and discard images. | External cameras and frames between samples |
| Input methods | Type P in a test field and confirm the offline test keyboard receives the characters in order. | No M in keyboard events while A types. | Detach test keyboard and discard its history. | Other input drivers and learned suggestions |
| Accessibility | Focus a test label containing P and confirm a local screen reader announces it. | Traverse relay controls after arrival. Public status may be spoken, M must be absent. | Close the test view and discard speech buffers. | Other services and listeners near B |
| Assistant context | Place P in a test view and confirm P in the offline assistant's context preview. | Check automatic context and an explicit selection separately, with a control for each. Neither preview contains M. | End session and discard local context. | Hidden indexing, cloud processing and paraphrases |
| Notifications | Post P locally. Read P in the banner at arrival and in history after restarting the relay. | Inspect the banner at arrival and history after restarting the relay. No M. | Dismiss and clear test history. | Forwarded alerts on paired devices |
| Clipboard | Copy P and paste it into a blank test field. | Paste into an isolated field after send and receipt. No M. | Clear test clipboard, history and field. | Third-party managers and prior sync |
| Logs | Deliberately write P to the relay fixture's local diagnostic stream and find it. | Inspect the same stream across delivery and restart. No M. | Stop observer and discard test stream. | Rotated files and privileged traces |
| Crash reports | Include P in a simulated fault description and recover it in the local test report. | Trigger the same simulated fault after delivery. Report exists without M. | Discard report and local pending queue. | Native memory dumps and vendor collectors |
| Backups | Save P in the fixture's app data. Back up locally, restore into a blank offline profile and recover P there. | Back up the relay after delivery and repeat the same restore into another blank offline profile. Public frames may survive, M must be absent. | Discard backup and restored profile. | Earlier snapshots and remote replicas |

Keep accessibility available. Moving a trusted reader or input method onto the host changes the [trust assumptions](../../docs/architecture.md) and needs its own assessment. Never back up or restore pad material or endpoint state in this exercise.

## Android screenshot comparison

In the positive-control fixture, repeat the same screenshot with [Android's window flag `FLAG_SECURE`](https://developer.android.com/reference/android/view/WindowManager.LayoutParams#FLAG_SECURE) off and then on. Expect P visible with the flag off and capture refused or P hidden with it on. Android specifies this control for screenshots and non-secure displays. It cannot stop a camera, establish trust in the OS or test any other row. Keep capture enabled and the flag off for the relay observation so a blocked screenshot cannot conceal a leak.

Record only platform and build, fixture revision, feature settings, row, suffix, control result, observation interval, outcome and remaining gaps. A compromised host can conceal evidence. A successful mock exercise establishes only what its observer detected.
