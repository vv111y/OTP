# Working in otp-lab

Read README.md, PROJECT_STATE.md and the relevant experiment before changing code.
Run `python3 -m unittest discover -s tests -v` from the repository root. Use Python 3.11+ and the standard library for the initial model.

- Keep experiments reproducible and offline. Model positions, counters and failure events. Never submit keys, pad files, personal messages or device dumps to this repository or to an agent.
- Specify which state survives each failure. A test oracle can observe all events but cannot rescue the system under test.
- For changes to a safety property, include a failing control or counterexample and report exactly what was checked. Keep open assumptions visible.
- Record results and the next bounded task in PROJECT_STATE.md. Do not make deployment claims based on simulation.
