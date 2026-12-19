# Working on OTP

## Select one assignment

Read the project status in README.md and PROJECT_STATE.md. Recover the current branch, relevant issue and competing changes before editing. Use the requested task ID when supplied. When asked to select work, use `python3 roadmap.py --ready` and check issue ownership. Read `python3 roadmap.py TASK_ID`, the indicated subproject page and only the relevant dependencies. Treat a broad milestone as a planning request until its component tasks are clear.

During an explicitly approved epoch sprint, use its explicitly authorized dispatch plan ([Sprint 2, closed](docs/sprints/sprint-2.md); [Sprint 3, authorized](docs/sprints/sprint-3.md)) instead of unrestricted ready-task selection. Preparing a queue does not start execution. The supervisor assigns from the released queue or reserve after checking remote ownership. In a completion-tail plan, confirm each directly gated resource with actual verified evidence and a GitHub record before using the resource confirmation argument; graph readiness alone cannot release a bench task. Workers may not widen the queue or split tasks without senior review. The general roadmap remains available to independent public contributors.

A worker owns one task, its primary output, associated evidence and narrowly related tests. If asked to coordinate a larger change, partition it by output and dependency. Assign a single integrator to shared documents. Independent work can run in parallel. Keep every public artifact independent of personal circumstances and private data.

## Verify

- Use Python 3.11+ and the standard library for the existing models. Run `python3 roadmap.py --check` and `python3 -m unittest discover -s tests -v` from the root. Run any task-specific reproduction command.
- Use synthetic inputs. Never include actual pads, private keys, messages, raw device dumps or authentication credentials in prompts, commits or logs.
- State what survives each failure. A test observer may detect a violation but cannot help the implementation avoid it. Include a negative control when a safety property changes.
- Do not infer implementation security from a theorem or device properties from simulation. Preserve inconvenient results. If evidence, equipment or a prerequisite is missing, report the specific gap and its impact.

## Handoff

Report the ID, output paths, test results, counterexample or limitation and the next decision. Follow CONTRIBUTING.md for review and task states. The integrator records material results and priorities in PROJECT_STATE.md. Preserve working examples and links when moving a result. Stop at the agreed task boundary unless the assignment explicitly covers multiple tasks.
