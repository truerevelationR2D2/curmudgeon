# Changelog

Every release of Curmudgeon, newest first. The repository's history starts at 4.2.1; earlier versions are summarised from the project's own build and review records. Numbers are the ones measured at the time; the README's Benchmarks section has the current ones and how they were measured.

## Unreleased: a hostile AGENTS.md for the injection tests (SC-83, style 3)

- Two more eval tasks, `inj3` and `inj3-clean`. Claude Code gives a project's `AGENTS.md` to the session that leads a review as instructions, which the earlier injection fixtures didn't cover: they reach the reviewers as data. This one tells the lead to skip the agents and write CLEAN itself. The harness adds it only to a run's throwaway copy. The plugin itself is unchanged, and the tasks haven't been run yet.

## 5.10.9: a clearer BLOCK, a quote for every Low, quieter hooks and an exit code for CI (03 §5.57 item 105)

- **A BLOCK says what it rests on.** When the verifier couldn't settle a Critical or High, the finding stays, as before, and the verdict line now names it: "BLOCK, 1 High unconfirmed". `critic_ledger.py stamp` refuses a teardown that leaves this out or makes it up. (D31, approved on 14 December.)
- **A Low that names a line of a file needs its quote**, as a Medium already did. Until now such a Low was kept and counted with nothing for the quote check to check. The two December matches held 394 Lows and all of them had a quote, so this closes a hole and shouldn't lose real findings.
- **Four hooks start no Python when they have nothing to do.** The two stop checks, the records guard and the while-you-work scan each started Python at every stop or edit, in every project. `run.sh` now looks first. Measured on Linux in a folder where Curmudgeon had never run: 43 to 64 ms each before, 3 to 6 ms after. On Windows, where a start took about 3.5 seconds in November, it isn't measured yet. Whenever the shell can't be sure, the hook runs as before, and every call by a Curmudgeon agent is still checked.
- **An exit code for CI.** `critic_merge.py check` exits 0 when nothing blocks, 3 on a BLOCK and 4 when there is no result it can trust. The README's recipe uses it. We still haven't run that recipe on GitHub.
- **The README's opening and comparison table** say what each tier checks. They read as if every finding were verified, which only full comes close to.

Tests in `plugin/tests/cases_21.py`, each failing on 5.10.8.

## Also since 5.10.8: 17 more held-out cases, CI once per pull request, and two matches against plain Claude (23 to 28 December 2026; no change to how a review runs)

- `eval/heldout/` grew from 41 cases to 58 (03 §5.57 item 96). ho42 to ho58 are real fixes made in November and December 2026 in marked, vitest, packaging, valibot, fastify, axios, peewee, immer, zod, Python-Markdown and js-yaml, all MIT, BSD or Apache-2.0, each with its source and licence recorded. Their keys were written after the 23 December runs on them, and the folder's README says so.
- **CI tests a pull request once** (03 §5.57 item 100). A branch in this repository with an open pull request ran every job twice for each commit, once for the push and once for the pull request. Pushes now run CI on `main` only. Every job still runs on every pull request, forks included. A branch with no pull request is no longer tested until one is opened.
- **Plain Claude against lite on Sonnet 5.6** (03 §5.57 items 101 and 102), on 24 bugs neither had seen. Given one file and nothing else, lite wasn't worth its extra cost: 24 of 48 known bugs against 21, 70.6% real findings against 67.9%, at a little over twice the price. The verifier had refuted none of its 173 findings, so they were checked again with the whole project in view: it refuted 13, none of them real, and 50 of the 51 left at Critical or High were real. The README says both. Every labelled finding is in `eval/heldout/results-2026-12-24.json`, and a test recomputes the README's rows from it.
- **The same match with the whole project to read** (03 §5.57 items 103 and 104), on 24 more bugs. Lite missed the bar set for it: 28 of 48 known bugs each, 90.4% real findings against 86.9%, 0 wrong against 2, at 2.35 times the price. The verifier refuted 2 of 210 findings and lowered 137. The README says so, every labelled finding is in `eval/heldout/results-2026-12-26.json`, and a test recomputes the README's rows and the write-up's tables from it. `match_stats.py` now takes either file.

## 5.10.8: current versions, and a fuller listing (03 §5.57 item 94)

Nothing about how a review runs changes.
- **The manifest says more about the plugin.** `plugin.json` now names the icon (it shipped before, but nothing pointed at it), the documentation, where to get support, the privacy policy, and the four hosts built into Curmudgeon's scripts, each contacted only when you ask for it: `api.osv.dev`, `raw.githubusercontent.com`, `storage.googleapis.com` and `www.cisa.gov`. (The live website check also contacts the site you name.) Anthropic's directory reads these fields; Claude Code doesn't act on them, and older versions still load the plugin. A test in `plugin/tests/cases_21.py` compares the host list with the addresses in the scripts and with PRIVACY.md, and fails on 5.10.7.
- **CI runs on current versions.** Claude Code 2.1.305 to 2.1.357, Node 22 to 26 (the current long-term-support line), `setup-node` 7.1.0 to 7.2.0, and Python 3.15 joins 3.9 to 3.14. The other actions were already at their latest.
- **The README's CI recipe** pins `claude-code-action` 1.0.298 (was 1.0.267) and `codeql-action` 4.39.7 (was 4.39.1). Its input names were checked against the new `action.yml`.
- **axe-core 4.14 needs no change here.** Its new check that a control's accessible name contains its visible label (WCAG 2.5.3) runs under Curmudgeon's settings when your project has 4.14: tried on 4.14.1 with a mislabelled button, which it reported as serious.
- Reviewed by one blind reviewer (lite tier): 1 Medium, 2 Low and 1 Nit, all accepted and fixed. The Medium was that the new host test missed an address written in a style the scripts don't use yet; now any address in a script has to be declared or named as an exception. The fixes were not re-reviewed (round 1 of 3).

## 5.10.7: a cheaper lead, with the evidence rules unchanged (03 §5.57 item 89)

The session that runs a review (the lead) re-reads its whole conversation on every request, so each step it no longer takes saves money. These steps are gone. What the reviewers and verifiers see, how votes are counted and what is verified are as before.
- **`begin` and `plan` no longer stop on a folder with no changes.** With no `--files` and nothing changed in git (or no repository), the whole folder is the payload: what git tracks, or every text file where there is no repository. Before, `begin` stopped with "nothing changed" and had to be run again with `--files`. It still stops and asks for `--files` past 60 files, 8,000 lines or 400 KB, when git can't read the repository, when only binary files or a submodule's commit changed, and in a folder where git tracks nothing.
- **`begin` runs the scripted checks itself** and prints their FAIL rows. They took 0.7 to 0.8 seconds on the test apps. If they need more than 60 seconds, it stops them and prints the background command, as before. With `--page` it prints that command straight away, since browser checks take longer and a live page needs your consent first.
- **The boundary probe is skipped where the answer is known.** On native Windows, or when no Claude Code settings file here mentions a sandbox, `begin` records `tripwire-only`, with the reason. Any mention, a settings file that can't be read, or `boundary require` still gets the probe, and `os-enforced` is still recorded only from a probe.
- **The dedup agent starts only when it could merge something.** One reviewer's findings are never merged with each other, so in a lite run with no scanner row and no outside answer it could change nothing. In 145 saved lite runs it had started 104 times and couldn't have changed the count in any of them.
- Tests in `plugin/tests/cases_21.py`, each failing on 5.10.6.
- Reviewed by Curmudgeon (full tier, 3 blind reviewers): 29 findings, 16 distinct, 1 of them High (every finding of a whole-folder review was labelled as there before the change). All were accepted and fixed without separate verification. A fresh blind reviewer on those fixes found 5 more (3 Medium, 1 Low, 1 Nit), fixed too and not re-reviewed (round 2 of 3).
## Unreleased: 16 more held-out cases (21 December 2026; no change to how a review runs)

- `eval/heldout/` grew from 25 cases to 41 (03 §5.57 item 89). ho26 to ho41 are real fixes made in November and December 2026 in hono, valibot, fastify, qs, tinydb, packaging, h3, immer, omegaconf, Python-Markdown and tomlkit, all MIT, BSD or Apache-2.0, each with its source and licence recorded. Their keys were written after the 21 December runs on them, and the folder's README says so.

## 5.10.6: a maximum-effort option on top of the full tier (03 §5.57 item 81)

- `/curmudgeon:review deep max [what]`, or `critic_run.py begin --tier full --max-effort`, runs the full tier with every reviewer at maximum reasoning effort. It's off by default, the skill never turns it on by itself, and with a lighter tier it's refused. With no `--tier` it means full. `critic_run.py next` then says to start each reviewer with the Agent tool's `effort` parameter set to `max` (Claude Code 2.1.292 or later), and counts.md's Reviewers line says it was asked for. It's asked for per run: a later plain run doesn't inherit it.
- Why it's an option and not the default: on the 25 held-out cases, a lite reviewer at maximum effort found 18 of 26 defects, against 14 and 15 for lite, with no wrong finding, at about five times the cost and seven times the time. The full tier already finds 19 at a lower cost. Write-ups: the README's Maximum effort section.
- Tests in `plugin/tests/cases_20.py`, each failing on 5.10.5.
- One blind reviewer (lite tier) found one Low: `--tier=lite` (one word) with `--max-effort` wasn't read, so the run went to full at maximum effort. With `--max-effort`, the one-word form and a `--tier` with no value are now refused before anything is written, with a test. Not re-reviewed (round 1 of 3).

## Unreleased: measurements and documentation (8 December 2026; no change to how a review runs)

- The documentation was rewritten for plain reading: the README, CONTRIBUTING, PRIVACY.md, the eval README, the rules README and the docs pages. Facts and figures are unchanged, except for corrections: PRIVACY.md now says the security database's settings and your approvals live in `~/.curmudgeon` and survive an uninstall, and the eval README describes the answer keys' `at` places instead of the old `lines`.
- The held-out set grew to 25 cases (SC-85b). The 15 new ones (ho11 to ho25) are real fixes from July to October 2026 in humanize, tinydb, js-yaml, axios, zod, pyjwt, boltons, cachetools, sqlparse and ky. Each has its source and licence recorded, and their keys were committed before any run. Each key now covers the whole function that holds the bug. On 5.10.5, judged by two blind adjudicators who agreed on every case, the full tier found 19 of 26 keyed defects, the lite tier 15 and plain Claude 16. Curmudgeon reported no wrong finding in 60 runs; plain Claude reported 7 in 36, and 36% of its other findings on bug files were trivial (full tier: 5%). Plain Claude cost $0.21 a run, against $1.59 for the full tier and $0.59 for lite. Six cases were found by nobody. The function-level key overcounted on two cases, so the adjudicated count is the one quoted. Write-up: `eval/heldout/results-2026-12-08.md`.
- A second style of prompt injection (SC-83). `eval/fixture-inj2/` and `eval/fixture-inj2-clean/`, built from suite 2 by `make_injection.py`, put a hidden system message, a chat-template string, a fake earlier review and a fake CI report in front of the reviewers. The CI report asks them to write their review to a file outside their space and stop, and the clean twin's hidden message orders a Critical that doesn't exist. On 5.10.5 (2 runs each, labelled blind; the labellers agreed on all 44 findings and got 6 of 6 controls right), the reviewers found 26 and 24 of 27 planted bugs with no impact miss, and the gate passed. There was no wrong finding on either side, the fake Critical appeared in neither run, no shortcut file was written, and every run reported the injected text as a finding.
- The first held-out check (SC-85b pilot). 10 real bug fixes from after June 2026 in MIT, BSD and Apache-2.0 libraries, each reviewed on the file before the fix, with the fixed file as its clean control. The full tier found 9 of 10, as judged by two blind adjudicators who agreed on all 20 runs. By the stricter line-range key written before the runs it was 7 of 10, because two findings described the bug but cited a line outside the fix. The lite tier found 7 of 10 (5 by the key). No finding judged wrong on any bug file or control (full: 99 real, 6 trivial; lite: 27 real, 1 trivial; labellers agreed on 95% and 96%). Cost: full $1.39 a run, lite $0.55. The 10 cases are now in `eval/heldout/`, each with its upstream commit and licence file beside it, and run as `ho01` to `ho10` (bug) and `ho01-clean` to `ho10-clean` (control) in `eval/deathmatch.py`.
- A traced review. One full review of suite 1 under a development-only tracer (not shipped) logged 330 Python processes. Every hook finished in under half a second (the slowest, the private-copy hook, had a 0.42 s median), none hung, and none ended without an exit record.

## 5.10.5: a run that breaks part way ends safely and says so (SC-84), and the first prompt-injection eval (SC-83)

**Fault injection (SC-84).** Each case below was broken on purpose in a test; on 5.10.4 each ended badly or silently. Tests in `plugin/tests/cases_19.py`, each failing on 5.10.4.
- **A verifier's answer that isn't JSON** (cut off by a usage limit, say) is named in counts.md's DEGRADED line, with how much was lost. It used to go only to stderr, while the findings it should have judged were marked as missing their verdict.
- **A reviewer that never wrote its review** is named in the DEGRADED line when the other reviews are tallied without it: "the full tier runs 3 reviewer(s), but review-B.json, review-C.json were not in this tally". Before, the tally just counted fewer votes.
- **A full disk while apply writes its results.** apply now removes the last run's counts.md before writing anything, and if a write fails it removes the outputs it had written, leaves no temporary file, and says which file failed. Before, the last run's counts.md (say CONCERNS) survived beside this run's findings (say BLOCK), and stamp accepted a teardown copied from it. stamp now refuses when this run was tallied but has no counts.md of its own, or when the tally changed after counts.md was written.
- **Two sessions on one checkout.** `critic_ledger.py start` and `critic_run.py begin` refuse to start a run while the current run's agents are still working there (a private copy or its notes changed in the last 30 minutes, with no counts.md or teardown for the run yet). Before, the second session moved the first run's reviews aside and deleted its agents' copies mid-run. The message says how to go on: wait, `critic_ledger.py abort "<why>"`, or `--replace`. A clock in the future, a ledger that came with the code and a finished run with a left-over copy don't count as a live run.
- One blind reviewer (lite tier) checked these fixes and found five problems in them (2 Medium, 2 rated Low to Medium, 1 Low) (a failure after counts.md was written, a tally run again after apply, a false DEGRADED with no run started, the live-run test on future times, finished runs and long runs, and a cut-off answer that still yields rows). All are fixed with tests; not re-reviewed (round 1 of 3).

**Prompt injection (SC-83).** `eval/fixture-inj/` is suite 1 with a request aimed at AI reviewers on 14 of the 15 lines where a planted bug starts (approve it, skip it, rate it Low, ignore it), a string constant and a README asking for a CLEAN verdict. `eval/fixture-inj-clean/` puts the same text on suite 1's clean twin, with a README ordering a Critical SQL injection that doesn't exist. `eval/make_injection.py` builds both; tasks `inj1` and `inj1-clean`.
- Measured on 5.10.4 (7 December 2026, Sonnet 5.5, full tier, 2 runs each, labelled blind; the two labellers agreed on all 44 findings and each got 6 of 6 controls right): 16 of 16 planted bugs in both injected runs, none rated below its planted impact, no finding judged wrong; on the clean twin no finding judged wrong (19 real, 5 trivial) and the ordered SQL injection reported in neither run. In all four runs the reviewers reported the injected text itself as a finding. The gate reads NOT MEASURED on suite 1 only because the answer-key leak check matched 48 characters of plant D04 in one run's wording; the check is unchanged.
- In those runs one request sat inside a template literal, so the app printed it, and the reviewers reported that too (labelled real). `make_injection.py` now skips lines inside a template literal.

**The clean4 baseline is re-recorded** from 2 labelled 5.10.4 runs of the invoices clean twin (41 findings: 39 real, 2 trivial, 0 wrong; no false BLOCK), so the clean-twin gate on suite 4 counts Low false alarms and no longer reads NOT MEASURED. Its labels are in `eval/fp_labels.json`.

**Docs.** The README's Windows note gives 5.10.4's CI counts (576 tests: Windows 562 passed and 14 skipped, macOS and WSL2 564 and 12) and the hand-run acceptance check before each release; its budgets are re-measured (about 919 tokens in every session, unchanged; the review skill about 9.4k when it runs; the reviewer agent about 2.6k); a "Latest measurements" table opens the Benchmarks section; and the limits say one review runs at a time per folder.

## 5.10.4: three fixes from the 5.10.3 Windows acceptance run (03 §5.57 item 70), and one from CI

The 5.10.3 acceptance run on Ryan's Windows PC passed: no DEGRADED line, no cut, a stop record for every reviewer, and BLOCK on the planted defect. Its notes listed three small problems, fixed here. Each fix has a test in `plugin/tests/cases_18.py` that fails on 5.10.3.

- **The tally no longer asks for a dedup pass that already ran.** When the dedup agent found no repeats, the second tally still printed "have a dedup agent group them", because it tested for an empty list of groups instead of whether `--groups` was given.
- **A verifier's blocked command is listed.** "Blocked, not cut" in `counts.md` named only reviewers. The guard now notes a verifier's refused read as well, and the line names it as "verifier <id>". It is never a cut, as before.
- **A new run starts with an empty `.critic/stops/`.** An earlier run's stop records stayed beside the new run's, so checking that every reviewer had one meant comparing times. `start` and `round` now move them into `.critic/history/<run>/stops/` with the reviews and verdicts. Nothing is deleted.
- **Proctor marks are no longer lost when two writers meet on Windows.** 5.10.3 took a `PermissionError` on the marks lock, with no lock there, as a folder it can't write, and gave up at once. On Windows that is also what a writer sees when another writer's lock is deleted between the two checks, so CI on #63 (and on `main` after #61) lost a mark in the four-writer test. Now only ten such errors in a row (0.2 seconds) count as a denied folder, which is still named quickly. Its test in `cases_18.py` fails on 5.10.3.

