# Contributing to OTP

A contribution can challenge a claim, reproduce a measurement, improve an implementation or show why a design is impractical. The original software and documentation use the [MITNC-1.0 license](LICENSE). Submit only material you have the right to share under those terms. Identify the licenses of third-party artifacts and link to material that cannot be redistributed.

## One change at a time

1. Run `python3 roadmap.py --ready`. Check existing [issues and pull requests](https://github.com/vv111y/OTP/issues?q=is%3Aopen) for the task ID. Coordinate in the existing issue to avoid overlapping work. If none exists, use the task template.
2. Run `python3 roadmap.py L2.1` with the chosen ID. Read its subproject introduction, milestone and referenced inputs. Work on one deliverable plus its tests and evidence. If the desired result needs two independent decisions, split it before implementation.
3. Use a branch, synthetic inputs and a repeatable check. Include a counterexample, negative control or observation that would change the conclusion. A proof needs definitions and assumptions. A benchmark needs units, environment and uncertainty.
4. Open a pull request with the task ID, changed assumptions, checks run and limits. Ask for review of the specific claim. Describe any work that remains, including a failed or unavailable check.

## Check locally

```sh
python3 roadmap.py --check
python3 -m unittest discover -s tests -v
```

Python 3.11 or later is sufficient. No credentials, network access or hardware are needed for these checks. Document any future bench procedure separately. Run the relevant experiment command when reporting its output.

## Coordination and review

For managed parallel sprints, maintainers may approve a finite epoch plan ([Sprint 2](docs/sprints/sprint-2.md), [Sprint 3](docs/sprints/sprint-3.md)), with priorities, fallback work and release gates. It does not restrict unsolicited public contributions; coordinate them in issues.

The tables in [docs/projects](docs/projects) are the task registry. The roadmap reader validates the dependency graph. An issue tracks discussion and ownership. If the two disagree, verify the merged evidence before changing state.

- **Contributor.** Limit changes to the primary output, adjacent evidence and tests. Propose any interface change with a producer, consumer and incompatible example.
- **Reviewer.** Reproduce the result without relying on the author's conclusion. Check that evidence supports the narrowest claim and look for a hidden dependency or a control that could pass without exercising the property.
- **Maintainer.** Reconcile the task row and issue on merge. Link the result and update [project state](PROJECT_STATE.md) for a material finding or changed priority. Keep shared status edits with one integrator when several contributors work in parallel.

Set a task to `active` once work is claimed. Mark it `done` only with evidence in the same change or a previous merge. A negative result can complete a research question. If it invalidates a downstream assumption, put the affected tasks on `hold` and record what would reopen them. A hardware requirement cannot be discharged with a simulation.

To add work, keep stable IDs, give each milestone one task table and list direct prerequisites separated by commas. Use `-` for none. Output paths for planned work are relative to the repository root. For a completed task, link evidence relative to its subproject page. Do not put a vertical bar inside a table cell. Rerun both checks above.

## Security and privacy

Use [SECURITY.md](SECURITY.md) for sensitive findings. Do not include personal details, live secrets, real traffic or raw device dumps in contributions. Use public references and synthetic fixtures. Describe device requirements in terms another contributor can reproduce.
