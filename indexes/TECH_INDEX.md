## Technology index

### Languages and formats

- Python 3.9+: runtime scripts, hooks, tests, and evaluation tooling.
- POSIX shell: hook launcher and cross-platform startup wrapper.
- Markdown: skills, agent briefs, references, and project documentation.
- JSON and YAML: plugin metadata, rule data, CI, and test fixtures.
- Handlebars-style placeholders: reusable text templates in `templates/`.

### Platform support

- Windows, macOS, Linux, and WSL2 are supported targets.
- Python compatibility and OS coverage are tested in CI.

### Tooling

- Test runner: `python plugin/tests/run_tests.py`.
- Offline evaluation: `python eval/golden.py`, `python eval/replay.py`, and
  `python eval/score.py --selftest`.
- Claude Code CLI validation: the three strict validation commands in
  `CONTRIBUTING.md`.
