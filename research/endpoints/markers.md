# H2.1 · Disposable relay trace

Run `python3 -m experiments.endpoints.markers` and `python3 -m unittest discover -s tests -p test_endpoint_markers.py -v` from the root.

The [observer](../../experiments/endpoints/markers.py) searches for exact UTF-8 bytes within each [C2.2](../communications/relay.md) ingress and release record and the fixture's in-memory diagnostic stream. A hit reports the side and event index or first diagnostic byte offset. No host logs are read. The observer never supplies a verdict to the sender, receiver or relay.

- In a separate control stream the observer found the deliberately logged eight-byte control at offset 11.
- In trial 6401 the sender supplied a different eight-byte marker. The receiver displayed it once in the model. After replacing only the relay object, the sender retried the saved 61-byte frame. The receiver refused replay and retained its spent interval [0,8) and one remaining attempt. Across two ingress and two release records and both size-only diagnostics neither exact marker appeared.
- The [tests](../../tests/test_endpoint_markers.py) also check an independent reordered and duplicated delivery, inject a multibyte marker into each observed surface and withhold a release. Missing transit or unexpected receiver evidence aborts the trial. A missed control or stale control cannot yield an unseen verdict.

This is a deterministic public fixture with symbolic authentication. The diagnostic stream is created by the experiment. The relay does not implement OS logging. The result excludes partial, transformed or cross-record matches and says nothing about memory, persistent logs, crash reports, backups, keyboards, accessibility, assistant context, notifications, clipboard, screen capture, cameras or physical displays. The relay still sees timing, lengths and duplicate records. The [host and device checks](exposure.md) require a separate controlled trial.
