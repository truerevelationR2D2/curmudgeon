## Quick reference

### Common development tasks

- Run regression tests: `python plugin/tests/run_tests.py`.
- Run golden checks: `python eval/golden.py`.
- Replay recorded runs: `python eval/replay.py`.
- Test the scoring gate: `python eval/score.py --selftest`.
- Validate the plugin: see the Claude CLI commands in `CONTRIBUTING.md`.

### Contribution rules

- Put behavior tests in the highest-numbered `plugin/tests/cases_N.py`.
- Add simple line checks as JSON rule data under
  `plugin/skills/review/rules/`, with a test.
- Keep counting, vote merging, and impact logic in scripts.
- Keep network access opt-in; do not send evaluation keys or labels to a
  reviewer.
- Do not run cost-bearing plugin evals or benchmark model runs without approval.

### Entry points

- Product behavior: `plugin/skills/review/SKILL.md`.
- Script test harness: `plugin/tests/run_tests.py`.
- Contribution process: `CONTRIBUTING.md`.
- Development evaluation kit: `eval/README.md`.
- Project stack and commands: `project-context.yaml`.
- Reusable scaffolds and their variables: `templates/README.md`.
