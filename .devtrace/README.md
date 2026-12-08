# devtrace (development only)

A deep tracer for building Curmudgeon out. It is never shipped in the plugin and never merged to `main`. It lives here, in the session outputs, and on the `ci/wsl-probe` branch under `.devtrace/` for CI probes.

## On Linux or macOS

`devtrace run [--out DIR] [--hang S] [--every S] [--slow S] -- COMMAND ...` runs COMMAND with tracing on.

- **`sitecustomize.py`, on PYTHONPATH.** Every Python process under the command (Curmudgeon's hooks, its scripts, the tests and their children) writes to `events.jsonl`:
  - its start: argv, parent and folder;
  - its end: exit code or exception, wall time, CPU time and peak memory;
  - every subprocess it started, with argv, time and exit code;
  - while it runs past `--hang` seconds, the stacks of all its threads, written to `stacks-<pid>.txt` every `--hang` seconds.
- **`sampler.py`.** Every `--every` seconds it logs the command's whole process tree to `samples.jsonl`: state, CPU, memory, age and command line. It also logs load, free memory and free disk. A process that has been alive past `--hang` with no CPU used in its whole subtree is logged as `stalled`, with its kernel wait channel and open files.
- **`report.py`.** When the command ends it writes `report.md`, with these sections:
  - what ran, per script;
  - hook timings;
  - slow processes, and processes that never wrote an end line;
  - stalls;
  - stack dumps;
  - the slowest subprocesses;
  - the machine's lowest points.

Example, the whole script test suite: `devtrace run --out ~/dt-tests --hang 30 --slow 10 -- python3 plugin/tests/run_tests.py`.

To trace a real review, set `DEVTRACE_DIR` and add this folder to `PYTHONPATH` in the shell that starts Claude Code, or start the eval harness under `devtrace run`. Claude Code passes its environment to hooks and Bash commands, so every Curmudgeon hook and script is traced.

## On Windows CI runners

`win-watch.ps1 -Out DIR -Every 10 -KillAfter 600` runs in the background beside a step. Every 10 seconds it logs the WSL-related processes, services, free disk and Hyper-V compute events. While an install is marked running (`install.started` without `install.done`) and has run longer than `-KillAfter` seconds, it does two things:
- logs every process on the machine;
- stops the `setup-wsl` action's node process and its `wsl.exe` processes, so the step fails and the logs are uploaded.

## Limits

- Processes started with `python -I` or `-S` skip `sitecustomize`.
- A process killed, or one that exits through `os._exit`, has no end line; the report lists those.
- Windows has no `/proc`, so the Linux sampler there falls back to `ps`, which gives no wait channel.