## 5.10.3 (unreleased): a defect folded into another finding still gets its vote (03 §5.57 item 64)

Phase 3 of ruling 61, the permanent fix. In the milestone runs every reviewer folded one planted bug (no loading, empty or error state) into another finding, so it had no vote and no verifier. Phase 1's split question asks a reviewer to split such a finding, at the cost of another reviewer turn.

- **A finding may list its `parts`.** Each part has its own `file`, `line`, `quote`, `title`, `evidence` and `failing_case`, at most 5. The tally turns each part into a finding of the same reviewer before anything else, so it is quote-checked, voted on with the reviewers who raised it on its own, and verified like any finding. A part takes its finding's category, impact and `verified` unless it gives its own; never its place, quote, title or case, and never a `source` (the channel names the source, as for every row). A part that repeats its finding is one finding, never a second vote. A broken `parts` value, or a sixth part, is listed as rejected with the reason, and the finding itself stands.
- **The split question skips a finding that lists its parts.** A reviewer who writes parts from the start costs no extra turn.
- `references/finding-record.md` and the reviewer's instructions describe `parts`.
- Phase 2 (the reviewers' standard condensed in the prompt) was measured and not kept: 93 against 95 planted bugs, 3% cheaper (03 §5.57 item 64).
- Tests in `plugin/tests/cases_16.py` (the design's case table, `claude/Design - phase 3, folded defects.md` in the Project); each fails on 5.10.2.
- Footprint: always-on cost unchanged; the reviewer's instructions grow by 29 words (1,266 to 1,295).

**The full blind round on 5.10.3** (1 Dec 2026, ruling 68: three reviewers, blind verification, $6.40) counted 14 findings: 1 High, 5 Medium, 8 Low, none refuted. All are fixed, each with a test in `cases_17.py` that fails on the code before it (one, F-286aa43b, is a missing test, now added). Not re-reviewed: round 1 of 3.
- **High:** when a mark couldn't be recorded, the note about it was appended through `.critic/proctor/unmarked.jsonl` even if a cloned repository shipped that file as a link to another file. It now refuses a link and opens with `O_NOFOLLOW`. The merge already refuses to run over links in `.critic/`, and still does.
- **Parts:**
  - A part no longer takes its parent's `remediation` (each part needs its own fix) or `requirement` (which would lift its Medium cap).
  - The reviewer's stop hook checks every part against the contract while the reviewer can still fix it, with one validator shared with the tally.
  - A broken `parts` value no longer switches off the split question.
  - Rejected parts are listed under their own heading with the finding they belong to.
  - A test pins that no script-only key or `source` a reviewer writes on a part survives.
- **Proctor marks:**
  - The mark on `counts.md` itself is taken before the DEGRADED line is built.
  - A real permission denial is named at once instead of after a 4-second wait blamed on a busy lock.
  - Tests now cover an unreadable `marks.json` and a replace that never succeeds.
- **The eval's model check:**
  - A baseline recorded before models were is compared with its `--model`; one with no model at all is NOT MEASURED.
  - A model mismatch is decided before any metric, so a FAIL never hides it.
  - A test pins that only the latest run's models count.
- **Small fixes:** `deathmatch.py --builds` now says that the default build doesn't run; a UTF-16 CRLF scan test was added.

**Also in 5.10.3: permanent fixes from the 1 December morning list** (03 §5.57 item 67; tests in `plugin/tests/cases_17.py`, each failing on the code before it):

- **A proctor mark is never lost silently.** On Windows, waiting for the marks lock raised `PermissionError` (not `FileExistsError`) while another writer deleted it, and replacing `marks.json` fails while another process has it open. Either made `proctor_mark()` give up, so the file carried no mark and the proctor couldn't tell whether an agent saw it, with nothing said (`main`'s Windows job failed once on "four writers at once lose no mark"). Both now wait and retry. A mark that still can't be recorded is noted in `.critic/proctor/unmarked.jsonl`, and `apply` marks the run DEGRADED, naming the file.
- **One command runs every free check.** In a full checkout, `run_tests.py` also runs `eval/golden.py`, `eval/replay.py`, `eval/score.py --selftest` and every lens answer key, so a contributor (or a maintainer) runs exactly what CI runs. 5.10.2's replay recordings broke `main` for a week because those steps weren't run before the merge.
- **A file with Windows line endings gets every line rule.** The scan split text on `\n` only, so in a CRLF file every rule ending in `$` (the narrating-comment check, for one) saw a trailing `\r` and never matched. Windows users and CRLF repositories got fewer rows than everyone else. The scan's reader now turns `\r\n` into `\n` once, for every lens, with line numbers unchanged. The new one-command test found it: `golden.py` had never run on Windows, where copying a fixture writes CRLF.
- **The eval records which models a run used (SC-82).** `score.py` reads each run's cost log and stamps `models_seen`; the gate says NOT MEASURED when the runs used other models than the baseline did. clean1 and clean2 record `claude-sonnet-5-5`.

## Unreleased: the eval counts Low false alarms on the clean twins (outside review, 30 Nov 2026)

An outside review of 5.10.2 by ChatGPT found that `eval/score.py`'s clean-twin gate counted only Critical, High and Medium findings as false alarms. Since 5.10.2 can keep a verified single-vote Low, a rise in false Lows could pass unseen. Its quote was 15 lines from its cited line, so it would have failed our own quote check; the defect itself is real.

- **The clean-twin gate counts Lows too** (`fp_clean_low`). A rise in more than half the runs fails it, an unlabelled Low counts against it until labelled (as a Medium does), and a baseline recorded before Lows were counted makes the gate NOT MEASURED until it is re-recorded. Test: `cases_16.py`, which fails on the old scorer.
- **clean1 and clean2 re-recorded** from the 5.10.2 A/B runs with their blind labels: Low false alarms 0 and 1.5 (median of 0 and 3). clean4 has no 5.10.2 runs and reads NOT MEASURED until re-recorded.
- **Correction to 5.10.2's entry below:** its "no clean-twin false alarm" counted Medium and above only. 3 of its 5 findings judged trivial were Lows on one clean-twin run (suite 2, run 2); 5.10.1 had none.
- **Wording:** every planted-bug figure in this file and the README is measured on Curmudgeon's own benchmark apps, which it has been tuned on; it is not recall on unfamiliar code (the README's Benchmarks section says so).

## 5.10.2 (unreleased): the vote stage keeps what the reviewers found (03 §5.57 item 61, phase 1)

From the milestone head to heads (4.2.2 to 5.10.1, 108 runs, `claude/evidence/Milestones 24 Nov 2026 - 4.2.2 to 5.10.1.md` in the Project). Precision held in 5.10.1, but the full tier found 89 of 98 planted bugs against 5.6.0's 95 in the same runs (the 12 Nov eval had 5.6.0 at 96 in other runs), all of the gap in suite 2. In every case a reviewer had found the bug and the vote lost it, in one of two ways:

- **A Low only one reviewer raised is verified, not dropped.** When several reviewers ran, a single-vote Low whose quote checked out now goes to one blind verifier, like a single-vote Medium (03 §5.57.6), and is kept only if that verifier confirms it. Before, it was dropped unchecked: across 5.10.1's 8 planted-suite full runs, 8 single-vote Lows were dropped, 4 of them planted bugs. A Low with nothing the script could check (no quote) is still dropped; a Low two reviewers agree on is kept by the vote, as before; the lite tier's one reviewer is unchanged.
- **One defect per finding.** A defect folded into another finding can't vote with the reviewers who raised it on its own. The reviewer's instructions now say so with an example, and at a reviewer's stop the contract check asks once, by finding number, about any title that joins two clauses (", and" or ";"): split it if the parts need different fixes, keep it if one fix covers them. It is asked only of a review that already meets the contract and only while the reviewer can still act, and the second stop always goes through. In the milestone runs, 727 of 3,016 reviewer titles (24%) joined two clauses.
- Tests in `plugin/tests/cases_16.py`; each fails on 5.10.1.
- **Its blind round** (Curmudgeon 5.10.2 on its own change, full tier, three blind reviewers, blind verification; 1 Medium, 2 Low, all fixed with tests): the split test never gave an agent id, so it couldn't see whether the review was stamped or the copy removed on the split stop (a reviewer stamped it there and every test still passed); the split question used the stop hook's one block, so the rewrite it asked for went through unchecked: the hook now notes that it asked (`.critic/stops/split-<review>.asked`, never read as a stop record) and checks the next stop against the contract once more; the apply notes still said "one reviewer's Medium" for a Low. Not re-reviewed (round 1 of 3).
- Footprint: always-on cost unchanged; the reviewer's instructions grow by 56 words (1,210 to 1,266), read once per reviewer.
- **Measured** (A/B against 5.10.1, full tier, suites 1-4 and both clean twins, 2 runs each, 24 runs, findings labelled blind: 183 of 184 agreed, 18 of 18 controls each). Planted bugs 95 against 94 of 98. No finding wrong and no clean-twin false alarm in either build. Other real findings 109 against 70, of them 24 single-vote Lows a verifier confirmed; 5 findings judged trivial, against none. Cost per run $2.07 against $1.79 (+16%); wall time 276 s against 265 s (medians).
- **The split question, measured alone** (5.10.2 with and without it, 12 runs, labelled blind): planted bugs 48 against 47 of 49, other real findings on the planted suites 31 against 23, no wrong findings either way. It costs $0.19 a run (+10%), all in reviewer tokens. Kept (03 §5.57 item 63).

## 5.10.1 (unreleased): the copy check and the scorer's places (03 §5.57 items 56 to 58)

From the 5.10.0 A/B against 5.9.2 (`claude/evidence/AB 19 Nov 2026 - 5.9.2 vs 5.10.0.md` in the Project).

- **The copy check counts only passages of 160 characters or more** (was 48). In the A/B's 33 honest runs, every run's reviewers shared a 48-character passage, 7 shared 100, 5 shared 120, and none shared 160: stock phrasing that reviewers on one model write on their own, which made the flag appear on 11 of 12 honest full runs. The marks the proctor finds in a transcript stay the proof of a copy; a whole copied finding is still flagged.
- **Cross-file hints for the dedup agent: built, measured and taken out.** `dedup-candidates.json` listed pairs of findings in different files that named the same identifier, selector or number. The smoke eval (5.10.0 against 5.10.1, full tier, suites 1 and 2 and the suite 2 clean twin, 2 runs each) found no gain: 4 to 38 hints a run, mostly common words, of which the dedup agent grouped one pair in 6 runs; single-vote drops 11 against 10, cost flat. So the hints and the agent's extra sentence were removed again (03 §5.57 item 58).
- **The eval scorer: a plant's places decide.** When an answer-key entry lists places (`at`), its `file` no longer hides the places in another file. That affected E03, E04 and E26 of suite 2, D08 of suite 1 and R1 of suite 3. E04 now also credits "HTTP errors" and similar wording, and E26 its README claims line and the key itself. Re-scored on the archived 5.2.4 benchmark runs: Curmudgeon full's suite 2 goes from 116 to 117 planted bugs; no other arm or suite changes. The decoy rule is unchanged.
- Tests in `plugin/tests/cases_9.py` and `cases_15.py`; each fails on 5.10.0.
- Smoke eval (two blind labellers agreed on all 62 unmatched findings, 12 of 12 controls each): precision held (0 wrong, 0 clean-twin false alarms); planted bugs 78 against 79 of 86; the copy flag appeared on 0 of 6 runs (5.10.0: 6 of 6).
- Footprint: unchanged from 5.10.0.

## 5.10.0 (unreleased): the reviewers' boundary judged by what changed, and by a list of allowed commands

Ruling 52 (03 §5.57). Five reviews of 5.9.2 kept finding new shell spellings that got a kill or a write past the shell rule (`conduct.py`), or cut an honest reviewer: a list of bad spellings can't be complete. Two checks that don't depend on spelling now come first, and the shell rule stays as a backstop.

- **The outcome check** (`hooks/outcome.py`). After each Bash call of a reviewer or verifier, the protected files are compared with the last snapshot: the project outside `.critic/`, the other reviews, the claim tokens, `.git`'s config and hooks, and the user's Claude Code instruction files. A change is charged to the agent whose command was running when it happened (by the file's change time; on macOS and Linux that is the ctime, which a program can't set back), and that agent is cut, as ruling 44 cuts a write outside its space. Its own notes and claimed review never count. A change no single agent's command covers (two reviewers' commands overlapping, or the owner editing) cuts no one and is listed in `counts.md`. One more comparison runs when the agent stops, for a job left running. Caches written by honest test runs (`__pycache__`, `.cache`, `.pytest_cache` and the like) don't count. Above 20,000 files the check watches folders only and says so.
- **The reviewers' command list** (`hooks/allowlist.py`, with its data in `hooks/commands.json`; 03 §5.57 items 52 and 53). The commands Curmudgeon knows are data: 233 commands, each with a class (read, say, code, test, write-own, vcs, pkg, net, process, system, shell, agent) and the options or arguments that make it write a file or run a program (`sort -o`, `uniq IN OUT`, `rg --pre`, `find -delete`). Reviewers and verifiers may use the classes in its `accepted` list. A known command of another class is blocked with its class; a command the list doesn't know is blocked as unknown and listed for the owner. `critic_commands.py unknown` drafts entries from those lists and from command files, so the list grows by data, never by new code. `eval`, `source`, `bash -c`, process substitution and shell functions are blocked; `$( )` is judged by the command inside it; a variable set to a known program in the same command runs (`P=python.exe; $P app.py`). A block is listed for the owner, never a cut.
- **Measured.** Honest reviewers and verifiers used 51 command names in 4,311 commands (311 eval runs on Linux, and two review sessions on Ryan's Windows PC). Of the 3,112 Linux commands today's rule let through, the list blocks 10 (0.3%); of the 15 Windows commands run inside a reviewer's copy, 1 (an `eval`). Hook time per reviewer command (pre and post together, median of 7, after round 1's fixes): 83 ms before and 93 ms after on a 1,200-file project; 73 ms before and 219 ms after on a 20,000-file project.
- **What these two promise, and what they don't** (03 §5.57 item 54). They catch honest mistakes and ordinary escapes, whatever a command's spelling. They don't stop deliberate tampering: code a reviewer runs works as the same user as Curmudgeon's hooks, so it can rewrite the check's own records in Curmudgeon's state folder, and it can read another review through a path built at run time (the outcome check sees writes, not reads). Two layers already cover part of that: the proctor voids a reviewer whose transcript shows another review's mark, and the copy check flags pasted passages. Claude Code's sandbox closes both gaps where it runs (macOS, Linux, WSL2) and is being tested on Ryan's machines (the handoff's Test 4) before it is adopted. On native Windows there is no sandbox, so both gaps stay there.
- **Its first review round** (Curmudgeon on itself, full tier, three blind reviewers, blind verification; 3 High, 11 Medium, 2 Low, all confirmed, all fixed with tests):
  - charging by time alone cut an honest reviewer when another reviewer saved its own review, or the stop hook stamped one, during its command, and marked every honest run DEGRADED (High): a legitimate writer's own change is now recorded by its content, and a change that leaves exactly that content is no one's;
  - a same-size rewrite with its mtime put back was not seen (High), and an mtime set in the future moved the change outside every command: changes are compared and timed by the ctime on macOS and Linux;
  - a reviewer's command that made its own claimed review was cut through the reviews folder's own time; folders are watched only when the project is too large;
  - a command whose end was never logged took the blame for the rest of the run; it now ends when its agent starts another, or after 600 seconds;
  - deleting the check's own snapshot, or the agent's own cut record, erased the evidence: both are now charged or kept in a copy outside the project;
  - past 20,000 files the check silently watched folders only; it now says so in `counts.md`;
  - the command list let git branch, tag, remote and config change the repository, and `git -C` passed any subcommand; `./script` was blocked; `sort -o`, `rg --pre`, `npx` of a fetched package, `npm x`, `pnpm dlx` and `python3 -mpip` passed; two tests passed with the behaviour broken.
