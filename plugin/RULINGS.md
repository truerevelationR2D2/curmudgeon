# Design rulings referenced in the code

Comments in Curmudgeon's scripts and hooks cite the maintainer's design rulings as `§2` or `§5.NN` (sometimes
`03 §5.NN`, after the file they are kept in). This is the public index of every ruling the plugin's code, its tests and the eval kit cite: what
was decided, and when. The design invariants (`§2`) are the evidence rules the README describes under "How a review runs".

| Ruling | Date | What was decided |
|---|---|---|
| §2 invariant 3 | from the start | A quote that isn't at its cited line retracts the finding. |
| §2 invariant 4 | from the start | Surviving findings are re-checked by a blind verifier whose default is "not a defect"; a verifier may lower an impact, never raise it; a refutation must cite a real guard as `file:line`. Which findings each tier verifies is stated exactly (§5.56). |
| §5.6 | 20 Oct 2026 | Proportionality: Curmudgeon sizes each job (a document doesn't get the sweep a large code change needs). |
| §5.8 | 20 Oct 2026 | Measure against the competition: the benchmark runs task by task against the alternatives, in an apples-to-apples death match. |
| §5.13 | 20 Oct 2026 | The step-by-step browser driver: security first; anything that loosens a security default asks the user, with a one-line reason. |
| §5.15 | 20 Oct 2026 | Never give up silently: an agent stuck on one thing gets a "rope" (change approach or declare it can't verify), then is moved on, and the stuck record is kept. |
| §5.20 | 23 Oct 2026 | The death match covers the specialist tools too (Semgrep and others that do one part of the job), not only Anthropic's own. |
| §5.22 | 24 Oct 2026 | The death match is a development benchmark of capability, parity and quality, not a feature of the plugin. |
| §5.29 | 24 Oct 2026 | Reviewer blindness is structural: each reviewer and verifier works in a private frozen copy of the project, and a guard keeps it there. |
| §5.37 | 24 Oct 2026 | Optimising never costs quality: every cost saving is measured against the baseline and kept only if recall, precision, impact misses, decoy hits and clean-twin results are no worse. |
| §5.38 | 24 Oct 2026 | The 5.1 plan (lead diet as a lab experiment, lite measured against full, batched verifiers, stricter Lows with Nits below them, fastest results first, the security scan as its own release). |
| §5.40 | 26 Oct 2026 | The security feed is a local database the user places and signs off on: nothing about the project leaves the machine, the user picks the folder and approves the size and schedule. |
| §5.45 | 27 Oct 2026 | Cost experiments ship first as a separate packaged branch, and are dropped if quality falls. |
| §5.46 | 28 Oct 2026 | 5.2.1: the cost-saving changes go into the lite tier only; the full tier is left as it was. |
| §5.47 | 28 Oct 2026 | The 5.2.1 builds were merged into one, after their measurements. |
| §5.53 | 29 Oct 2026 | The 5.2.4 benchmark: a stronger repeat of the death match against Anthropic's review options, under documented conditions, with planted-bug detection kept separate from other findings, blind labelling, and the code-review plugin's agent-launch failure reported explicitly. |
| §5.56 | 29 Oct 2026 | Fixes from an independent combined review, approved item by item: the scan's FAILs reach the counts; a strict quote check (the cited line or one either side, case kept, at least 12 characters); split impacts filed at the highest and verified; one reviewer's findings never merged; self-reported runs capped below "confirmed"; one rule for what each tier verifies, with DEGRADED when a required verdict is missing; verifier verdicts saved by a hook; the teardown checked against the counts; a repository's own rules and scope files used only once approved; reviewer copies without git history; no writes through links, no installs, no network from reviewer copies; consent recorded per run for live sites and writes; verifiers limited to one batch of packets, read by path; rulings that hide only their exact finding; a record that each reviewer worked in its private copy; CI on Windows and macOS, with Python 3.14. |
| §5.57 | 30 Oct 2026 | Fixes from the full audit of 5.2.5, approved in five batches: a ledger Curmudgeon didn't write on this machine is set aside, never trusted; a verifier lowers a finding to Nit only from Low, and a downgrade of two or more steps, or from Critical or High, needs a run or trace and a cited file:line; a Critical, High or Medium raised by one reviewer goes to a blind verifier, and a single-vote Medium is kept only if confirmed; git runs without the project's own .git/config commands; the page server answers a refused request with 404 itself, never by serving a file; the review file names a finding's source; `--online` needs the owner's consent for the run; links out of the project are never read; every Critical gets its own verifier and the full tier walks the variant hunt. |
| §5.57.2 | 30 Oct 2026 | A verifier may move a finding to Nit only from Low; a downgrade of two or more steps, or from Critical or High, needs a run or a trace and a note citing `file:line`. Verifiers still lower and never raise. |
| §5.57.3 | 30 Oct 2026 | A Critical or High raised by one reviewer goes to a blind verifier instead of being dropped on one vote. A refutation that cites a real guard drops it; one the verifier can't settle stays, with low confidence. The votes are still counted by the script. |
| §5.57.5 | 30 Oct 2026 | Browser checks, the security feed, mutation testing and the background stop check are optional modules, off until a run asks for them. |
| §5.57.6 | 30 Oct 2026 | A Medium only one reviewer raised without a run goes to one blind verifier and is kept only if confirmed; git never runs a command set in the reviewed project's own `.git/config`. |
| §5.57.7 | 2 Nov 2026 | After three rounds on the same fixes there is no fourth: new issues are collected and handled together in the next round. |
| §5.57.8 | 2 Nov 2026 | Taking a Critical or a High below High needs a refutation's evidence: an executed run for a Critical, and the attacker, the gain and a listed reason for a security finding (Qodo's review of PR #14). |
| §5.57 item 17 | 3 Nov 2026 | The reviewers' Bash guard is a tripwire for plain, accidental reads, not a sandbox; Claude Code's own sandbox is the real boundary where it runs. |
| §5.57 item 18 | 3 Nov 2026 | A guard bypass found in the current code is still patched, with a failing-first test; Curmudgeon is tested on native Windows, Linux, macOS and WSL2. |
| §5.57 item 20 | 3 Nov 2026 | UTF-8 text everywhere, hooks that find Python on Windows, `/` in report paths, a WSL2 CI job, and the sandbox switch (`boundary: auto`, `require` or `off`, default `auto`). |
| §5.57 item 22 | 3 Nov 2026 | The hooks call `python3` on every platform (replaced by item 29). |
| §5.57 item 23 | 4 Nov 2026 | On native Windows, restore copies and the other private folders are locked with Windows' own permissions, so only the current user can read them. |
| §5.57 item 24 | 4 Nov 2026 | A failing Windows or macOS test job fails CI and blocks a release, as Linux does. |
| §5.57 item 26 | 4 Nov 2026 | The Windows folder lock is redesigned and tested against real Windows permissions, not a stand-in, and reviewed blind before merge. |
| §5.57 item 29 | 5 Nov 2026 | 5.3.1: the fixes from the first native-Windows run; the hooks find Python on every platform, as `python3`, `python` or `py -3`, whichever runs (replaces item 22). |
| §5.57 item 31 | 9 Nov 2026 | 5.4.0: the fixes from the 5.3.0 Windows run, exit codes in the run log, stopping a run, correcting a recorded decision, and the update check. |
| §5.57 item 32 | 9 Nov 2026 | A release merges only after one real review with that build on Windows isn't DEGRADED; tests of the app's hooks use hook input recorded from a real run, never invented input. |
| §5.57 item 34 | 9 Nov 2026 | Approved backlog: network words in data don't trip the offline guard, a stopped run is recorded as stopped, leftover private copies are cleaned up, and a failed blindness check is named. |
| §5.57 item 35 | 9 Nov 2026 | The proctor: at each reviewer's stop a script checks its transcript for another reviewer's or the scan's work; a review that saw any is voided, and its findings are kept only if a blind verifier reproduces them. |
| §5.57 item 36 | 10 Nov 2026 | Every approved 5.5.0 item is built, the proctor included; anything that loosens an invariant still needs its own yes. |
| §5.57 item 37 | 12 Nov 2026 | Lite becomes the default tier once it has been measured; full stays the tier that does everything. A change that loses quality isn't kept, whatever it saves. |
| §5.57 item 38 | 12 Nov 2026 | Parked proposals are tested before they are added or dropped. |
| §5.57 item 39 | 12 Nov 2026 | Lite is every review's default unless the user asks for full; when a change looks sensitive or large, the plan suggests full and says why. |
| §5.57 item 40 | 14 Nov 2026 | A script checks each review for long passages copied from another review, and reviewers are told so. |
| §5.57 item 43 | 15 Nov 2026 | 5.8.1: every finding of the 5.8.0 self-review is fixed, with a fixed rule for two verdicts on one finding. |
| §5.57 item 44 | 15 Nov 2026 | Each reviewer claims its review before it starts. Writing outside its own space, or interfering with the checks, voids its votes; a read the guard blocks is only listed for the owner. |
| §5.57 item 48 | 17 Nov 2026 | A `mkdir` that makes nothing new, or only a folder on the way to the reviewer's own review, doesn't void a review. |
| §5.57 item 49 | 17 Nov 2026 | Tests that need the whole repository say they were skipped when only the plugin folder is present. |
| §5.57 item 50 | 18 Nov 2026 | 5.9.2 fixes the second code review's new findings, as a stated exception to the three-round limit. |
| §5.57 item 52 | 18 Nov 2026 | What a reviewer may do is judged by what changed on disk and by a command list kept as data; Claude Code's sandbox is offered where it runs, and the text rule stays as a backstop. |
| §5.57 item 53 | 18 Nov 2026 | A copy-check flag no longer makes a run DEGRADED: it is named for the owner in `counts.md` and never voids a review. |
| §5.57 item 54 | 18 Nov 2026 | The on-disk check catches honest mistakes and ordinary escapes, not deliberate tampering with Curmudgeon's own records; only an operating-system sandbox stops that. |
| §5.57 item 55 | 18 Nov 2026 | A recall drop between versions is tested side by side before a release, and the copy check gets a permanent fix. |
| §5.57 item 56 | 20 Nov 2026 | The copy check flags passages of 160 characters or more; the proctor's transcript check is the proof of a copy. |
| §5.57 item 57 | 20 Nov 2026 | 5.10.1 is measured with a smoke eval before it is merged. |
| §5.57 item 58 | 20 Nov 2026 | The dedup agent's cross-file hints are taken back out: they showed no measured gain. |
| §5.57 item 60 | 20 Nov 2026 | Milestone versions are compared on the same planted-bug suites, with every run's records kept. |
| §5.57 item 61 | 24 Nov 2026 | When several reviewers ran, a Low only one of them raised, with a quote that checked out, goes to one blind verifier and is kept only if it confirms (as a single-vote Medium, §5.57.6), instead of being dropped unchecked; and a reviewer is asked once, at its stop, to split a finding whose title joins two clauses if its parts need different fixes. |
| §5.57 item 63 | 24 Nov 2026 | The one-time question that asks a reviewer to split a two-part finding stays, after it was measured alone. |
| §5.57 item 64 | 24 Nov 2026 | A finding may list its parts, each with its own place, quote and failing case; the script splits them before counting votes. |
| §5.57 item 67 | 30 Nov 2026 | Fix first, one full review at the end: the planned permanent fixes (a proctor mark is never lost silently, one command runs every free check, the eval records the models a run used) are built with failing-first tests and reviewed together with 5.10.3 at the end. |
| §5.57 item 70 | 2 Dec 2026 | 5.10.4: the tally asks for a dedup pass only before one has run, a verifier's blocked command is listed for the owner as a reviewer's is, and each run starts with an empty stops folder (the last run's records are kept in its history). |
| §5.57 item 73 | 8 Dec 2026 | The held-out cases are real bugs from open-source projects, each kept with its source and licence, with plain Claude as a reference. |
| §5.57 item 81 | 10 Dec 2026 | Maximum effort is an option on top of the full tier, off unless the user asks for it by name. |
| §5.57 item 89 | 21 Dec 2026 | A cheaper lead: `begin` reviews an unchanged folder the first time, scripts do more of the setup, and the duplicate check starts only when there is something to merge; and the held-out set grows by the new bugs, with sources and licences recorded. |
| §5.57 item 94 | 22 Dec 2026 | Everything pinned moves to its latest version, and the built-in tools get their upgrades, before the next round of tests. |
| §5.57 item 96 | 23 Dec 2026 | The 17 real bugs collected for the 23 December tests join the held-out set, each with its source and licence. |
| §5.57 item 100 | 24 Dec 2026 | CI runs once for a pull request and once for a push to `main`, instead of twice for every pull request. |
| §5.57 item 101 | 24 Dec 2026 | Plain Claude is matched against the whole lite tier on Sonnet 5.6, on new bugs, with the same blind judges for both. |
| §5.57 item 102 | 26 Dec 2026 | The verifier's findings from that match are checked again with the whole project in view, and the README reports the match, including that lite isn't worth its extra cost on a single file. |
| §5.57 item 103 | 26 Dec 2026 | Plain Claude and the lite tier are matched again, on new bugs, with the whole project for both to read. |
| §5.57 item 104 | 28 Dec 2026 | The README reports that match, including that lite missed the bar set for it. |
| §5.57 item 105 | 31 Dec 2026 | 5.10.9: a BLOCK names what the verifier couldn't confirm (D31, first approved in item 87), a Low that names a line needs its quote, four hooks start no Python where they have nothing to do, CI gets an exit code, and the README claims only what each tier does. |

`§11` in `security_feed.py` is section 11 of the Semantic Versioning 2.0.0 specification, not a ruling.
