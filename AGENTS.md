# Working on Curmudgeon (for AI coding agents)

Curmudgeon is a free, MIT-licensed review and audit plugin for Claude Code. Read `CONTRIBUTING.md` first; this file
only summarises it and adds the commands. If the two differ, `CONTRIBUTING.md` wins.

## Check your work before any commit

```
python3 plugin/tests/run_tests.py
claude plugin validate --strict .
claude plugin validate --strict plugin
claude plugin validate --strict --profile directory plugin
```

## Where a test goes

Every bug fix ships with a test that fails on the old code. Add it to the highest-numbered part,
`plugin/tests/cases_N.py` (look at the folder; do not guess the number). Name the test after the finding it fixes.
`CRITIC_TEST_ONLY=<text>` runs only the tests whose name contains that text.

## Rules that must not weaken (a change to any of these needs the owner's explicit yes)

1. Reviewers are blind: they never see each other's reviews or the scan.
2. Votes are counted by a script, never by a model.
3. A quote that is not at its cited line retracts the finding.
4. Each surviving finding is re-checked by a blind verifier. A verifier may lower an impact, never raise it, and a
   refutation must cite a real guard as `file:line`.
5. False alarms are measured against decoys and clean twins. Precision comes before recall.
6. Nothing leaves the machine by default. A network call is opt-in and listed in the README.
7. Secrets are redacted in every report; restore copies stay private and git-ignored.
8. Learned memories only add notes and never hide a finding.
9. Never install a tool on a user's machine or in the plugin's runtime without asking.
10. Compare, never copy: ideas from other tools are welcome; their code and rule text are not, unless the licence
    allows it and the file header credits them.

## Layout

- `plugin/`: what users install. Do not add agent-guidance files inside it.
- `plugin/skills/review/scripts/`: the scripts that count votes and check evidence.
- `plugin/tests/`: script tests, with golden and replay checks.
- `eval/`: planted-defect fixtures, clean twins, decoys and the benchmark harness.
