## Project

Curmudgeon is an evidence-first review plugin for Claude Code. The shipped
plugin is under `plugin/`; the root `eval/` tree is development-only benchmark
data and must not be sent to a reviewer as part of a benchmark run.

## Stack and validation

- Runtime scripts support Python 3.9 and later; hooks also use shell wrappers.
- Run the focused suite with `python plugin/tests/run_tests.py`.
- The full offline validation is the script suite, `python eval/golden.py`,
  `python eval/replay.py`, and `python eval/score.py --selftest`.
- `claude plugin validate --strict .`, `claude plugin validate --strict plugin`,
  and `claude plugin validate --strict --profile directory plugin` require the
  Claude Code CLI.
- See `CONTRIBUTING.md` before changing scanners, tests, or evaluation data.

## Invariants

- Every behavior fix needs a regression test that fails before the fix. Add it
  to the highest-numbered `plugin/tests/cases_N.py` file.
- Counting, vote merging, and impact changes belong in scripts, never prompts.
- Reviews are read-only unless the user explicitly asks for a fix.
- Keep network access opt-in. Never add a default network call that sends
  project data.
- Evaluation answer keys, labels, and benchmark outputs are not reviewer input.
- Preserve Python 3.9 compatibility and Windows, macOS, and WSL2 behavior.

## Repository map

- `plugin/`: distributable Claude Code plugin.
- `plugin/hooks/`: guard, lifecycle, and event-hook scripts.
- `plugin/skills/`: user-invoked skills and review implementation.
- `plugin/tests/`: offline script tests and fixtures.
- `eval/`: planted flaws, clean twins, answer keys, and benchmark tooling.
- `docs/`: design evidence and project documentation.
