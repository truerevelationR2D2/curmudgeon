# Curmudgeon privacy policy

Last updated: 22 December 2026. This applies to Curmudgeon 5.4.0 and later, the free, open-source (MIT) review plugin for Claude Code at https://github.com/truerevelationR2D2/curmudgeon.

## What Curmudgeon collects

Nothing, for itself. It has no accounts, no telemetry, no analytics and no tracking, and its author runs no server for it to talk to. Everything it makes stays on your computer, in three places.

Review results go in the `.critic/` folder of the project you review. That covers findings, quoted lines of your code, screenshots of pages it checked, a run log (with tokens, passwords, keys and cookies masked) and token counts per agent. If your code contains personal data, the quoted lines and screenshots can contain it too. You can delete the folder at any time.

Only part of `.critic/` is git-ignored. Curmudgeon writes its own `.critic/.gitignore`, which covers the run log, the raw reviews and their history, briefs, verification packets and verdicts, the reviewers' scratch copies, restore copies, token counts, the recorded copy for the integrity check, and the proctor's and the hooks' records of each agent (`proctor/`, `stops/`, `verify-opened/`). Those records hold the paths of the reviewers' transcripts on your machine. The findings (`findings.jsonl`, `findings.sarif`), the teardown (`last-review.md`), the ledger of your rulings (`ledger.json`) and the scan's report and screenshots (`.critic/scan/`) are not ignored, so a `git add .` would commit them. If you don't want that, add `.critic/` to your project's own `.gitignore`.

Restore copies of the files it changes when you ask for fixes are kept in `.critic/restore/`, so a rollback is exact. They are private to you and no report ever reads them.

Your approvals, your consents and the settings for the optional security database (the folder you chose, the schedule and the size you signed off on) are kept in `~/.curmudgeon`, outside every project, so a repository can't ship one. `CURMUDGEON_STATE_DIR` and `CURMUDGEON_FEED_DIR` move them. The database itself is in the folder you picked.

Your conversation with Claude is handled by Claude Code and Anthropic under Anthropic's own terms. Curmudgeon doesn't read Claude's memory or chat history, and doesn't send your conversation anywhere.

## What can leave your computer, and only when you choose it

Curmudgeon makes no network call unless you switch on or ask for one of these features:

| Feature | When | What is sent | To whom | Their privacy policy |
|---|---|---|---|---|
| Local security database | Only after you say yes, pick a folder and sign off on the size; then on your chosen schedule | Size requests and downloads of public files. Nothing about your project is sent | OSV.dev bulk files on Google Cloud Storage (`storage.googleapis.com`), and CISA (`www.cisa.gov`) | Google: https://policies.google.com/privacy · CISA: https://www.cisa.gov/privacy-policy |
| Online dependency lookup | Only on a run with `--online`, after you agree on that run (`critic_ledger.py consent online`) | The names and versions of the packages in your lockfiles | The OSV API (`api.osv.dev`), run by Google | https://policies.google.com/privacy |
| Live website check | Only for a site listed in your project's `.critic/scope.json`, with the host typed again on that run | Ordinary page requests (GET, HEAD and OPTIONS only, up to a request cap), as a browser would make | The site you named | That site's own policy |
| Update check | Only when you type `/curmudgeon:check-updates` | One request for the plugin's public version file. Nothing about you or your project is sent, and nothing is downloaded | GitHub (`raw.githubusercontent.com`) | https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement |
| Outside reviewer | Only if you say yes, and only by your own hand | Whatever you copy and paste into another AI yourself. Curmudgeon never contacts another AI | The AI you choose | That service's own policy |

The README describes each of these under "What it runs, reads and sends" and "Security scan".

## Where the real boundary is

Curmudgeon's reviewers and verifiers are Claude agents that can run commands in their private copy of your project. Curmudgeon refuses the obvious network and install commands for them (`curl`, `wget`, `ssh`, `git fetch`/`push`, `npm install`, `pip install`, and Python or Node code that opens a connection). A live site, or a write to your local server, also needs your consent recorded for that run.

That is a tripwire, not a sandbox. A program determined to reach the network can find a way the check doesn't recognise. What actually limits any command is Claude Code's permission mode and the allow-list you set, so keep network commands on "ask" if that matters to you.

Keeping reviewers blind works the same way. Curmudgeon refuses the reads of its private records (`.critic/`, `~/.curmudgeon`) that it can recognise: written-out paths, wildcards, recursive searches, `../` climbs and listings from the top of the disk. Every way past it that someone finds gets patched, but a check that reads the text of commands can't promise to catch them all.

Claude Code's own sandbox (`sandbox.filesystem.denyRead`, on macOS, Linux and WSL2) is a boundary the operating system enforces. Each run checks whether it's on with one probe command that tries to read `.critic/`, and the report says os-enforced or tripwire-only. The probe is skipped, and the run recorded as tripwire-only, on native Windows (which has no such sandbox) and when none of Claude Code's settings files on your machine (yours, your organisation's, the project's and those in the folders above it) contains the word "sandbox". That word is all Curmudgeon looks for in them there; nothing from them is kept or printed. If it isn't on, Curmudgeon offers once to write the sandbox settings into this project's `.claude/settings.local.json`, and writes them only if you say yes. Those settings keep reviewers' commands out of `.critic/` and `~/.curmudgeon`, and Curmudgeon's own scripts keep working as before.

Behind both, the proctor reads each reviewer's own transcript on your machine when it finishes, and voids a review whose agent saw another reviewer's work or the scan. That check only reads, and nothing in it is sent anywhere.

## Retention

Curmudgeon keeps nothing anywhere but your computer. Files in `.critic/`, the restore copies, `~/.curmudgeon` and the security database stay until you delete them. Uninstalling the plugin removes its own data folder unless you choose to keep it. It doesn't remove `~/.curmudgeon` or the database folder you picked; those are yours to delete.

## Children

Curmudgeon is a developer tool. It is not intended for people under 18.

## Contact

For questions or concerns, open an issue at https://github.com/truerevelationR2D2/curmudgeon/issues. For a security problem, follow [SECURITY.md](https://github.com/truerevelationR2D2/curmudgeon/blob/main/SECURITY.md) instead, so it can be fixed before it's public.

## Changes

Changes to this policy are made in this file, and the repository's history shows every change. A change to what Curmudgeon sends, or where it sends it, is noted in the release notes.
