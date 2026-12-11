# Contributing to Curmudgeon

Thanks for helping the grump get sharper. These house rules keep it honest.

1. Precision comes before recall. A change that finds more bugs but raises more false alarms is a regression. Run the eval kit before and after your change and put both scores in the pull request.
2. Counting stays in code. Votes, merges, suppression and severity changes happen in the Python scripts, never in a prompt. Prompts decide what *might* be wrong. Scripts decide what *counts*.
3. Every bug fix gets a test that fails on the old code. Add it to the highest-numbered part, `plugin/tests/cases_N.py` (`cases_19.py` as of December 2026). Start a new part when one gets near 200 KB, because the plugin directory holds back any file over 256 KiB for a reviewer. The tests need no framework: `python3 plugin/tests/run_tests.py` runs every part, and `CRITIC_TEST_ONLY=<text>` runs only the tests whose name contains that text. Name each test after the finding or issue it fixes.
4. New checks start as rule files. If a check is a line pattern, add it to `plugin/skills/review/rules/` as JSON (the README there has the format), with a test, instead of editing the scanner.
5. New lenses are measured before they ship. A lens is a scanner module plus a rubric row. It needs a planted-defect fixture, a clean twin and decoys in `eval/`, and a `lensN.json` answer key that `python3 eval/lens.py` checks: every planted defect found, and no wrong row, decoy row or clean-twin row. To read another tool's SARIF under a lens, add the tool's name and lens to `TOOL_LENS` in `critic_scan.py`, with a test.
6. Don't copy rules or code. Ideas from other tools are welcome. Their code and rule text aren't, unless their licence allows it and you credit them in the file header. Name the tool that inspired each new check.
7. Nothing leaves the machine by default. A new network call has to be opt-in, listed under "What it runs, reads and sends" in the README, and send as little data as possible.
8. Don't weaken the safety rules. These stay:
   - learned memories only add notes and never hide a finding;
   - verifiers may lower an impact but never raise it;
   - secrets are always redacted in reports, and restore copies stay private and git-ignored;
   - the mutation runner always puts the original files back.

## Repository guidance

`AGENTS.md` files provide directory-scoped context for contributors and coding
agents. `project-context.yaml` records the detected stack and validation
commands. The navigation aids in `indexes/` and reusable scaffolds in
`templates/` should be updated when major repository responsibilities or
conventions change. Templates are parameterized source files; no renderer is
bundled.

## Before you open a pull request

```
python3 plugin/tests/run_tests.py
claude plugin validate --strict .
claude plugin validate --strict plugin
claude plugin validate --strict --profile directory plugin
```

All four have to pass. In a full checkout, `run_tests.py` also runs `eval/golden.py`, `eval/replay.py`, `eval/score.py --selftest` and `eval/lens.py` on every `eval/lens*.json` (see `plugin/tests/cases_17.py`), so one command covers every free check. CI still runs each of them as its own step, and you can run any of them alone.

None of these checks needs a model, an account or a network connection beyond installing Claude Code. CI (`.github/workflows/ci.yml`) runs them on Python 3.9 to 3.14 for every push and pull request. The script tests also run on native Windows, macOS and WSL2, and a failure on any of them fails the CI run.

What the eval checks do:

- `golden.py` checks that the scripted checks still find exactly what they found on each eval fixture. If your change is meant to alter that, rerun it with `CRITIC_UPDATE_GOLDEN=1` and explain the diff in your pull request.
- `replay.py` runs recorded review runs (the models' reviews, groups and verdicts) through the counting scripts and checks that the outcome hasn't changed. Use `CRITIC_UPDATE_REPLAY=1` only for a change meant to alter it.
- `score.py --selftest` checks that the accept/kill gate can still fail.
- `lens.py` measures each scripted lens against its planted defects, clean twin and decoys.

The last validation command checks part of what Anthropic's plugin directory checks. It passes, but the directory itself won't take Curmudgeon yet. It accepts no hooks and no scripts from organizations Anthropic hasn't verified, and there's no way to apply for that yet. Until it opens, Curmudgeon installs from this repository's own marketplace with its scripts and hooks intact.

## Reporting a wrong finding

Open an issue with the finding as `.critic/findings.jsonl` shows it (redact anything private), the code it pointed at, and why it's wrong. False alarms are the most useful bug reports Curmudgeon gets.

Comments in the code cite design rulings as `§2` or `§5.NN`. [plugin/RULINGS.md](plugin/RULINGS.md) says what each one decided.