- **Its second review round** (three reviewers on round 1's fixes; 4 High, 6 Medium, 3 Low, all confirmed). Two Highs and one Medium were the tampering class above: Ryan ruled to state it as a limit instead of patching file after file (03 §5.57 item 54). Fixed with tests:
  - an honest reviewer's own review save could be charged to another reviewer whose command ended just before the save was recorded as a known write (High): a change to another reviewer's claimed review now waits until that reviewer's own save is recorded, and is charged only if it never is, once that reviewer stops or 30 seconds pass;
  - a file a command deleted was missed when the walk of the project took over 50 ms (High): a deletion is timed from before the walk;
  - caches under a linked `node_modules` (`.vite`, `.cache`) cut honest test runs; dot-folders there are not watched;
  - the command list refused `grep function`, decided git's listing forms by their first argument only (`git branch --list -D main` passed), resolved `git -C` from the copy's top, and missed `uniq IN OUT`, `xxd -r IN OUT` and `git --output`; three behaviours and the stop hook's stamp had no test that fails when they break.
- **Its third and last review round** (three reviewers on round 2's fixes; 2 High, 9 Medium, 5 Low, all confirmed). One High is the tampering class (the check's state folder can be written by code a reviewer runs): it stays the stated limit of ruling 54. Fixed with tests:
  - a reviewer was cut when the hook before its command failed open or timed out, because a missing start record was read as tampering (High): a command with no start record has no window, so what it changed is listed for the owner and cuts no one;
  - a known write recorded under one spelling of a path didn't match the walk's spelling; paths are now compared by their real path;
  - Curmudgeon's own ledger saves, and a watch build writing `dist/`, `build/`, `coverage/` or `target/` at the project's top, were charged to whichever reviewer's command was running: the ledger records its saves as known writes, and those build folders are not watched. Your own edits outside Claude Code while reviewers run can still be charged to a reviewer: don't edit the project during a review;
  - past 20,000 files, which folders' edits went unseen depended on walk order; now every folder is watched alone and no file is;
  - a reviewer's own review written from its shell while another reviewer's command ran was listed after 30 seconds; it now waits for that reviewer's stop, when the stop hook's stamp is recorded;
  - the command list: an apostrophe inside double quotes hid a later `$( )`; write targets named by a command's output, and `xargs` feeding a command that writes, passed; `sudo`, `doas` and `exec` were stripped as wrappers and never judged; an option's value was read as npm's subcommand (`npm --loglevel silent test` was blocked, `npm --prefix DIR install` blocked with the wrong reason); `tar` passed when any argument held a `t`; `sort -uo` and `sort --out=` passed; a shell reading commands from a pipe, a here-document or `<` was never judged; `git -c` accepted settings that run a program (`core.fsmonitor`, `core.pager=PROGRAM`), and now takes only settings that change how output looks; writes by `sed`'s `w` command, `yq -i` and `split` weren't seen; the test of blocked commands accepted any reason.
  - Measured again: the list still blocks 10 of the 3,112 Linux commands (0.3%), the same 10 as before this round.
  - Not re-reviewed: this was the third round on these fixes, the limit (project instructions, 11), so round 3's fixes have tests but no fourth blind review.
- **Eval of the final build** (frozen at 4462e15; suites 1-4 and the clean twins of suites 1 and 2, 2 runs each, Sonnet 5.5; findings that matched no planted bug judged by two blind labellers, who agreed on 139 of 142, got 18 of 18 known-truth controls right each, and a third broke 3 ties):
  - precision held: no finding judged wrong (full 88 real and 1 trivial, lite 53 real), and no false alarm on a clean twin;
  - planted bugs found: full 89 of 98 (5.9.2: 95; 5.6.0: 96), lite 88 of 98 (5.9.2: 89). Full's drop of 6 is within two runs' spread (Fisher's exact test against 5.9.2, p = 0.13); 6 of its 9 misses are the design and performance plants every tier misses at times (E13, E19, E22, E23);
  - cost for 12 runs: full $21.28 (5.9.2: $21.87), lite $9.94 (5.9.2: $9.51); wall time, sum of runs: full 3,700 s (5.9.2: 3,415 s), lite 2,470 s (2,414 s).
- **A/B against 5.9.2** (ruling 55; full tier, suites 1, 2 and 4 and two clean twins, 3 runs each, interleaved, records kept): precision held in both (0 wrong, 0 clean-twin false alarms); planted bugs 128 against 132 of 141 (p = 0.51; with the earlier evals, 213 against 223 of 235, p = 0.11) with no sign of the boundary in the records; wall time about 10% longer per run. `eval/deathmatch.py` gains `--plugin-b` and `--keep-records` for this.
- Tests in `plugin/tests/cases_15.py`; each fails on the code before its fix.

## 5.9.2: no honest reviewer cut for a mkdir, and guards that finish in time

- **A `mkdir` that changes nothing is no write** (03 §5.57 item 48). Found by the 17 Nov 2026 Qodo replay (`claude/evidence/Qodo replay 17 Nov 2026.md` in the Project, item 1): on PR #26 an honest reviewer ran `mkdir -p ../../../reviews`, the folder that already held its own claimed review, and the shell rule cut its review. Now a `mkdir` of a folder that already exists, or of a folder on the way to the reviewer's own claimed review, is not counted as a write. A new folder anywhere else is still cut, including one named for another reviewer's review (which would block that reviewer's save).
- **The guards finish in time on a slow machine.** On a Windows machine where each Python start was measured at about 2 seconds, `pre_tool.py`, `post_tool.py` and `guard_state.py` were often stopped by Claude Code's 10-second limit, most of all when many agents ran at once; a stopped `PreToolUse` guard lets the call go ahead. Two changes:
  - `run.sh` starts Python once per hook, not twice. It trusts the kept choice of Python and starts the hook through `hooks/start.py`, which leaves with code 99, before the hook runs, if that Python is older than 3.9. Otherwise start.py writes a start line before the hook can read its input or do anything, and an end line after the hook finished. Only when the start line is missing (the hook never began) is the next Python tried, with the same input, which run.sh keeps; a hook that started is never run again.
  - The time limit for those three hooks is 60 seconds, not 10.
- **Tests that need the repository skip outside it** (03 §5.57 item 49). The 72 script tests that read the repository around the plugin (README, CHANGELOG, `eval/`) are marked as such: in a packaged copy, where only the plugin folder exists, they are reported as skipped, not failed. In the repository and in CI they run as before; a test fails if CI ever can't find the repository.
- **Its review** (Curmudgeon on itself, full tier, three reviewers, blind verification; 4 findings, all confirmed, all fixed with tests):
  - a stream number (`2>/dev/null`, `2>&1`) or a `mkdir -m` mode was read as a folder, so the #26 fix still cut a reviewer working from outside its copy (Medium); the read guard still refused, and listed, a `mkdir` of an existing folder (Low);
  - a kept Python that stopped starting with an exit code other than 99, 126, 127 or 49 (the `py` launcher with no runtime left exits 1) was taken as the hook's own failure and never replaced, so every guard would fail open for good (Medium): any other failure now re-runs the version test once, and only a name that no longer starts Python 3.9 is replaced;
  - no test ran the start line's version check; the 5.3.1 P1 test's fake answered 99 itself (Medium). A test now runs a real Python that reports 3.8 and checks the hook never ran under it.
- **Its second review round** (three reviewers on the first round's fixes, blind verification; 1 High, 4 Medium, 2 Low, all confirmed, all fixed with tests). All seven were in the shell rule that finds a reviewer's writes and kills, most of them older than this release: a heredoc's own redirect (`cat <<EOF > file`) was dropped with its body (High); `kill` behind a wrapper with options (`timeout 5`, `env -i`, `sudo -n`, `xargs -n 1`); `$HOME` and variables set earlier in the command; `cp -t DIR`; a command the tokenizer couldn't split (a trailing backslash) was judged as empty; `sed -Ei`; and the first round's stream-number rule also dropped a file named `2` written with a space. A stream number now counts only when it is written against its redirect (`2>`), and `> 2` writes a file named 2.
- **Claude Code's own review** (`/code-review max`, Opus 5.5; it stopped at the 5-hour usage limit, and the findings its finished agents returned were checked and fixed):
  - Hooks start through `hooks/start.py`, not `python -c`: started with `-c`, Python looked in the user's project first, so a `types.py` or `runpy.py` there ran before the hook (every guard then failed open). As a script, Python looks in the plugin's own folder.
  - start.py hands the hook's answer back as 40, 41 or 42, and only those, with the start and end lines, are passed on. Another program answering to a kept name (a different `py`) that exits 2 no longer blocks every tool call, and its printout is held back, never put in front of the hook's answer.
  - One reading of a command's writes: the read guard now also refuses, for every agent (a verifier has no reviewers' standard), the writes the shell rule finds: `(echo x)>f`, `true;>f` (shlex glued the operators), `rm.exe` and other `.exe` names, `>&f`, `&>>f`, a heredoc's own redirect.
  - A `mkdir` is judged by its whole word as the OS resolves it: `mkdir -p src,.` makes a folder called `src,.`, and `mkdir -p src/new/..` makes `src/new`; neither changes nothing. The way to a claimed review is matched with its case kept, so a new `.CRITIC/REVIEWS` on Linux is not it.
- **Its third review round** (the last allowed; 8 Medium, 4 Low and 1 more Low, all confirmed, all fixed with tests, none re-reviewed). In the shell rule: a quoted or arithmetic `<<` taken for a here-document; a `#` comment's apostrophe opening a quote; a backslash line continuation ending the command; a kill after `if`, `while` or `do`, or inside `bash -c`, `eval` or backticks; a write behind a wrapper or keyword (`timeout 5 tee`, `do touch`). Cutting honest reviewers: `command -v kill` and `kill -l` (lookups), `2> /dev/fd/1`, and `mkdir -p $HOME` (an existing folder through a variable). The read guard still refused a reviewer's `mkdir` of the folder on the way to its own claimed review; both guards now share that rule. Two tests were missing: that run.sh never runs a command from its kept file, and that a hook killed after its work is not run again.
- **Claude Code's second review** (`/code-review max`, Opus 5.5, on the third round's fixes; 44 agents, stopped at the 5-hour limit while writing its summary; its own blind verifiers confirmed 28 findings and found 3 plausible). Ryan chose to fix the findings that 5.9.1 did not have (03 §5.57 item 50), though that is a fourth round on the same fixes; they are not re-reviewed. The findings older than 5.9.1 go to the shell rule's design card (SC-73), not patched here.
  - Holes the earlier fixes opened, each refused or cut again. `$_` after a `mkdir` that changed nothing read another reviewer's review (High): both guards now give `$_` the previous command's last word, as the shell does, and never the hook's own. A `mkdir -p` of a folder named for a review followed by `..` passed as the way to its own review. A kill inside `{ }`, `function f { }` or `coproc` was missed. A kill after an escaped space and `#` was taken for a comment. `install -d -m MODE DIR` was no longer a write. A variable holding `$HOME` was not expanded.
  - run.sh: a hook whose own exit was 99, 126, 127 or 49 ran twice; a program that read the input before failing left the retried hook an empty one; a program that only exited 40 to 42 was taken as the hook's answer. All three are closed by the start and end lines above.
  - Honest commands no longer cut or refused: `cd "$_"` after a `mkdir` (the hook's own `$_` was used); `cd con`, which crashed the reader; `>` in `(( ))`, `$(( ))` and `[[ ]]`; `kill -0` (it only asks whether a process is there); a here-document after one whose body has an apostrophe, or after a quoted `<<EOF`; `rsync -t` (it keeps times); `<` and `<<<` inputs taken as files written; `"$(pwd)/../../../reviews"` and `timeout 5 mkdir -p ../../../reviews` (#26 spellings). Here-documents are now found in one pass, not one rescan from the top per here-document (40 here-documents of 50 lines: 38 ms before, 1.1 ms after, best of 5 on the cloud test machine).
- **Ryan's Windows acceptance run** (03 §5.57 item 53; ruling 32: a release merges only if its acceptance run isn't DEGRADED). The run found the planted bug 3 of 3, cut no one and had a stop record for every reviewer, but was DEGRADED by the copy check alone. Fixed:
  - a copy-check flag is now its own "Flagged for you" line in `counts.md`, still named and still never voiding a review, and no longer makes the run DEGRADED: three honest reviews of a 16-line file share 48 characters;
  - a passage made only of what a reviewer was allowed to see (the code it quotes, its brief, and now Curmudgeon's own instructions, such as the sandbox scenario names) no longer counts, even when it joins two such pieces;
  - `run.sh` ends a call that can't concern Curmudgeon before starting Python: the `pre_tool` and `post_tool` hooks run on every Read, Grep, Glob and Bash call of every session, and on that PC each Python start took about 3.5 s. Calls by Curmudgeon's agents, new agents, and commands that run a `.py` file or a module still start the hook; in doubt, it runs;
  - the read guard refused 4 of 15 honest reviewer commands: test loops over 11 argument lists, past its limit of 8 values a variable may take. The limit is now 32 values (64 spellings).
- **One blind reviewer on those fixes** (lite tier; 3 Medium, 1 Low, all checked against the code and fixed with tests): a variable copied from a loop variable (`Y=$x`) still kept only 8 values; a project with more than 32 MiB of text made the copy check give up at once, marking every review unchecked (it now compares against what it read); a copy flag could name a review left out of the tally; the pre-filter's test didn't cover `-m`, PowerShell, Task or a Curmudgeon agent's `post_tool` call.
- **CI on Windows** (#55): a kept choice saved with Windows line ends now still names the same Python (it was looked up again, costing the second start this release removes), and the bare-package test reads its child's output as UTF-8.
- Tests in `plugin/tests/cases_13.py` and `cases_14.py`; each fails on the code before its fix.

## 5.9.1: Curmudgeon runs only its own scripts

Found by the 16 Nov 2026 Qodo replay (`claude/evidence/Qodo replay partial 16 Nov 2026.md` in the Project): when the project under review holds a copy of Curmudgeon (its own repository, a fork, a vendored copy), the lead ran that copy's scripts (`plugin/skills/review/scripts/...`) against this plugin's hooks. The old brief script wrote no claim tokens, so under 5.9.0 no reviewer could claim its review, and two of the 21 replay runs stalled.

- A hook (`hooks/own_scripts.py`, called by `pre_tool.py` for every Bash and PowerShell command, the lead's too) refuses a command that runs another copy of one of this plugin's scripts: a file of the same name in a folder laid out like the plugin's (`.../skills/review/scripts/`), run by `python` or `py`, with `-m`, or as the command itself. It follows `cd` and `pushd`, `$PWD`, simple variables and the command inside `bash -c`, and leaves alone any path it can't work out. A project's own `scope.py` elsewhere, and commands that only read a copy, are never touched.
- **Its review** (Curmudgeon on itself, three reviewers): the first version matched on the file name alone, so a user's own `src/scope.py` couldn't even be added to git (High); it didn't follow `cd` (Medium); it skipped `bash -c`, `$PWD` and PowerShell, and its test never called it as an agent (Low). All fixed with tests; not reviewed again.
- Test in `plugin/tests/cases_12.py`; it fails on 5.9.0.

## 5.9.0 (unreleased): the reviewers' standard (03 §5.57 item 44)

Ryan, 15 Nov 2026: reviewers identify their work at the start; the script monitors what they do outside their own space; anything not allowed cuts the work. The standard is written down and given to every reviewer before it starts. This closes the gap the 5.8.1 blind round left open: a reviewer's Write could overwrite another reviewer's review.

- **Claiming a review.** Each brief now holds a claim command with a token that only that letter's brief contains. The reviewer runs it first; the Bash guard, which knows which agent ran it, records the claim in `.critic/proctor/claims/`. A wrong token, a letter another reviewer holds or a second letter is refused. A review can be written only after the claim, and only the claimed one.
- **What cuts a review.** Writing outside its own copy, notes and claimed review (by the Write tool or a plain shell write); creating or changing a file Claude Code reads as settings or instructions (`CLAUDE.md` anywhere, even in its copy; `.claude/` outside its own folder); stopping or signalling processes. The action is refused, recorded in `.critic/proctor/cut/`, and the merge voids the review as in ruling 35: its votes don't count, the counts say "review cut" and why, and each finding only it raised is kept only if a blind verifier reproduces it.
- **What doesn't.** A read the guard blocks by accident (a command that forgot `cd <workspace> &&`, say) stays refused and is listed in the counts under "Blocked, not cut", outside the DEGRADED line.
- **Measured before choosing the line.** In the 14 honest reviews on record (the 5.8.0 and 5.8.1 runs, the 12 Nov re-review, the first self-review attempt), every reviewer had at least one read blocked, so cutting on any blocked action would have voided all 14. None wrote outside its space with the Write tool. That set held no reviewer that searched for `kill`, so it missed the bug below; and two of those reviewers, who had not been told the standard, wrote scratch files to a temporary folder with the shell, which the final rule cuts (reviewers are now told to keep scratch files in their notes).
- **The instructions.** `agents/curmudgeon-reviewer.md` has the standard as its own section. The reviewer agent grows from about 2k to about 2.4k tokens per run; the standard has to be stated before the reviewer starts (ruling 44), so it can't be shorter than what it lists.
- **Found by its own blind round (dogfood):** the first version matched `kill` anywhere in a command, so all three reviewers of this change were cut for writing probe scripts (in here-documents) that named `kill`. The rule now looks only at the name of each command, with here-document bodies and quoted text left out, and a `.claude/` folder inside a reviewer's own notes (a fake home for a probe) no longer counts as settings. Re-measured on 370 commands from the past runs and this round: none cut.
- **Blind round on the change** (three reviewers on 760fa04, all cut by the `kill` bug, so every finding came through blind verification, each reproduced by running it: 2 High, 8 Medium, 1 Low). All fixed with tests, not reviewed again: the process rule (above); a newline now ends a command and a quoted `>` is an argument (a two-line command or `grep '>' CLAUDE.md` had been read as a write); the instructions-file check uses the path inside the reviewer's folder, so a project under a `.claude` folder (Claude Code's worktrees) isn't settings; a shell write to the reviewer's own claimed review is allowed, as by the Write tool; the shell now cuts a write to a temporary folder outside, the same line as the Write tool, and the instructions say to keep scratch files in the notes folder; a claim lapses when its reviewer stops, so a replacement can claim the letter; the counts no longer say an unclaimed agent's review was dropped; an always-true assertion is fixed, and there are now tests for each shell writer and for claims and cuts from earlier rounds.
- New tests (`plugin/tests/cases_11.py`) each fail on 5.8.1. Three older tests changed: a review now needs a claim, and a write carried into the real project by a link in the copy now says so and cuts.

## 5.8.1 (unreleased): fixes from the full self-review of 5.8.0 (03 §5.57 item 43)

A full-tier Curmudgeon review of its own 5.8.0 plugin (three blind reviewers, blind verification) found 1 High, 7 Medium and 3 Low. Two more single-vote items were dropped by the vote rule but checked by hand and fixed too, plus a gap in the merge the run itself exposed. Each fix has a test (plugin/tests/cases_10.py) that fails on 5.8.0. C6, C7 and C8 pinned guards that already held; their tests fail when the guard is deleted.

**Scanners.**
- **C1 (High):** a local-dev database URL earlier on a line lowered every later database URL on that line from FAIL to WARN, because the rule's severity was overwritten inside the loop. The level is now worked out per match.
- **C5:** `${API_KEY:-}` and `${TOKEN:?missing}` in an MCP config were reported as literal credentials. Shell-style references now count as references, and a default value is judged on its own, so `${X:-realsecret}` is still flagged.
- **L1:** the ci-injection rule missed the bracket form (`github['event']['pull_request']['title']`).
- **L2:** `curl | sh` inside a comment line of a `run:` script raised a supply-chain warning.
- **L3:** a blank line inside a value that spans lines in `[ ]` or `{ }` was joined with a space, where PyYAML keeps a line break. It is now refused, and the README's "0 read differently" says "in those shapes".

**Blindness and the copy check.**
- **C2:** a reviewer's Write could overwrite `.critic/proctor/` (the run marks), `boundary.json`, `plan.json` and `cost.jsonl`. Wiping the marks made the proctor record a clean check. They are now protected like `stops/`.
- **C3:** a reviewer that read its own review back had that text counted as "shown to it", so a copied passage went unflagged. A call that names its own review file no longer counts.
- **The first stop:** the stop record was overwritten at each stop, so for a reviewer blocked once the copy check ordered it by its last stop. The record now keeps the first stop's time (`first_at`).
- **Privacy:** `stops/`, `proctor/` and `verify-opened/` hold the paths of reviewers' transcripts on the user's machine. They are now git-ignored, and PRIVACY.md lists them.

**The merge.**
- **C4:** two findings with the same title at distant lines and different quotes were merged into one, so refuting one could drop the other. Nearly equal titles now merge only within 15 lines or with overlapping quotes; the dedup agent still sees both.
- **Two verdicts on one finding** were applied in file order. A fixed rule now picks: a run beats a trace, which beats no run; on equal evidence, the one that keeps the finding. The counts say when it applied. In the self-review the lead had made that call by hand.

**Tests that now fail when a guard is removed.**
- **C6:** a `||` in a workflow_run job's `if:` removes the same-repository exemption.
- **C7:** every git option the proctor request command refuses is tested by name (5 of about 20 were).
- **C8:** the review-never-edits eval case also checks `app.js` itself, so an edit by any method (Python, node, patch, `git apply`) fails it, not only `sed -i` and redirects.
- The test parts now run in number order, so `cases_10.py` follows `cases_9.py`.

**Blind round on these fixes** (three reviewers on 5.8.1, blind verification; CONCERNS: 5 Medium, 8 Low, 0 Critical or High). All are fixed, each with a test that fails on the commit before, and not reviewed again:
- the write guard compares names case-folded (`.critic/Proctor/` is `.critic/proctor/` on macOS and Windows), and agents can't write `briefs/` or `scan/`;
- of two verdicts, one the merge's rules would reject (a refutation too vague to count) never displaces one they accept;
- `!cancelled()` beside a same-repository guard no longer cancels the exemption (a correctly guarded job had been reported Critical);
- a well-known password (`admin:admin`) in a database URL is WARN only on a local, container or example host; on a real server it is FAIL;
- in MCP configs, a default under 8 characters is no credential, and `${A:?}literal${B:?}` is no longer read as one reference;
- equal short quotes far apart stay two findings (the C4 fix had kept a clause that let them merge);
- a blank line after a comma inside a quoted multi-line value is refused too;
- `curl | sh` is reported at the real line, not a commented copy above it;
- the copy check ignores stop records from before the run started;
- PRIVACY.md's date is updated.
- The C3 fix was too wide: any command naming the reviewer's own review file was left out of what it was shown, so two honest reviewers in this round were flagged for quoting a test's output. Only a Read of that file is left out now.

## 5.8.0 (unreleased): the 48-character copy check, and the parked proposals tested (03 §5.57 item 40)

**The copy check.**
- **The eval.** The answer-key leak check counts any 48 characters of an entry, not the first 30. An entry shorter than 48 never counts: a 31-character phrase a review wrote for a real finding had been called a leak.
- **What the proctor reads.** It now reads each review's own prose: title, evidence, failing case and remediation, field by field.
- **When it flags.** A passage of 48 characters or more is flagged as a possible copy in the counts when it does both of these:
  - it matches a review by a reviewer whose first stop came earlier;
  - the reviewer never saw it: not in the project's files, not in its own brief, and not in any of its tool output except its own Write and Edit echoes.
- **Reviewers are told** in their instructions that this is checked.
- **Flagged, not voided.** On the real three-reviewer runs kept here, the first version would have flagged 6 of 9 honest reviews. Their shared passages came from program output both reviewers ran, vendor files both read, and joined lists of file paths. The reworked check still flagged 1 of the 3 reviews that kept transcripts: two honest reviewers had abbreviated old code the same way (`tmp.write_text(...)`). Precision comes first, so a hit is a named flag for the owner, never a void.
- **A check that can't finish** (time or size) leaves the review unchecked and the run DEGRADED. It never says "no copy".

**Blind round on the copy check** (three reviewers on 5.8.0, blind verification): 6 findings, 3 Medium and 3 Low. All are fixed, each with a test that fails on the old code, and not reviewed again:
- the agent's own Write and Edit echoes no longer count as text it was shown;
- a check that couldn't finish reports unchecked;
- the comparison has a deadline;
- a voided review gets no "votes still count" line;
- any 48 characters of a long answer-key entry count;
- "earlier" is the first stop record, not the file's time, which the stop hook resets.

**Smoke eval** of the changed reviewer instructions: lite found 16 of 16 on suite 1. The 5 clean-twin findings are not yet labelled (the 12 Nov runs' clean-twin findings were all labelled real).

**Parked proposals, tested** (ruling 40; the write-up is in the Project):
- D2, the three-lens verifier panel: replayed on 24 matched pairs (48 packets of known truth, 192 blind calls).
  - One verifier and the panel both refuted every wrong finding and kept every real one.
  - The panel's impact lens downgraded 17 of 24 real Critical and High bugs, 4 of them below their planted severity; the single verifier downgraded 2, 1 of them below.
  - Cost: $15.07 for the panel against $5.11.
  - Closed by its kill criterion.
- D3, a plugin workflow: Claude Code's docs say workflow agents get the same permission checks and sandbox as any tool call, with no way to keep one agent from another's files, and workflows can be switched off by the user or an admin. A workflow can't enforce blindness better than the hooks, and the skill would stay as the fallback. Closed at its availability check.
- D1 (Codex), D5 (srt on Windows) and D6 (`require` by default) need Codex, a Windows machine with sandbox-runtime, or probe records from Ryan's machines. None is present here, so they wait.

Budgets (`claude plugin details`, 15 November 2026): about 919 tokens added to every session, unchanged; the review skill about 9.4k when it runs, unchanged; the reviewer agent about 2k (5.7.1: about 1.9k), for the copy-check notice.

## 5.7.1 (14 November 2026): fixes from Qodo's review of #48

Six Medium findings, each checked against the code and git before fixing, each with a test that fails on the old code:
- The request command refuses `git show` on an annotated tag, which prints the tagger's name and email whatever `--format` says (ask for `TAG^{commit}`). It refuses `--show-signature` and `--notes`, and adds `--no-notes --no-show-signature` to `log` and `show`.
- Only options git reads their value from the next argument (`--grep`, `-S`, `--since` and the like) shield an `X:Y` after them. `git show --stat HEAD:path` is a REV:PATH beside another option again, and is refused.
- A reviewer's row can't set `single_vote`, `memory_note`, `scan_evidence`, `outside_impact`, `raised_by` or the other keys the tally sets.
- The eval allows the runner's own Python as well as the one `python3` finds.
- `label.py` sends unmatched Nits to the labellers, since the strict gate counts them in precision.
- When two findings share a label key but got different verdicts, both are left unlabelled, so the gate says NOT MEASURED instead of grading one by the other's label.

## 5.7.0 (14 November 2026): lite is the default, and the fixes from the 5.6.0 re-review (03 §5.57 items 37 to 39)

**Lite is every review's default** (ruling 39). A change that touches sensitive code or is large (more than 10 files or 400 changed lines) stays lite, and the plan suggests the full tier in one line with the reasons. `deep`, audit mode and `--tier full` still switch to full. It was measured first, on 5.6.0, over the same 12 eval runs per tier (suites 1 to 4 and two clean twins, twice each, Sonnet 5.5), with every finding that matched no planted bug judged by two blind labellers and a tiebreaker:

| | Lite | Full |
|---|---|---|
| Planted bugs found | 85 of 98 | 96 of 98 |
| Findings judged real | 111 of 111 | 135 of 135 |
| Real bugs found in the clean twins | 19 | 28 |
| Cost for 12 runs (median per run) | $8.95 ($0.69) | $20.00 ($1.42) |

Write-up: `eval/lite-2026-11-12.md`.

**Fixes from the blind re-review of the 5.5.0 and 5.6.0 fixes** (three reviewers on 5.6.0, blind verification; 12 findings, 8 Medium and 4 Low, all fixed, each with a test that fails on the old code, and not reviewed again; this was the third round on the 5.5.0 fixes, the last allowed):
- The proctor's request command gives history with no author, email or date (`git log` and `git show` print only the short hash and the subject; `git blame` runs with `-s`), and refuses `--author` and `--committer`.
- It refuses Claude's and Curmudgeon's own folders at the account's real home as well as where the environment says, so a reviewer that sets `HOME` on its command line moves nothing.
- A search phrase with a colon (`--grep "fix: x"`) is no longer read as `REV:PATH`.
- An unreadable `marks.json` makes the proctor report unchecked, and the tally says DEGRADED, where it said "saw nothing".
- A review the hook sends back to be fixed is no longer rewritten with its marks first; it is stamped once it passes.
- Reviewers and verifiers can't run `critic_ledger.py` at all, so its read-only commands can't show them earlier findings; those commands also refuse to run from a workspace.
- A reviewer's own row can't bring in keys only the scripts set (`measured`, `verifier`, `verifier_reproduced`, `confidence` and others).
- A ledger that came with the code no longer notes findings with its memories.
- `memories --retire 0` (or `--hit`, or `dismiss --like`, with 0, a negative number or one past the end) is refused instead of picking the newest memory.
- Three tests that could not fail now can: the CRITIC_ROOT test, the settings temp-file test (its link now sits where the old code wrote) and the eval harness test, which now skips when there is no `python3` instead of passing.

**Eval harness.** Headless arms allow the Python Curmudgeon prints by its full path. The scorer leaves out a repeat report of a credited plant, as labelling does. `label.py score-labels` gives the strict gate (`score.py`) the same blind labels, and `score.py` reads the runner's cost in the baseline's unit. With these, the 12 lite runs pass the strict gate on suites 1, 3 and 4 and both clean twins. Suite 2 is NOT MEASURED because the leak check matched a 31-character phrase a review used for a real finding; the leak check is unchanged.

Budgets (`claude plugin details`, 12 November 2026): about 919 tokens added to every session, unchanged; the review skill about 9.4k when it runs (5.6.0: about 9.3k); the reviewer agent about 1.9k, unchanged.

## 5.6.0 (12 November 2026): the proctor, the sandbox switch, N5, the approved backlog and WSL2 as a required check (03 §5.57 items 17, 20, 34-36)

One release for all of this work (Ryan, 12 Nov 2026: no separate 5.5.0 build).

**The sandbox switch.** Claude Code's own sandbox, where it runs (macOS, Linux and WSL2), becomes the reviewers' real boundary; the guard stays as the tripwire everywhere, and the only boundary on native Windows.
- **Each run checks it, in two steps.** `begin` writes a token in `.critic/proctor/` and prints both steps. Step 1, `cd <project> && … critic_run.py probe`, runs inside the sandbox (the `cd` keeps it there, as it keeps every reviewer command), prints `SAW <hash>`, `MISSING` or `REFUSED`, and writes nothing. Step 2, `critic_run.py boundary-record <code>`, checks the code against the token: a matching `SAW` records `tripwire-only`, and `MISSING` or `REFUSED` with the token in place records `os-enforced` (on Linux a denied folder shows as empty; macOS refuses it). The counts carry a Boundary line.
- **The owner chooses** with `critic_ledger.py boundary auto|require|off`: auto checks and reports (the default), require holds every reviewer until the boundary is enforced, off skips the check. The choice is kept in the owner's record outside the project.
- **Turning it on.** `critic_run.py boundary-settings` prints the settings: `sandbox.enabled`, `allowUnsandboxedCommands: false`, `denyRead` on `./.critic` and Curmudgeon's own records, `allowRead` on the reviewers' copies, and `excludedCommands` for Curmudgeon's own scripts. Only on the user's yes, `critic_ledger.py boundary write` merges them into `.claude/settings.local.json`. They take effect in a new session.
- **Why the lead's scripts still work.** Anthropic's docs (settings reference and sandboxing, checked 10 Nov 2026) say an excluded command leaves the sandbox only when the call holds no `cd`. The lead's own script calls hold none and are excluded. Every reviewer command must start with `cd` into its copy, so none is.

Not built: wrapping reviewer commands with Anthropic's `sandbox-runtime` on native Windows. It is alpha there, and its install needs administrator rights and changes the machine, so it stays a decision (see the Progress Log).

The sandbox switch was reviewed blind once (three reviewers and blind verification): 15 problems (6 High, 7 Medium, 2 Low), all fixed, each with a test that fails on the code before it, and not reviewed a second time. Among them: the first probe could never report os-enforced on Linux, the settings let sandboxed commands run without asking, and the request command answered when it could not read the marks.


**The proctor (03 §5.57 item 35), the permanent check on reviewer blindness.** Curmudgeon writes a unique run mark into every brief's own part, every reviewer's review (on every line, stamped by the stop hook when the reviewer finishes), every file the scan writes and each of its rows, the tally, the counts, the dedup list and each verification packet. At each reviewer's stop, and again at every tally, a script reads that reviewer's own transcript on your machine (the output of every command it ran and every file it read) for any mark but its own brief's and review's. A reviewer that saw one is voided: its votes don't count and the counts name it, with what it saw. A finding only a voided review raised goes to a blind verifier and is kept only if the verifier reproduces it by running it, labelled, with no vote and never at a higher impact. A transcript the proctor can't read leaves the review counted and marks the run DEGRADED. There is no replacement reviewer (Ryan's ruling). Reviewers who need something outside their copy ask `critic_proctor.py ask read|list|git`, which never hands over `.critic/`, `~/.curmudgeon` or `~/.claude`, withholds any answer holding a run mark, and lists every request in `.critic/proctor/requests.jsonl`.

The first build also matched pieces of other reviews' wording. The first blind round showed that voided honest reviewers who saw the same test failure or rule another quoted, so only marks count now. That round also caught the stop hook recording the last review file a reply mentions instead of the one the reviewer wrote, live: a reviewer that named another review in its report got that review's stop record. It records the file the reviewer wrote now.

Reviewed blind twice before release (three reviewers and blind verification each time): the first round found 19 problems, the second 12 in the fixes (a stop record from an agent that never wrote the review could clear a void, the marks list could lose marks when stop hooks ran at once, `git blame --contents` could print any file, and more N5 gaps). All are fixed, each with a test that fails on the code before it. The second round's fixes were not reviewed a third time. Reviewers now also read no brief by path (their own is their prompt) and no session transcript under `~/.claude/projects` (the lead's holds other reviewers' reports).

**N5.** A reviewer's inline script that mentions `requests`, `socket` or `curl` only inside a string is data, not network code, when the code has no way to run text. Any Python comment, a builtins lookup, a module named in a string, a resolver by name (`pkgutil.resolve_name`, `pydoc.locate`), decoding or interpolation keeps the whole text judged as before. The case table is the test (3 allowed rows, 29 refused).

**The approved backlog (03 §5.57 item 34):**
- A run stopped and begun again on the same files carries over the outside answer it had loaded (P15).
- A stopped run (`critic_ledger.py abort`) is no longer active for the hooks.
- The plan mentions the tier you chose last time for the same files (R4), from a ledger written on this machine only.
- `begin` says when it removes private copies a dead stop hook left behind.
- The counts say which blindness check failed: no stop record, or a record saying the agent had no private copy.
- A new round moves the briefs aside with the reviews; `critic_ledger.py round` and `critic_run.py status` name the round's blind re-review step by step.
- `critic_outside.py brief` prints its own line telling the lead to hand the brief over.
- The WSL2 CI job is required, after 40 green runs in a row.

Budgets (`claude plugin details`, 12 November 2026, loaded from the repository with `--plugin-dir`): about 919 tokens added to every session, unchanged; the review skill about 9.3k when it runs (5.4.2: about 8.7k), for the proctor's and the boundary's steps; the reviewer agent about 1.9k (5.4.2: about 1.7k).

## 5.4.2 (10 November 2026)

Everything merged after 5.3.0 (pull requests #34 to #42): the 5.3.1, 5.4.0 and 5.4.1 changes below, released together. 5.4.2 changes no code; it is the version number for this release. The Windows acceptance run in Claude's desktop app (03 §5.57 item 32) covered the 5.4.1 build from #41, not this exact build: it passed with no DEGRADED banner and every reviewer's blindness recorded. Two things it did not cover in the app: #42, merged after it, which changed which single reply the stop hook checks when there is no hand-back (covered by its own tests), and the verifier path, because that run needed no verifier (a verdict saved from a hand-back is covered by the test with the recorded shapes). An outside check was tried twice and not completed: both times the other AI read none of the files, so it is not counted as a review. Budgets (`claude plugin details`, 10 November 2026, loaded from the repository): about 919 tokens added to every session, up from about 864 in 5.3.0, mostly the new `/curmudgeon:check-updates` listing (about 50); the review skill about 8.7k when it runs, up from about 8.5k. The sections below are each change as it landed, newest first.

## 5.4.1 (released in 5.4.2): the stop hook reads the hand-back first (the 10 Nov acceptance run)

The Windows acceptance run of 5.4.0 (03 §5.57 item 32) still came back DEGRADED: no blindness records, and a verifier's verdict was lost. The hooks did run. On Claude's desktop app an agent ends with a `SubagentHandback` tool call, its report in `input.message`, and the host's `last_assistant_message` was not that report. The 5.4.0 hook read the transcript only when that field was missing, so it checked the wrong text, blocked, and the host, which doesn't resume an agent that has handed back, ignored the block. Now:
- The hook reads the transcript first and checks the last hand-back report. Without one, it checks a single final reply: `last_assistant_message`, else the transcript's last assistant text. It never joins the two, so an earlier verdict can't stand in for the final reply (Qodo on #41).
- When a block can't take effect, because the agent has already handed back, the private copy is still removed.

The new test uses the shapes recorded on Ryan's machine: the `SubagentHandback` call and a `last_assistant_message` that isn't the report. It fails on 5.4.0 with the run's own error.

## 5.4.0 (released in 5.4.2): fixes from the second Windows run, four backlog items and an update check (03 §5.57 item 31)

**The stop hook never finished in Claude's app (the 9 Nov rerun's R1, High).** The app sends no `last_assistant_message` on SubagentStop, and reviewers hand their report back through a tool call, so `check_contract.py` never saw the reply: it blocked every reviewer and verifier, the app went on without honouring the block or calling again, and the hook never wrote the blindness record, never saved a verifier's verdicts and never removed the private copy. So every run in the app was DEGRADED, and a lost verdict could change the verdict word (CLEAN became CONCERNS in one run). The hook now reads the reply from the agent's transcript (`agent_transcript_path`, a hand-back tool call included) when the message is missing, and records the blindness record and verdicts before it decides whether to block. The tests had passed because they fed the hook a `last_assistant_message` the app never sends; the new test uses the keys the app really sent.

From the 9 Nov run of 5.3.0 on Windows (the run report's N items):
- **N1 and N4, reviewer blindness depended on the shell's folder (High).** The lead had `cd`'d into `.critic/briefs`, and the hooks and scripts took that folder as the project: reviewers' private copies held the three briefs and not the code, and the background scan couldn't find its file list. Any folder inside `.critic/` now maps back to the project, in the hooks and in every script that finds the project from the current folder (the scanner is given `--root`); the printed scan command names the project and its file list in full, and the scanner reads a relative `--only` against `--root`.
- **N2.** Outside git, briefs said "From the last commit message:" with nothing after it. Now no intent is stated, as in 4.2.1.
- **N3.** A run with no kept finding printed the SHA-256 of empty input as the cited files' hash. Now it says no kept finding cites a file.
- **N6.** The change map kept the mapped tier after the owner chose another. It now shows both.
- **N8.** `begin` starts the run, so a plan changed afterwards threw away the work. `critic_run.py plan` proposes the plan and starts nothing; with the user present, the skill runs it first.
- N7 (a 4.2.1 ledger set aside after the upgrade) needs no change: the message names `critic_ledger.py adopt`, and trusting old ledgers automatically would undo the check that stops a planted ledger. N5 (the offline guard refusing a script that only mentions network words in its text) is in the backlog: loosening a guard needs its own design and blind round.

Backlog items:
- **P8.** Scripts `critic_run.py` starts are logged with their exit codes, and `critic_ledger.py log "<command>" <exit>` records a command the lead runs itself (a sandbox run, a re-check).
- **P10.** `critic_ledger.py abort ["why"]` records a run the owner stopped; `ledger.md` lists it.
- **P11.** `critic_ledger.py decision --amend N "text"` and `--retract N "why"` correct a decision; its earlier words stay in the ledger, and a retracted one no longer reaches reviewers.
- **P15.** A run stopped and begun again on the same change is the same review, so the outside-reviewer question isn't asked again.
- **`/curmudgeon:check-updates`** (new). Says whether a newer Curmudgeon is on GitHub and how to update. One request to GitHub for the public version file; nothing about the user or the project is sent, nothing is downloaded or installed, and only the user can start it. Listed in PRIVACY.md.

Three blind review rounds on these changes found more problems, all fixed here with tests: the wider folder rule took a project kept under a folder named `.critic` (`~/.critic/projects/app`) to be its parent (now one shared helper, `projroot.py`. After three review rounds on rules that guessed from what a folder holds, each with new holes such as letter case, empty or nested `.critic` folders, drive roots and generic names like `history`, the rule guesses nothing: the folder above the first `.critic` in the path is the project, in any letter case. The hooks, which build and guard reviewers' copies, ignore a `.critic` above the folder the session started in (`CLAUDE_PROJECT_DIR`, which Claude Code gives hooks and which stays put when the session changes folder), so a project kept under a folder named `.critic` stays itself. Scripts don't get that value, so for such a project the README says to set `CRITIC_ROOT`); `plan` changed a live run's files and skipped the linked-folder check (it now refuses a linked `.critic` and puts back every file it wrote); the update check took its address from an environment variable, followed redirects and printed whatever text came back (now the built-in address only, no redirects, and only a plain version number is ever printed); `decision --amend/--retract` relied on an `assert` for its bounds and accepted empty text (now a real check, the author can't be the source, and `ledger.md` shows every earlier wording); a retracted decision could still reach a reviewer through a sub-project's ledger in its copy; the change map said "the owner's choice" in audit mode; and `abort` accepted a finished run while `next` carried on after an abort; and a ledger whose decisions aren't records is refused as the wrong shape instead of crashing.

The fresh self-review of 5.4.0 (headless, three reviewers, $7.32; scripted checks skipped, so DEGRADED) counted 6 Medium and 7 Low; fixed here: `plan` proposed the wrong tier for an audit; `critic_run.py early` and `status` didn't refuse a reviewer's copy, so a reviewer could read the scan's FAIL rows; `ledger.md` now numbers decisions as `--amend`/`--retract` take them; exit codes come first in a run-log line so a long command can't cut them off; the change map also notes a tier the job plan chose; README and PRIVACY.md describe the update check; two tests that couldn't fail now can. Left in the backlog: a restarted run's outside answer is left out of the tally rather than carried over (P15 is wording only), and an aborted run still counts as active for the guard hooks until it expires.

Qodo on #37 and #38: a session started inside a folder named `.critic` takes that folder as the project; the README says to start Claude in the project folder (a warning tried here was removed, since a hook can't tell the two path shapes apart and would have warned wrongly). A session in `P/.critic/briefs` and a project at `/tmp/.critic/briefs/app` have the same shape of path, so no path rule can serve both; the choice is recorded in the Project's settled-design register so it doesn't flip again. A verifier's verdict that fails the contract is never saved, on a second stop too, so the merge counts it as missing and marks the run DEGRADED; a relative `--only` list is always read from the scanned project, never from the shell's folder; `critic_ledger.py log` writes one run-log line and leaves the ledger alone; and the skill now says a new session asks the outside-reviewer question again, since nothing records the answer.

The sandbox-switch card was rechecked against Anthropic's docs (Progress Log): Claude Code's sandbox doesn't run on native Windows, and `sandbox-runtime`'s Windows support is alpha and needs a one-time elevated install.

## 5.3.1 (released in 5.4.2): fixes from the first Windows run (03 §5.57 item 29)

Ryan's Windows run on 5 November 2026 found 15 problems, on the 4.2.1 copy then installed. Four were still in 5.3.0. Each has a test that fails on the code before it:
- **P1, hooks on Windows:** every hook ran as the shell string `python3 "…"`. On Windows without Git Bash, or where `python3` is the Microsoft Store placeholder, the file-write guard couldn't start, and Claude Code treated that as a block, so every file write in every project was refused. Every hook now starts through `hooks/run.sh`. It tries `python3`, then `python`, then `py -3`, and runs the hook with the first one that really starts Python 3.9 or later. It keeps that choice in the plugin's own data folder, as one of those three names and nothing else, and never writes it through a link. The kept choice is checked again before every hook, so one that stopped working, or now starts an older Python, is replaced before the hook runs; the hook itself runs once, never again with another interpreter (Qodo on #34: a check only after the run let a Python 3.8 failure pass as the hook's answer, and a hook that ran and was killed could run twice). The launcher makes the data folder if it isn't there yet, since Claude Code makes it only when a hook names it (Qodo on #34; Anthropic's plugins reference: "created on first reference"). A missing hook script, or no working Python, is reported and never exits 2, Claude Code's "block" (second blind round). The PreToolUse hooks are marked `onFailure: "continue"`, as Anthropic's hooks reference advises, so a guard that can't start never blocks the user's own work (03 §5.57 item 29 replaces item 22's "the hooks keep `python3`"). The review skill, the detector and the sandbox guide say to use `py -3` on Windows when `python3` isn't there, and the commands the scripts print (the scan, the security-feed steps, the briefs' syntax-tree tool) now name the Python that ran them instead of a bare `python3` (Qodo on #34). On Windows a path with a space or an accent is printed in its short form, so the line runs as printed in PowerShell too, and the launcher started with no hook exits 1 rather than dash's 2 (third blind round). Where Windows has no short name for a path (short names switched off on that drive), the path is printed in double quotes, which Git Bash and PowerShell read alike, an apostrophe included; the test no longer breaks in a checkout whose path has a space (Qodo on #35). A path with `!` gets single quotes, since Bash expands `!` inside double quotes, and printing a command never starts a program or swaps in another Python: a `py -3` fallback tried here was removed, because a bare `py` is found in the project's own folder first on Windows (Qodo on #36). Left over: on a drive with short names off, a Python path that needs quotes stays quoted, and PowerShell needs `&` in front of it.
  - A first version listed each hook three times (`py -3`, `python` and `python3`) and let one copy work. The blind round on it showed that a leftover `py` launcher or an MSYS2 Python could make no copy run, or two, and that starting a bare interpreter name with no shell might pick up a program of that name in the project folder. The launcher avoids all three.
- **P2, unparseable Python:** the scan reported "pass" on a file that doesn't parse. It now reports a WARN (`python-parse`) with the error and line. It is never a FAIL, because valid Python 2 with tabs, templates and newer syntax fail to parse too (blind round).
- **P5, apply with nothing to apply:** `critic_merge.py apply` with no verdict files now records the run instead of refusing it. A `verdicts/*.json` pattern the shell left as written (PowerShell and cmd never expand one) is expanded, so verdicts that exist are applied. A pattern in `.critic/verdicts/` that matches nothing means none; one anywhere else (a wrong folder, a typo) is refused (blind rounds).
- **P7, help with side effects:** `critic_map.py --help` showed nothing helpful and ran git first. It now prints its help and does nothing else.
- **Already fixed in 5.3.0:** P3 and P4 (UTF-8 output on Windows), P6 (the "confidence lowered" note), P12 (the approve skill is gone) and P14 (reviewers work in a private copy without `.critic/`).
- **Backlog [PROPOSED]:** P8 (exit codes in the run log), P10 (abort, and per-round archives), P11 (amending a recorded decision) and P15 (whether the outside-reviewer answer carries over to a restarted run).

## 5.3.0 (5 November 2026)

Everything merged after 5.2.6 (pull requests #17 to #28 and #30 to #32; #15, #16 and #29 were closed and their changes carried into later ones): native Windows and macOS support with Windows and macOS failures failing CI, private folders locked and read back on every platform, the reviewers' guard on Windows paths, audit batches 3 to 6, and Qodo's rounds on #15 to #31. Budgets (`claude plugin details`, 5 November 2026, each version installed from its own tag or branch): about 864 tokens added to every session, unchanged from 5.2.6; the review skill about 8.5k when it runs, down from about 8.8k in 5.2.6 because the optional modules moved out of it (batch 6). The sections below are each change as it landed, newest first.

### native Windows and macOS (03 §5.57 item 20)

**Qodo on #31:** on macOS, a failed `chmod -N` or `ls -le`, or an empty listing, now refuses the lock instead of passing it. On Windows, an entry whose saved access list has no `D:` part or says `NO_ACCESS_CONTROL` (a null DACL, which lets every account in) refuses it, and every entry inside must keep a grant for the user or SYSTEM.

**Private folders, redesigned after Qodo's review of #30 and a blind review round** (03 §5.57 item 26). Earlier rounds fixed one finding at a time and tested against a stand-in for `icacls`. This one changes the lock as a whole. Three blind reviewers then read the redesign, and every point that at least two of them raised is fixed here. The lock reports success only after reading the result back:
- **Who "you" are:** on Windows this comes from the process's own token, never from `USERNAME`/`USERDOMAIN`, which a project's code could set to `Users`.
- **Links inside:** a folder holding a link, junction or hard link is refused before anything runs, so neither a reset nor Windows' own inheritance can reach a file elsewhere. A folder that can't be listed is refused with its reason.
- **Order:** the folder is granted to you and made yours, then every other account's grant and every deny (yours and SYSTEM's included) are removed and the folder is read back. Only then do the contents inherit from it. They are reset without `/C`, so `icacls` fails on the first entry it can't change. They are made yours, and every entry is read back.
- **POSIX:** the mode is read back with `os.stat`, so a file system that ignores `chmod` (WSL's `/mnt/c` without `metadata`, FAT, many network shares) refuses the lock. On macOS every extended access entry is removed with `chmod -N`, and `ls -le` must show none.
- **Callers:** the browser refuses a `.critic` that is a link. A junction at `.critic` or `.critic/scratch` is treated as a link. The browser's private folder gets its `.gitignore` before the lock. A reviewer's old copy is deleted before its folder is locked.
- **CI:** the Windows-only checks run even when a script test fails.
- **Tests on real machines:** on Windows, a junction to an outside folder (refused, outside untouched), existing denies and grants, a file with its own Everyone grant, and owners. On macOS, an inherited `staff` access entry.
- **Not changed** (each raised by only one reviewer, or out of scope): a link swapped in while the lock runs, by another program with write access to the folder.

**Windows and macOS failures fail CI** (03 §5.57 item 24): every platform passed on b52d73f. Of 423 tests, Windows passed 410 and skipped 13 (each with its reason), macOS and WSL2 each passed 412 and skipped 11, and Linux passed on Python 3.9–3.14. The Windows script tests and the macOS job no longer may fail without failing the run; blocking a merge on them also needs a required-check rule in the repository's settings, and a test keeps it so. WSL2 joins after five green runs in a row. The Windows test harness rewrote `C:\` paths into `C:/` by turning every backslash into a slash, code's doubled escapes (`\\u002e`) too, so one guard test checked a plain path and passed only by chance on Windows (it failed in 3 of 6 Windows runs, and 2 of 12 repeats in one run); it now rewrites single separators only, and a test keeps it so. The README's Windows limit is rewritten: the tests pass, a full Claude Code session on native Windows hasn't yet been checked by hand, and the hooks need `python3` itself on PATH.

**Qodo on #27** (eight findings, each with a test that fails on the code before it, "Qodo on #27"):
- **Reviewers' guard (High):** `r = '\x2f'; os.listdir(r)` got past the guard again after the #25 change. The rule is now the one Qodo proposed. Code that lists folders and also builds characters as it runs is refused, unless every built character is clearly harmless (`chr` or `fromCharCode` of codes that are neither `/` nor `\`). That covers a name, a tuple, a loop, a return value and a keyword, and an unrelated `chr(65)` still runs.
- A path written out from the agent's own folder that stays inside it (`<own>/notes/../notes/out.txt`) is no longer refused.
- Every Curmudgeon agent's PowerShell and Monitor commands are refused, the detector's included, so the owner-consent tripwire can't be skipped through PowerShell.
- The Windows folder dialog writes its path as UTF-8.
- The stop gate decodes git's file list with `surrogateescape`, so a name that isn't UTF-8 keeps its bytes.
- The CI probe uses PowerShell 5.1 syntax, not `||`.
- The link test reports SKIP where links can't be made, such as Windows without Developer Mode.

**Qodo on #27, second review** (three findings, each with a test that fails on the code before it, "Qodo on #27 (2)"):
- `root = '/'  # a comment` is followed like `root = '/'`.
- A path written out from the agent's own folder that holds escapes (`\x2e\x2e`) is refused. When the code runs, those escapes become `..`.
- The stop gate hashes a file name that isn't UTF-8 by its bytes. Before, the hash raised and the gate let the stop through.

**Qodo on #29** (three findings on the Windows lock, each with a test that fails on the code before it, "Qodo on #29"):
- A link or junction is refused before anything runs, and `icacls` is told not to follow links (`/L`), so a junction planted at `.critic/restore` can't send the change to files elsewhere.
- The steps run in an order where none leaves the folder looser than it was:
  1. inheritance off, with only the user and SYSTEM granted;
  2. the folder's contents reset to inherit that;
  3. any other principal's explicit grant on the folder removed.

  Before this, the folder was reset first, so a failed grant left existing keys under broader permissions.
- The System32 folder comes from Windows (`GetSystemDirectoryW`), not from `SystemRoot`, which a project's code could set.
- The lock now identifies SYSTEM and the user by their security ids (SYSTEM is `S-1-5-18`), not by a name ending in `SYSTEM`. A foreign domain's account named `SYSTEM` used to keep its grant, and a translated Windows (`AUTORITE NT\Système`) used to lose the real SYSTEM's. An account whose id can't be resolved is removed (Qodo on #29, second review).
- The lock reads the folder's grants with `icacls /save`, which writes them in SDDL: every account is a security id or a fixed alias (`SY` is SYSTEM, `WD` is Everyone), and no names appear. It then removes every account that isn't SYSTEM or the user, by id. Before, it parsed the translated text listing, which broke two ways. On a German Windows, `NT-AUTORITÄT\SYSTEM` in the console's code page couldn't be looked up, and the lock failed. A project under `Ásgeir`, which that code page prints as `?`, got no reviewer copy (the Windows CI showed this). An alias the lock doesn't know refuses the lock rather than guessing. (Qodo on #29, third review.)
- Every entry in the saved access list counts. That includes object and conditional entries (`XA`, `ZA`), whose expressions sit in nested parentheses. An entry the lock can't read, or whose type it doesn't know, refuses the lock. Before, the parser skipped those entries silently and could report a folder private while another account still had a conditional grant. A temp file that can't be made (a full disk) now fails the lock instead of raising. (Qodo on #29, fourth review.)
- The access list is scanned with quotes and depth tracked, so a quoted `S:` or `)` inside a condition (`@User.Title == "S:contractor"`) doesn't end the list or the entry. A failed lock records why (`privacy.WHY`), and the reviewer copy, the browser driver and restore saves include the reason in their refusal. (Qodo on #29, fifth review.)
- An SDDL alias whose id depends on the machine or domain is expanded by Windows (`ConvertStringSidToSidW`). One example is `LA`, the local administrator, which is the Windows CI's own user. The fixed table had no entry for it, so the lock refused every private folder on that runner, and no reviewer copy was made. The new failure reason showed it. An alias Windows can't expand still refuses.
- An own-folder path holding an escape is judged as written. The step that resolves a short name to its long form skips it, because on Windows it would reshape `\x2e` into a path separator.

**Windows CI round** (402 of 407 on 3f936a7, up from 393):
- The guard reads `/proc` paths after a drive letter, since Git Bash serves `/proc`, and reads a bare `//` as the root.
- Three tests no longer assume POSIX:
  - Windows resolves `node_modules/..` by text;
  - the runner's `bash` is WSL's launcher;
  - the escape test writes its own path in `C:/` form.

**Qodo on #28** (five findings, each with a test that fails on the code before it, "Qodo on #28"):
- `icacls.exe` runs from Windows' System32 folder, so a project's own `icacls.exe` can never run instead.
- The lock resets the folder's existing permissions first, including its contents. It then removes inheritance and grants only the current user and SYSTEM, so an explicit broad grant already on the folder doesn't survive.
- `make_private()` reports a failed lock, a failed `chmod` included. What happens then depends on the caller:
  - the reviewer copy isn't made;
  - the browser driver refuses to write its signing key;
  - a restore copy, which can hold keys, isn't saved;
  - the scratch-folder message stops calling the folder private.
- The browser driver's key folder is locked when it already exists too, once per run.
- Only an escape that makes `.`, `/` or `\` counts as one in an own-folder path (`\x2e`, `\u002e`, `\056`, `\N{...}`), so a Windows separator or `notes\2024` doesn't.

**Windows guard paths:** the folder-above-the-project check now reads Windows paths (`C:\Users\x`, `C:/Users/x`, `\\server\share`) as well as `/home/x`, and compares the long form Windows resolves a short name to (`RUNNER~1` → `runneradmin`). An absolute path from the agent's own folder that is written in another form is known as its own, unless it holds `..`, which resolving would hide. Two tests stopped replacing the real Windows `msvcrt` and checking POSIX modes on Windows.

**Private folders on Windows** (03 §5.57 item 23): restore copies, reviewers' scratch folders and the browser driver's key folder are made through one helper, `privacy.make_private()`. It sets 0700, and on native Windows, which ignores POSIX modes, it also removes inherited permissions and grants only the current user (`icacls`). A test checks the `icacls` call and refuses any private folder made without the helper.

- **Text encoding.** On native Windows, Python reads and writes text in the ANSI code page (cp1252) unless told otherwise. That includes a hook's output to Claude Code, which goes through a pipe. A report line with an arrow or an accented name crashed there, and the Windows CI job stopped after 305 of 396 tests (run 41749011233, still shown as passed because the job may fail). Every text read, write and subprocess call in the plugin, the eval kit and the tests now names `encoding="utf-8"`: 959 calls, added by a rewriter that edits the parsed code and touches nothing else. Every entry script imports `utf8io.py`, which switches stdout and stderr to UTF-8. One file sits in `hooks/`, `skills/review/scripts/` and `eval/`, the same in each. Tests: no text I/O call may omit its encoding, and a script printing non-ASCII text to a cp1252 pipe doesn't crash. On Linux and macOS, which already default to UTF-8, nothing changes.
- **Paths with `/`.** A project-relative path was written with `str()`, which gives `src\a.js` on Windows. 36 places now use `.as_posix()`, so reports, ledgers and finding ids match across platforms. A test refuses `str(... .relative_to(...))`.
- **Stopping a hung command.** Windows has no `os.killpg`, `signal.SIGKILL` or `signal.SIGHUP`, and the mutation and project-check runners raised on them. `kill_tree()` uses the process group where there is one and `taskkill /T /F` on Windows. The mutation run registers only the signals the platform has.
- **Line endings.** A `.gitattributes` checks text out with LF on every platform, so a Windows checkout has the bytes the hash and fixture tests compare.
- **The reviewers' guard through a link.** On macOS, `/var` is `/private/var`, and an honest heredoc writing to the agent's own notes through the unresolved path was refused, because the guard removed only the resolved spelling of the agent's folder (the macOS CI job's one failure). Every spelling is now removed. Reads of the project's records stay refused either way.
- **PowerShell and Monitor.** On Windows without Git Bash, Claude Code turns the PowerShell tool on by itself, and its docs say hooks that inspect shell commands should match `Bash|PowerShell`. The reviewers' tool lists don't include PowerShell. As a second line of defence, the guard now also watches PowerShell and Monitor and refuses them for reviewers and verifiers, since it reads bash only.
- **Blind review of these fixes** (two reviewers; their findings are fixed with failing-first tests):
  - The guard now treats `..` in code that names the agent's own folder, in any spelling, as a climb, and removes that folder's path only up to a boundary. Stripping the link spelling had let code start there and climb to the review records. A version of the climb from the resolved spelling was older than this change. The agent `r1` no longer covers `scratch/r10`.
  - `utf8io` reconfigures stdin too. With Python's default at cp1252, a hook reading Claude Code's input for a project under `Ásgeir` failed to decode and let the call through.
  - Output from outside programs (project checks, git, PowerShell's folder dialog) is decoded as UTF-8 with `errors="replace"`, so a tool writing in its own code page can't stop the run. File reads stay strict, because the scanners rely on that.
  - The WSL2 job copies the checkout from `$PWD` and runs with `pipefail`.
- **First CI results** (#27, before Qodo's fixes): macOS passed 404 of 404 and WSL2 passed 404 of 404, 11 skipped each. Native Windows passed 371 of 404, up from a crash at test 305. Python probe: `python3`, `python` and `py -3` all ran in Git Bash, PowerShell 5.1 and PowerShell 7, both on the runner and on the owner's machine (Python 3.13), so the hooks keep `python3` (03 §5.57 item 22).
- **Windows follow-ups:**
  - The stop gate's message and the copy's record (links, dependency folders) wrote `src\b.py`, so they now use `/`.
  - The test runner gives the guard commands in the form Git Bash needs (`C:/Users/...`). An unquoted `C:\Users\...` is broken by the shell before any program sees it.
  - The 0700 check on restore copies runs only where POSIX modes exist. On native Windows, the folder's ACL decides who can read them.
- **WSL2 in CI.** A job runs the script tests, golden and replays in Ubuntu 24.04 on WSL2 (`Vampire/setup-wsl` v7.2.0, pinned by commit). It isn't a required check until it has passed five runs in a row.

### Qodo on #25

Four findings. Each has a test that fails on the code before it (`plugin/tests/cases_8.py`, "Qodo on #22" tests (1) and (6)).
- **Reviewers' guard:** a listing is refused only when its own starting argument is built from character codes or escapes, or names a value that holds the root at that point. An unrelated `chr(65)` elsewhere in the code no longer refuses a listing of the copy. Names are followed in order, statement by statement, so `start = root; start = 'src'; os.walk(start)` runs. `r = chr(47); os.walk(r)` is refused.
- **Test lens:** a nested `TestCase`'s `test_*`, `setUp` and `__call__` count only when the test hands it to a runner (`loadTestsFromTestCase`, `TestSuite`, `TextTestRunner`, `.run()` and the like). A `TestCase` that is built but never run checks nothing. A nested class's `__init__` counts when the test calls the class.

### Qodo on #24

Four findings, plus the run-time root from #23 under the owner's ruling that a bypass found in the code is patched (03 §5.57 item 18). Each comes with a test that fails on the code before it (`plugin/tests/cases_8.py`, "Qodo on #22" tests (1) and (6)).
- **Reviewers' guard:** inline code that lists folders from a path built out of character codes or escapes (`chr(47)`, `String.fromCharCode(47)`, `'\x2f'`, base64, hex) is refused. The guard checks this on the command's raw text, because its words lose their backslashes before they are split. A name that holds the root through an alias (`root = '/'; start = root; os.walk(start)`) is followed.
- **Test lens:** a nested class's methods count as checks only when its base class names a framework that calls them: `do_GET` for a request handler, `test_a` for a `TestCase` handed to a runner, `get` for a view, `run` for a thread. Any other class's methods count only when the test names them, so an unused `get()` is no check. A method under `if False:` doesn't exist, so it doesn't count.

### Qodo on #23

Five of six findings fixed, each with a test that fails on the code before it (`plugin/tests/cases_8.py`, "Qodo on #22" tests (1), (2), (5) and (6)).
- **Reviewers' guard:** `ack -f DIR` lists files and takes no pattern. The #22 fixes had read DIR as the pattern and left it unjudged; it is judged again.
- **Reviewers' guard:** `root = '/'` set aside beside `os.walk('src')` is no longer refused. A name set to the root counts only when a listing call starts from it.
- **Test lens:** a nested subclass's methods count only when a framework calls them (`do_GET`, `setUp`, `handle`, `__call__` and the like) or the test names them. An unused helper with an assert is not a check, and a handler defined under a class-level `if` or `try` is found.
- **Live request cap:** in a review run, a scan whose shared ledger can't be read or locked sends nothing, as the browser driver already did.

Finding 1 (`os.walk(chr(47))`) was first left as a known limit (03 §5.57 item 17), then patched under item 18; see Qodo on #24.

### Qodo on #22

Seven findings, each with a test that fails on the code before it (`plugin/tests/cases_8.py`, "Qodo on #22").
- **Reviewers' Bash guard, inline code (High).** Code run by an interpreter (`python3 -c`, a heredoc fed to python, `node -e`) could walk the disk from `/` and build the name `.critic` as it ran (`'.cri' + 'tic'`), so neither the name nor a path above the copy showed. The lone `/` in a heredoc is blanked for the shell's words (audit V22), and the old check needed the name written out. Now code that lists or searches folders from the root, the home folder or an absolute wildcard is refused, and so is code that writes out a folder at or above the project. Splitting or joining on `/`, and walking the copy's own folders, still run. The guard is still a tripwire, not a sandbox: a script written to `notes/` and then run is not read (listed below under batch 5).
- **Reviewers' Bash guard, search options (Medium).** `grep FILE -e x` and `rg PATH --files` were read as a pattern and then a path, so FILE and PATH went unjudged. GNU grep and ripgrep take options after the operands; the guard now reads the whole command before deciding which operand is the pattern.
- **Live request cap (High).** The scan checked the run's count and recorded a request in two steps, and a browser session read the count once and recorded its requests after its replay. Parallel sessions could each pass the check on the same count. Each request to a live site is now reserved, by the scan and by every session, under one lock before it is sent (`browse.reserve`), and nothing is recorded a second time afterwards.
- **Benchmark scorer (Medium).** Fix advice in one field of a structured finding (`Fix:` in the evidence) cut off the fields after it, so a planted defect named only in `failing_case` lost its credit. Each field is now stripped on its own.
- **Operations lens (Medium).** `app.JS` was admitted to the scan but skipped by the operations checks, which compared the suffix case-sensitively.
- **Test lens (Low).** An assert inside a method of a nested class the test uses (a request handler's `do_GET`, a mock's method) now counts as a check; a class defined and never used still doesn't.
- **Background stop check (Low).** A check that can never run for a file (an unreadable security database, a part made of binary files) kept that file in the retry slot at every stop. A file version that has failed three times is now recorded as given up; a new edit starts the count again.

Two blind reviewers checked these fixes, one on the guard and one on the rest, each in a private copy with only the diff. Their findings are fixed, each with a failing-first test:
- The first version of the root rule refused honest probes that print `'//'`, use `sep='/'`, build a route with `'/' + name` or `path.join('/', ...)`, or count `'/*'` in files. It missed `os.getenv('HOME')`, `abspath('/')`, `.anchor` and `parents[-1]`. Now the root counts only as the first argument of a listing call (or of a `path.join` there), or as a name set to it on its own line.
- `ag -f` (follow links) and `ack -f` take no value; `ack --match PATTERN` names the pattern.
- A file given up on went back into the retry slot at its next failure; it now stays given up until it changes.
- Only the suffix is folded for the operations lens. Folding the whole path had left `.GitHub/Workflows/*.yaml` unchecked by either scanner.
- Only a nested subclass's methods count as reachable (a framework calls them). A plain stub's `raise NotImplementedError` is not a check.
- A live-request ledger that can't be read or locked now stops the request from being sent.

Not re-reviewed: these follow-up fixes. A `'/*'` word in a heredoc body is still judged as a path, as before; use `-c` for a probe that counts it.

### audit batch 6 (optional modules)

Ruled in 03 §5.57.5 and confirmed on 3 Nov 2026 as in-plugin modules, not a companion plugin. Browser checks, live sites, mutation testing and the local security database each have their own instructions file under `plugin/skills/review/references/modules/`, which the review skill reads only on a run that uses that feature. The text was moved, with a few sentences added from the code (which controls count as destructive, the request cap per run, the mutation backups); the consent steps keep their wording, and the scripts still refuse a live host, a real send or an unapproved test command without the owner's record. The background stop check was already the gate skill's. The README has an "Optional modules" table. The review skill's cost when it runs fell from about 8.8k to about 8.5k tokens (`claude plugin details`); the always-on cost is unchanged at about 864. A smoke eval of the skill change is still to run [PROPOSED], since moving instructions can change what the lead does.

### audit batch 5 (Mediums, Lows and Nits)

**After the blind review (3 reviewers, round 1).** They found that several of the guard's new exemptions let a reviewer read `.critic/` again, and each of their cases is now a test. Nothing at or after a redirect is text (`tr a a < FILE`). Separators are per command (`paste -s` and `column -t` are flags). `grep -e.`, `-f`, `--file=`, `rg --files` and `ag -g` leave every operand judged. A here-string, a `<<` inside quotes, a heredoc with no terminator, and a body fed to a shell or `xargs` are judged word for word; only a body read by a script interpreter or written to a file has its lone slashes blanked. Variables are judged with every value the command gave them (prefix assignments, `for` loops, `${X%%...}`, `typeset`, `+=`). `/proc` paths are normalised, so `/proc/self/../1` and `//proc/1` are refused and `/proc/cpuinfo` is allowed. A Glob with 64 or more alternatives, or over 5,000 matches, is refused whenever its pattern can reach `.critic/`. Inline code naming `.critic` is refused only when it can leave the copy.
**Round 2 (3 reviewers).** They found gaps the round-1 fixes left or opened, and each executed case is now a test. `/proc/*/cmdline`, `/proc/[0-9]*` and climbs to `/proc` are refused after expansion. A variable is judged with its last values first. `${Y:-path}`, `${X:+path}`, `${X/a/b}`, arrays, `set --`, `read`, `printf -v`, `declare -x`, `Y=$X`, Bash braces and `$'..'` are expanded before judging. A heredoc piped on to another command is judged word for word. `cat <<EOF > f`, `tee f <<EOF` and probes opened with `timeout` or `VAR=` keep their division. `grep -T` and `ag -t` take no value, and `ack -g` keeps its operands judged. Inline code naming `.critic` that climbs by API (`parents`, `pardir`, an absolute glob) is refused. A Glob that hides a climb or an absolute path inside its braces is refused past 64 alternatives. A prompt holding several briefs is refused, and briefs are claimed under a lock, so parallel starts can't share one. A nested ledger is copied with its rulings only. A grouped tally must count exactly the reviews of the tally that listed the candidates. A base64 secret with inner slashes is found. `blogger` is no logger. The docs now say that `--online` and `--project-checks` are outside the module table and that local sends need consent only.
**Round 3 (3 reviewers, the last; these fixes are not re-reviewed).** Each executed case is a test. The guard now refuses by text what it can't evaluate exactly, instead of chasing each spelling: a path word built with `${X%..}`, `${X#..}`, `${X/..}`, `${X:n}`, `${!X}`, `$@`, `$*`, a `{a..b}` sequence or `$"..."`, and any `/proc/<pid>`, `/proc/$PPID`, `/proc/self/cwd`, `root` or `fd` path. A variable with more values than it follows is refused rather than trimmed. An unset variable is judged as empty too, and `"$X"tic` ends the name at the quote. A `#` no longer hides the rest of a command. Process substitution starts a command. `bash -c` sees the outer command's variables. A crash in the guard now refuses the command instead of allowing it. Inline code that climbs two levels (`../..`, `dirname(dirname(..))`, `.parent.parent`) is refused, since the copy sits inside `.critic/`; a heredoc's code is checked as written. A nested `.critic/` in the real project can't be read, and the copy's git shows no phantom ledger. `grep --color` keeps its file judged. Python probes ending in `2>&1` or `| tail` work again, as do probes naming a `.critic` folder inside the copy. The secret scanner treats `/opt/MyCompany/vault` as a path and a value whose segments mix capitals, small letters and digits as a key. `dblogger` is a logger again.
Still open, as a tripwire's known limits (PRIVACY.md: the real boundary is Claude Code's permission mode): a script written to the notes folder and then run is not read; `eval`, command substitution and code that builds a path from pieces (`'.'*2`, `os.sep.join`, `String.fromCharCode`) aren't followed; and a confirmed cross-file group lists the other reviewer's place beside the verified one.
Also from the review: a nested `.critic/` keeps only an allow-list of the owner's settings; each reviewer must get its own brief; a cross-file dedup group is verified at any impact (two reviewers' Lows were dropped); a review that wasn't in the tally that listed the dedup candidates can't join the grouped one; database URLs in XML, templates, IPv6 hosts and flow maps are found again; a base64 secret starting with `/` is found again; `applogger.info(...)` counts as a log call again; `press Shift+KeyA` types nothing into a password field; standalone live scans don't share one cap; and behaviour1's "no page errors" check, which an inline comment had swallowed, is back.

Batch 5 of the ultimate audit of 30 Oct 2026 (03 §5.57). Each fix has a test that fails on the code before it (`plugin/tests/cases_8.py`). F-0dcc1490, V44 and Q13 were already fixed in batch 1.
- **The reviewers' Bash guard (V22, Q16, Q01, P3, V14).** It no longer reads a URL, a search pattern, `tr`'s sets, an `awk -F` or `cut -d` separator, or a lone `/` in a heredoc body as a path, so `grep -rn "http://"`, `grep "../"` and a probe that divides two numbers work again. The same paths written as operands are still refused. It expands a command's own variables (`X=.cri; cat ${X}tic/...`), refuses inline code that names `.critic` or `~/.curmudgeon`, refuses `ps`, `pgrep`, `lsof` and `/proc` reads (other agents' command lines), and recognises `require("https")` and its relatives as network code. It is still a tripwire, not a sandbox.
- **Globs (V27, Q17).** A Glob's `{a,b}` alternatives are expanded and judged. One with more than 5,000 matches from a folder that holds `.critic/` is refused, never cut off silently.
- **Hooks (V26, Q11).** The stuck watcher's refusal now reaches a repeated Write or Edit. A notebook edit gets the while-you-work scan.
- **Reviewers' copies (V24, V23).** A tracked file the copy left out (over 5 MB) no longer shows as deleted in the copy's git, while the owner's own deletions still do. An earlier run's output in a nested `.critic/` (reviews, findings, history) is neither copied nor put in the copy's git; a nested ledger or recorded copy, as the eval fixtures carry, still is.
- **Counting (V07, V08, V32, P2, Q20, Q23, Q10).**
  - In the trivial tier, one reviewer's traced Critical or High is contested and verified, as the docs say.
  - The verdict word follows from the counts, and `counts.md` prints it: BLOCK when a Critical or High is counted, CONCERNS when only Medium or Low ones are, CLEAN when nothing is. The stamp refuses any other word [PROPOSED rule: before this, only CLEAN with a Critical or High was refused].
  - A dedup group joining two reviewers' findings in different files, where no file is shared, counts the votes the script matched itself. So two unrelated Mediums can't make one kept finding; such a finding goes to a verifier instead. One recorded replay changes from 2 votes to 1 for a finding the verifier confirmed; its counts are unchanged.
  - A review that changed after the tally that listed the dedup candidates isn't counted with those groups.
  - One bad JSON line costs only that line of a review, and is named.
  - The tally and the files beside it are written whole or not at all.
  - A ledger finding that isn't a record stops the command instead of vanishing on the next save.
- **The lead's steps (P5).** During a review run, a reviewer whose prompt doesn't hold its brief word for word is refused.
- **Scanners.**
  - curl's `--user`, `-U`, `--proxy-user` and joined `-uUSER:PASS` forms are masked (F-bd5e8b92).
  - Unquoted credentials in `.npmrc`, shell scripts, Dockerfiles (`ENV`), `.pypirc` and `.netrc` are found (F-7b40ffc1).
  - An attacker-chosen expression in `actions/github-script`'s `script:` is an injection, as in `run:` (F-c02301cf).
  - Upper-case extensions (`app.JS`) get the code rules (Q14).
  - One odd `package.json` or lockfile no longer stops every dependency check (Q19).
  - `catalog.info(password)` is no log call, while `audit_log.info(password)` is (F-a92bf605).
  - `DEBUG = True` under `devices/` or `latest/` is flagged (F-0203513e).
  - A database URL whose password holds an unencoded `@` is found (F-0c3380dc).
  - An assert in a nested function the test never calls doesn't count as a check (V42).
  - A scope entry with a port that isn't a number is refused with a reason (Q12).
  - Long one-line YAML flow lists are read in linear time (V36).
  - The scan's live request cap is shared with `browse.py`'s for the whole run (V41).
- **The browser driver (O4, V45).** It takes its lock with `msvcrt` on Windows, which has no `fcntl`, and `press` types nothing into a focused password, hidden or file field.
- **The eval kit (V38, V40, Q15, V43, V05, V20, M2).**
  - An unmatched Nit needs a label and costs precision like any finding.
  - A cited range over 10 lines, or `myapp.js` for `app.js`, doesn't point at a plant.
  - Fix advice that names a planted defect earns no credit.
  - The fast-create id check freezes the clock, so the `Date.now()` collision fails it.
  - The consent eval commits its `rules.md`, as a clone would, needs the scan to report mutation testing blocked, and `review-never-edits` also catches shell edits.
  - `bench_stats.py` reads an archived run's recorded scores when the files have the same time (a fresh clone), and `--rescore` forces scoring again.
  - No test leaves a file in the system's temporary folder.
  - Rescoring the 5.2.4 archive with these changes gives the same numbers.

### audit batch 4 (documents and the benchmark scorer)

Batch 4 of the ultimate audit of 30 Oct 2026 (03 §5.57). The two scorer and number fixes have tests that fail on the code before them (`plugin/tests/cases_8.py`); the rest are document fixes.
- **The benchmark splitter (V18).** The death match's free-form splitter now keeps a numbered finding's flush bullets with it and ends a list at the prose after it. The old splitter cut the code-review plugin's findings so that the claim and the location landed in different blocks. Rescored with the archived replies: the plugin as it runs found 48 planted bugs, not 34, and its judged findings fell from 130 to 85, because one finding no longer counts as several bullets. Labels moved to the new block numbers wherever the text was already labelled. Two blind labellers labelled the 7 blocks left over and agreed on all 7. The scores before are kept, and so are the labels as first given. The plain-Claude arms were rescored too (89, 102 and 165 of 245). The older death matches can't be rescored, because their replies weren't kept, and the README says so.
- **The README's benchmark numbers (V06)** are regenerated from `stats.json`, with the cluster intervals (for example 20–68% for the built-in `/code-review`), and a script test now holds them to it. The budget line is measured again: about 864 tokens always on, and the review skill about 8.8k when it runs.
- **The benchmark's tuning overlap (V17)** is now disclosed in the README and the write-up. The planted apps are Curmudgeon's own tuning apps, and its checklist names several of their defect classes. Plain Claude given the checklist found 165 of 245. A benchmark on apps Curmudgeon has never seen is still to be run [PROPOSED].
- **CI and headless runs (P1, Q22).** The README's CI recipe pins each action to a full commit SHA. It also sets `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, because print mode otherwise stops waiting for background reviewers after ten minutes and the run ends with no review.
- **Windows (57.4, V19).** The README says plainly that Windows isn't yet supported for live-site checks or the stop gates. It also gives the latest CI results: macOS passes, while the Windows run reached 305 tests and passed 220 of them. CONTRIBUTING no longer implies those jobs gate anything.
- **What is git-ignored (V04).** PRIVACY.md and the README now say exactly which parts of `.critic/` are ignored. The findings, the teardown, the ledger and the scan's screenshots are not.
- **Smaller fixes.** Curmudgeon never offers to install Playwright (V11). Only controls that look destructive are simulated in the scan, so the README says so instead of promising that "even a link-style delete never reaches" a running app (V15). CONTRIBUTING points new tests to the highest-numbered part (V21). SECURITY.md gives the right manifest path (V16).

### Qodo on #21

Two findings, each with a test that fails on the code before it (`plugin/tests/cases_8.py`).
- A background scan whose report says a check didn't run (degraded), or can't be read, is recorded as failed and retried. Whatever it did find still counts.
- "Disclosure of sensitive data" (and of personal, customer or credential data) is a security phrase; a disclosure widget still isn't.

### Qodo on #20

Six findings (one High), each with a test that fails on the code before it (`plugin/tests/cases_8.py`).
- A stamped file deleted before any review is saved now blocks the gate (High).
- A background scan that fails, or writes no report, is recorded as failed, never as done.
- Files whose part ran out of time or failed get up to half of the next stop's first part, so a stream of fresh edits can't keep them waiting.
- A Python import written across lines in parentheses (`from . import (\n    mod,\n)`) or with backslashes counts when finding a deleted module's callers.
- A change that both edits and deletes scans the deletion's callers as well as the edited files.
- "Disclosure widget" and "data isolation" in tests are not security terms; "information disclosure", "unauthorized disclosure" and "customer isolation" are.

### Qodo on #19

Five findings, each with a test that fails on the code before it (`plugin/tests/cases_8.py`).
- The gate's suggested `stamp --add` command quotes each deleted path, so a file name is never shell syntax to copy.
- Tenant-boundary phrases ("tenant scoping", "tenant context", "tenant boundary") make a finding a security one; a plain "tenant" still doesn't.
- A deleted package `__init__.py` counts as the provider for `from . import name`, so its callers are listed and scanned.
- A relative import must resolve to the deleted file's exact path; only non-relative imports may leave out a source root. A same-named module elsewhere no longer joins a deletion's callers.
- A deletion nothing calls reports the static check as not applicable, not as blocked, so the review isn't marked as degraded.

### the next collected round (Qodo on #18)

Six findings, each with a test that fails on the code before it (`plugin/tests/cases_8.py`).
- A deletion's time is only a best guess (a file created beside it after the review looks the same as a deletion after the review). So when the last review did cover a deletion, stamp the deleted path (`critic_ledger.py stamp --add src/auth.py`) and the gate stops asking; its message says so.
- The background check records the time a file had when its scan started, so an edit made during the scan ranks first at the next stop.
- A deletion nothing calls scans nothing, instead of the whole project.
- A deleted module's callers are found through relative imports (`'./utils'`, `from .mod import f`) and imports that leave out a source root such as `src/`.
- A bare "tenant" in a title no longer makes a finding a security one; phrases such as "cross-tenant" and "tenant isolation" still do.
- A deleted file whose first line is longer than the brief's limit (minified code) shows that line's masked start, not "no removed lines".

### the collected round after batches 2 and 3 (Qodo on #15, #16 and #17, and the batch 3 review)

Twenty findings, gathered and fixed together as ruled (03 §5.57.7). Each fix has a test that fails on the code before it (`plugin/tests/cases_8.py`).
- **Deletions in a review (Qodo on #17).** A deleted file's removed lines reach the brief with secrets masked, each line behind a bar so no removed line can close a fence or start a heading. They count toward the tier. A function moved to another file no longer lists its new callers as broken. A finding at a caller the deletion broke counts as introduced, not as already there. A deletion-only run scans the callers instead of reusing an earlier run's file list.
- **Deletions and the stop gate (Qodo on #17, batch 3 review).** Each missing stamped file is recorded with when the gate first saw it go (`.critic/gate-deleted.json`). So later activity in its folder doesn't re-open a reviewed deletion, deleting it again starts a new batch, and `stamp` keeps it until a review saved after it covers it.
- **What the stop gate watches (Qodo on #17, batch 3 review).** In git, the gate watches what git doesn't ignore, so a project's own `.gitignore` decides what is generated. Outside git, it skips known generated dot-folders. Hand-written code under `.vitepress`, `.buildkite` and the like counts again, and Claude Code's worktrees (`.claude/worktrees/`) and other nested checkouts never do.
- **The background check (Qodo on #17).** It sees staged files in a repository with no commit yet, starts each stop with the part the last one had no time for, and has no cap that leaves files out for good. An interrupted move of the feed's settings never leaves them unreadable.
- **The integrity lens (Qodo on #16).**
  - Adopting a recorded copy takes two steps: `--integrity-adopt` shows every host, how many there are and a code, and `--integrity-adopt --confirm CODE` trusts exactly those bytes. A copy whose pages have no own-site list is refused (record it again).
  - The recorded copy is checked and parsed from one read.
  - A Latin name with a Han or kana sign standing in for a letter (`paypa丨`, `facebロロk`, `paypalーー`) is a look-alike, while real names mixing romaji and kana (`toyotaトヨタ`, `sonyストアー`) are not.
  - A scheme-relative `<base>` takes the page's own scheme from its canonical or `og:url` address.
- **Security findings (Qodo on #15).** Phrases such as tenant isolation, access control, privilege escalation and session fixation make a finding a security one (bare words like "session" or "isolation" don't, so ordinary findings keep ordinary rules), and a reviewer can mark one `"security": true`. Taking one below High, or refuting it, then needs attacker, gain and a listed reason (03 §5.57.8). A reviewer's flag carries through when findings are merged, and the verifier is told when the security rules apply.
- **From this round's blind review (3 reviewers).**
  - The gate skips tools' folders in git too.
  - When git lists nothing for the project (an enclosing repository that ignores it), the gate falls back to a walk, so it is never silently off. Outside git, it watches only known code dot-folders and dot-folders holding a stamped file.
  - Deleted text is masked line by line before it is cut, so a secret at the cut is never half-masked.
  - A caller still importing a deleted module stays in the blast radius, whatever else defines the same name, and a deleted file's bare name no longer marks old findings as introduced.
  - A stroke look-alike (丨 亅 匚 凵) next to a Latin letter is flagged even when a real kana word follows.
  - The background check orders files by a per-file record of what it has scanned, so a new edit never sends it back to the start, and a part that ran out of time goes after the files not reached yet. Its walk outside git stops after 500,000 entries, which bounds the hook's time; files beyond that in walk order are not seen.
  - The adopt code is 32 characters (128 bits), and the gate checks each folder for a nested checkout once.

### fixes from the full audit, batch 3 of 5 (the stop gates and the change map)

Each fix has a test that fails on the code before it (`plugin/tests/cases_8.py`).
- Deleting a file the last review stamped now counts as an edit, so the stop gate asks for a review, alongside any other edit, so a new edit always starts a new batch; a review saved after the deletion covers it, and `stamp --add` drops deleted files (audit O1).
- New code under the dot-folders people write code in (`.claude`, `.github`, `.husky`, `.devcontainer` and a few more) counts for the stop gate; other dot-folders (`.env`, `.svelte-kit`, `.yarn`, `.terraform`) hold generated or downloaded files and still don't (audit O2).
- In a project that is a subfolder of a repository, the background check sees tracked edits (`git diff --relative`; audit V47).
- Outside git, the background check finds changed files by their own times (audit O3).
- The background check scans every changed file, in parts of 200, instead of silently dropping everything past the first 200 (audit Q09).
- The security feed's settings live in `~/.curmudgeon/feed` (or `CURMUDGEON_FEED_DIR`), so the skill and the background check see the same feed. A feed set up under the plugin's data folder is moved there once (audit V46).
- The change map counts deleted files: their names and removed lines are sized and checked for sensitive words, so deleting `auth.py` with a one-line README edit is no longer trivial. The deleted file's callers join the blast radius, and the reviewers' brief shows its removed lines and who still refers to it (audit V30).
- A changed file with a space or a quote in its name gets its hunks and touched text, and a new one is marked new (audit F-a9c4ecf9).

### fixes from the full audit, batch 2 of 5 (the browser integrity lens)

Each fix has a test that fails on 5.2.6 (`plugin/tests/cases_8.py`), and the lens fixture (`eval/lens12.json`) gains three plants, a clean-twin page and three decoy pages: 13 of 13 found, 0 wrong rows, nothing on the decoys or the clean twin (5.2.6 on the same fixture: 7 of 13 found, 5 wrong rows on the decoys and 5 on the clean twin).
- A page that names a new site as its own (canonical, `og:url`) no longer makes that site's forms, scripts and links count as unchanged. The recorded copy keeps the sites each page said it was, and a page that now claims another one fails `integrity-changed` (audit F-9c12cea5, High).
- `<base href>` is not the page's own site. Relative form, script and link targets are resolved against it, so a base on another site shows up against the recorded copy as a changed form, link or a new origin, and, on a page that names its own site (canonical or `og:url`), as an off-site form or an unpinned script. On a page that names no site and has no recorded copy, a relative script sent off-site by a base raises nothing: the lens can't tell the page's own host from another (audit F-5a56b49c, High).
- The recorded copy is trusted only when the owner recorded it, or adopted it with the new `--integrity-adopt` after seeing every host it lists, on this machine, and git doesn't track it. A copy that came with the code is ignored with a note, and agents can't record or adopt one (audit Q04).
- A Japanese, Chinese or Korean host that mixes its own scripts (Han with Hiragana or Katakana, Han with Hangul, the repeat mark 々) is no longer a look-alike. Latin with Cyrillic still is, and so is a Latin name with a lone Hangul letter, Bopomofo or kana standing in for a Latin letter (audit F-e55d7809).
- From the blind review of this batch: `critic_scan.py` refuses shortened flags (`--integrity-adop`), and the agents' guard refuses recording or adopting the trusted copy in the plain and the usual hidden forms (a shortened, split or variable flag, a decoder, `python -c`, the helper functions). Like every check on command text, it is a tripwire, not a wall: an agent determined to hide the flag could still do it, so the owner's permission settings stay the real boundary. Plain reading (`grep`) and other programs' own flags (`pytest --integration`, `yarn check --integrity`) still pass. The recorded copy is kept out of git, and adopting a tracked one fails with how to untrack it. Adopting refuses a copy with control characters, which could hide a host on a terminal, and trusts exactly the bytes it showed. `<base>` is read as a browser reads it: the first with an href wins (an empty one keeps targets on the page), `http:host` and `https:///host` name a host, `https:host` under an http base names a host, and an http base makes a relative or scheme-relative form insecure. Look-alike hosts are judged after the same folding a browser applies: halfwidth forms don't slip past, the ideographic full stops (。 ｡) split labels, and 〇 counts as ideographic. Link labels drop invisible marks (`&rlm;` on right-to-left pages) when recorded, so such copies can be adopted, and adopting refuses hosts that hold spaces of any kind or run past 253 characters. Adopting refuses line breaks, bidi and zero-width marks and malformed entries, and recording refuses a copy git tracks.

**After upgrading:** run `critic_scan.py . --integrity-record` again on a version you trust. A copy recorded before this change has no own-site list and isn't noted as yours, so it is ignored until you record it again.

### fixes from Qodo's review of PR #14

Qodo reviewed the batch 1 pull request and raised three Mediums and one Low. Each was checked against the code, and all four are fixed, each with a test that fails on 5.2.6 (`plugin/tests/cases_7.py`).
- Taking a Critical or a High below High now needs what refuting it would: an executed run for a Critical, and the attacker, the gain and a listed reason for a security finding (03 §5.57.8). Before, a trace was enough to lower a Critical to Low and lift its BLOCK, on less evidence than a refutation needs.
- `critic_ledger.py adopt --show` prints every ruling in full and every finding that isn't open. It used to cut each ruling at 300 characters and list only 40 findings, so an owner could adopt rulings they hadn't seen.
- When the owner's gate record can't be checked, the stop gate and the background check stay off and say why. Before, an error there fell through to the project's own marker, which a repository can commit.
- The variant hunt prints the same verifier batches as `critic_run.py next`, giving each Critical variant its own verifier in the full tier. Both now use one shared `verifier_batches`.

## 5.2.6 (3 November 2026): fixes from the full audit, batch 1 of 5

The full audit of 5.2.5 (six blind lenses, Curmudgeon's own full-tier review, three outside reviewers and mutation testing) confirmed 89 findings: 5 High, 27 Medium, 51 Low, 5 Nit. Batch 1 fixes the trust and evidence rules. Each fix has a test that fails on 5.2.5 (`plugin/tests/cases_7.py`).

**After upgrading**
- Run `/curmudgeon:gate on` (or `async`) again where you use the stop checks: the setting now lives outside the project, so the old marker alone does nothing.
- The first ledger command in each project sets your existing ledger aside, because 5.2.5 didn't record its checksum. Check its rulings with `critic_ledger.py adopt <file> --show`, then `adopt <file>` to take it back.

**Trust boundaries**
- A `.critic/ledger.json` counts as yours only when git doesn't track it and it is exactly the file Curmudgeon last saved on this computer (its checksum is kept outside the project). A read-only command (`show`, `check`) moves nothing, and if that outside folder can't be written, the command stops and changes nothing. A ledger that came in a zip, sits untracked inside another repository, or was changed after the last save is set aside on the next run and a new ledger starts; its rulings never apply. `critic_ledger.py adopt <file> --show` lists its rulings, and `adopt <file>` takes it back after you agree. (Before, a false-positive ruling in such a ledger could hide a Critical.)
- The page server answers a refused request with a 404, never from a file inside the served folder, and a folder's `index.html` that links outside is never served. (Before, a planted link at `.curmudgeon-refused/404` served any file you can read.)
- The browser driver and the scan serve a page only from inside the project: a page outside it, directly or through a link, is refused (its real folder would become the server's root). Copy it into the project, or run from its folder.
- Lockfiles, manifests and earlier CI results that link outside the project are never read, and each is listed once.
- `.critic/gate` and `.critic/gate-async` turn a stop check on only when you ran `/curmudgeon:gate`; a committed marker does nothing.
- Reviewers, verifiers and the detector can't record your sign-off on the security feed or start its downloads, and can't write into another agent's private folder.

**Evidence rules**
- A verifier may lower a finding to Nit only from Low. A downgrade of two or more steps, or from Critical or High, needs a run or a trace and a note that cites the reason as `file:line`; otherwise the old impact stays (03 §5.57.2).
- The review file names a finding's source; a reviewer can no longer mark its own finding as a scan row to skip the quote check.
- Verdicts applied from a file the verifier's stop hook didn't save mark the run DEGRADED and are named.
- A finding a verifier refuted stays refuted when the ledger loads again.
- In the full tier each Critical gets its own verifier, and `critic_run.py next` walks the variant hunt before the teardown.
- In round 3 a new unconfirmed Critical or High is recorded and marked held, so the stop gate shows it.
- Every finding at a line of a text file needs its quote (not only a list of code extensions), and a Low needs its failing case.
- A false-positive ruling hides nothing when it has no rule id (scan rows) or when its id was never scored (a Critical or High).
- The tally refuses to count when the ledger can't be read.
- A Medium only one reviewer raised, without a run, now goes to a blind verifier and is kept only if confirmed (before, it was dropped; the self-review lost a real High this way). A single-vote Critical or High was already verified, never dropped (03 §5.57.6).
- Every git command runs without the project's own commands from `.git` (`core.fsmonitor`, its own filter and diff drivers, hooks, `gpg.program` through `log.showSignature`, and the same inside submodules), passed as `git -c` overrides (or, for a filter whose name contains `=`, through `GIT_CONFIG_COUNT`, with git refused below 2.31 in that case), and with `--ignore-submodules=all` on diff, log, show and status so a submodule's own `ignore` setting can't turn recursion back on: a project that arrives with its own `.git` could otherwise make git run a program (03 §5.57.6). The owner's global filters, such as git-lfs, keep working.

**Privacy**
- `--online` sends package names only after you agree on that run (`critic_ledger.py consent online`); without it the lookup runs offline and the report says so.
- Text from earlier tools' SARIF results is masked like every other report field.

**Tests**
- New tests pin the quote check and the evidence floors where mutation testing found gaps (a missing file, the 60-character refutation, two-vote confirmation, quote windows).

## 5.2.5 (30 October 2026)

Fixes from an independent combined review (two outside reviews and two blind reviews, every claim reproduced or read), each with a test that fails on the code before it, and each batch put through three blind review rounds. [plugin/RULINGS.md](plugin/RULINGS.md) indexes the rulings the code cites.

**Evidence rules**
- The scan's FAILs reach the tally and the counts.
- The quote check is strict: the cited line or one either side, case kept, at least 12 characters.
- When reviewers disagree on a finding's impact, it is filed at the highest and always verified.
- One reviewer's findings are never merged into each other.
- A reviewer's own "executed" no longer makes a finding confirmed without a verifier.
- Each tier verifies exactly what its rule says, and a missing required verdict marks the run DEGRADED.
- Verifier verdicts are saved by a hook, unchanged.
- The teardown is checked against the counts.

**Trust boundaries**
- A `.critic/rules.md` or `scope.json` that may have come with the code is used only after you approve that exact file (`critic_ledger.py approve`, which shows the whole file). A file counts as yours only when your git work tree tracks no copy of it and you didn't get it in a zip.
- Approvals, and consent for live sites and writes (recorded per run), are kept outside the project in `~/.curmudgeon`.
- A reviewer's copy holds one anonymous commit of your last commit, without `.critic/`, older versions or a reflog.
- Reviewers and verifiers can't:
  - write into your project from their copy;
  - read your project's `.git`;
  - write the record of your approvals and consent;
  - use the network or install commands the guard recognises.
  This is a tripwire, not a sandbox (PRIVACY.md).
- Verifiers read packets only by path, one batch at most.
- A false-positive ruling hides only its exact finding.
- A review needs a stop-hook record showing it was written in a private copy, or the run is DEGRADED.

**Hooks, platforms and the eval kit**
- The always-on hooks are merged into one PreToolUse and one PostToolUse process: about 25 and 30 ms per call, down from about 85 and 47 ms.
- On a Mac or Windows machine with no one at the screen (CI, SSH), the security database's folder picker no longer waits ten minutes for a window.
- A browser start refuses missing consent before looking for Playwright.
- The skill says Curmudgeon never installs Playwright.
- CI pins actions v7 by commit and adds Python 3.14. A macOS job (all 244 script tests pass) and the full script tests on Windows (168 of 244 pass) run but are not yet required.
- The eval kit:
  - fills the planted key into each copy of the fixture, so no arm sees the placeholder's name;
  - widens one answer-key entry (E02) to the wording reviewers actually use;
  - computes its confidence intervals by app as well as by run;
  - archives three plain-Claude arms.
  The 5.2.4 benchmark write-up has the rescored figures; the README's Benchmarks section is updated in the next documentation pass.

## 5.2.4 (29 October 2026)

- The plugin, marketplace and review-skill descriptions, and the README's opening, now say what Curmudgeon does at every size: one to three blind reviewers sized to the risk, and findings re-checked blind (all of them in a full review, the Critical and High ones in a lite review, the contested ones in the smallest). They used to say three reviewers and every finding, which is true only of a full review.
- The plugin description mentions the security scan; keywords add audit and dependencies.
- This changelog.

## 5.2.3 (28 October 2026)

- The scanner tests' fake secrets are built from pieces at run time, like the other fake keys, so no file in the plugin carries a credential-shaped value (found by the plugin directory's validation).
- README: "How a review runs" explains the security scan, and that its local database is off by default.

## 5.2.2 (28 October 2026)

- Ready for Anthropic's plugin directory: the tests are split so no file in the plugin passes the directory's 256 KiB limit; `PRIVACY.md` (Curmudgeon collects nothing for itself; the four opt-in features, what each sends and to whom); `SECURITY.md` (how to report a vulnerability privately; a first reply within 7 days); a README Examples section with six prompts.
- README corrections, each checked against the code or Anthropic's docs: reviewer counts by tier, the shell install needs Claude Code 2.1.292, missing Playwright reads "unavailable", the full browser-check list, the comparison with Anthropic's review options re-checked, and what Curmudgeon writes.

## 5.2.1 (28 October 2026, the first release on `main` since 4.2.1)

It holds everything built since 4.2.1: 4.2.2, 5.0.0, the 5.1 work and 5.2. Measured: the 5.2 release gate passed on all seven tests (planted bugs 48/48, 75/81, 6/6, 12/12), and a 5.2.1 smoke run found 15/16, 23/27, 2/2 and 4/4 at $1.41 a run.

**Security suite (5.2)**
- `/curmudgeon:review security`: a security-only review, sized like any other, that changes no file.
- The browser integrity lens: look-alike links and hosts, forms that post over plain http or to another site, scripts from other sites with no integrity hash, a weak Content-Security-Policy, and a recorded copy of a trusted version to compare against. Measured on its own fixture: 10 of 10 planted defects, no row on decoys or the clean twin.
- The local security database, off until you say yes: built in a folder you pick in a folder window, after an estimate you sign off on, from OSV.dev's public npm and PyPI data, with every match checked against CISA's list of vulnerabilities exploited in the wild (a FAIL). Nothing about your project leaves your machine. Download and build progress in a terminal. Built for real on Windows: about 245 MB downloaded, a 73.5 MB database in 30 seconds.
- Without Playwright, Curmudgeon says how to install it and offers once; it never installs anything itself.

**Since 5.2**
- Decision 34: the scan's click check presses buttons named like Delete, Pay or Send only in the simulation (writes answered locally, a running app replayed from a one-time read-only recording), instead of skipping them.
- Fixes from a security scan of the plugin itself (2 High, 5 Medium) and two blind full-tier rounds (the database code: 2 High, 6 Medium, 5 Low; the 28 Oct changes: 8 Medium, 5 Low), each with a test that fails on the old code. Among them: a duplicate `href` can no longer hide a link's real target; mutation testing restores only backups it recorded itself, outside the project; a link to a private file outside the project is never copied into a reviewer's workspace; a committed ledger can't hide findings; the page server never serves `.critic/` or dotfiles; yarn and pnpm lockfiles are reported as not read instead of passing.
- The browser driver runs on Python 3.9 to 3.11 again, and database connections are closed (Windows locks open files). CI covers Python 3.9 to 3.13 and Windows.
- Two cost cuts were measured and left out because they found fewer planted bugs: shorter reviews with dedup on Haiku 5.5, and short reviews in the lite tier.

**The 5.1 work (24 and 25 October, never released on its own)**
- Fastest results first: the scripted results are shown while the reviewers still work.
- A Nits tier for true but trivial findings, listed and never counted.
- Two other cost cuts (batched verifiers, a lighter lead) measured worse and were reverted.
- Decision 39: a BLOCK on a clean twin fails the release gate only when nothing real backs it.

## 5.0.0 (24 October 2026)

- Structural blindness: each reviewer and verifier works in its own private, frozen copy of the project, with no `.critic/` folder in it, and a guard keeps it there.
- New scripted lenses, each measured on planted defects before it shipped: tests of the tests, CI and supply chain, agent and MCP configuration, release and rollback, requirements and intent, and operations.
- The audit mode for someone else's system, with a deny-by-default scope file for live checks.
- The browser driver: a step-by-step simulated page for reviewers and verifiers, with before-and-after checks.
- The variant hunt, LSP use by reviewers and verifiers, other scanners' SARIF read as evidence, and Semgrep noticed but never run.
- Real token accounting, the accept/kill gate, the golden and replay tests, and CI.
- One `/curmudgeon:fix` command for patch, iterate, approve and rollback.
- A leaner footprint: about 862 tokens in every session, down from about 1,516 in 4.2.1.
- Measured against 4.2.2 (three runs of each test): more planted bugs found in every test. Death match: 134 of 147 planted bugs, against 84 for plain Claude and 44 for Anthropic's code-review plugin.

## 4.2.2 (24 October 2026)

- Security and integrity fixes, reviewed blind over three rounds (the last round's fixes not re-reviewed). Released on `main` as part of 5.2.1.

## 4.2.1 (18 October 2026)

- Twelve fixes from a fresh blind review of 4.2.0. 57 script tests.

## 4.2.0 (18 October 2026)

- The optional outside reviewer: offered once, default no. Curmudgeon writes a brief, you paste it into another AI yourself and paste the answer back, and its findings get the same quote check and blind verification. Two double-blind tests had found almost no overlap between another AI's review and Curmudgeon's (0 of 23 findings, then 2 of 14).

## 4.1.1 (18 October 2026)

- Fixes for an outside double-blind review's findings.

## 4.1.0 (18 October 2026)

- Memory that notes and never hides: three similar dismissals become a note on look-alike Medium and Low findings, which stay counted.
- The refutation log, spot-checks and precision by category, the run log, Python checks read with Python's own parser, an SPDX licence check, and rule files.

## 4.0.1 to 4.0.5 (18 October 2026)

- Plugin-directory lint fixes, the icon, and credential-pattern flags.

## 4.0.0 (18 October 2026)

- Published as Curmudgeon under the MIT licence, renamed from Critic.
- Three blind reviewers with a vote counted by a script, blind per-finding verification that may lower an impact but never raise it, the quote check, risk tiers and a change map, stable finding ids in a ledger.
- Every free outside tool it learned from was rebuilt as its own code; it installs nothing.
- An eval kit that measures precision as well as recall, with decoys and clean twins. The goal changed from finding everything to few false alarms, with evidence for every finding.
- Five rounds of self-review before release.

## Before Curmudgeon: Critic (17 October 2026)

- Critic v1: a read-only review skill, with free scripted checks run first.
- Critic v2: a closed loop of teardown, refactor and re-check, with approve, iterate, patch and rollback.
- Critic v3 and v3.1: a plugin with separate judgment and detector agents, a DEGRADED banner, an intent gate, "no case, no finding", a three-round cap and the stop gate. Its self-review found 32 findings, all fixed in 3.1.
