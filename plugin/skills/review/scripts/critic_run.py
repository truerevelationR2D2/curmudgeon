#!/usr/bin/env python3
"""One command for the scripted half of a Curmudgeon review (SC-31). It reads where the run stands, runs the next
scripted step itself, and prints what the lead must do next: which agents to start, with which files. The counting stays
in critic_merge.py and the ledger; the models still write the reviews, the dedup groups and the verdicts.

usage:
  critic_run.py begin [--audit | --fix] [--security] [--tier trivial|lite|full] [--max-effort] [--base GIT_REF] [--files PATH ...] [--intent TEXT] [--page PAGE]
        start a run (critic_ledger.py start) and map the change (critic_map.py), or the whole folder when git shows no
        change; run the scripted checks (with --page, print the command for them instead: a browser takes longer) and
        print the reviewers to start. --fix
        records a full-mode run (review and fix), so the stop gate holds open Critical and High findings to it.
        --security is the security scan mode (5.2): the tier's panel, security lenses and focus only, and the feed step
        --max-effort (off by default, full tier only; 03 §5.57 item 81) asks for the reviewers to run at maximum reasoning
        effort: about five times the reviewers' cost and time for a few more bugs found (README, "Maximum effort")
  critic_run.py plan [same arguments as begin]
        map the change and propose the job plan, starting nothing: with the user present, show it and take their answer,
        then begin (run report N8: begin starts the run, so a plan changed after it threw that run's work away)
  critic_run.py next [--apply-now] [--no-scan]
        look at the run and do the next step: the first tally, the tally with the dedup groups, or apply (the stop hook
        saves each verifier's verdicts in .critic/verdicts/); prints the next agents to start, or that the teardown can
        be written. Both tallies get the scan's report and the outside review when they exist (§5.56); the tally waits
        for this run's scan report, and --no-scan goes on without it, which marks the run DEGRADED
  critic_run.py status
        say where the run stands, change nothing
  critic_run.py probe
        the boundary check (the sandbox switch), step 1: run it as `cd <project> && <python> critic_run.py probe`, so
        Claude Code's sandbox, when it is on, applies to it as it does to every reviewer command. It tries to read a
        token in .critic/ and prints one code (SAW <hash>, MISSING or REFUSED)
  critic_run.py boundary-record CODE
        step 2, without a cd: checks the probe's code against the token and records os-enforced or tripwire-only in
        .critic/boundary.json (once per run)
  critic_run.py boundary-settings
        print the Claude Code settings that make the sandbox the reviewers' boundary, and why
  critic_run.py early
        the scripted checks' FAIL rows, as soon as the background scan has written its report (SC-80, fastest results
        first): show them to the user while the reviewers work; they are scripted, not yet reviewed, and the teardown
        repeats them. Prints each scan report once; `next` prints it too if nobody has yet

Steps it never takes: starting agents (only the lead can), writing a review or a verdict, or deciding anything a model
decides. Each script it runs is logged in .critic/runlog.jsonl like any other."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import utf8io  # UTF-8 output on Windows too (03 §5.57 item 20)
import json, os, pathlib, subprocess, sys, re, time
from critic_findings import verifier_batches  # one rule for critic_run next and the variant hunt (Qodo on PR #14)
import safegit  # git without the repository's own commands (03 §5.57 review)

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(os.environ.get("CRITIC_ROOT") or __import__("projroot").project_of(os.getcwd())).resolve(); D = ROOT / ".critic"
REVIEWERS = {"trivial": ["A"], "lite": ["A"], "full": ["A", "B", "C"]}
from critic_findings import VERIFY_BATCH, py_cmd, sh_path, log_run, kill_tree  # packets per verifier agent (03 §5.37); defined once, beside verifier_batches
FORCE = False  # next --apply-now: apply with the verdicts there are (a finding with no verdict stays at lower confidence, except single-vote Mediums and Lows and outside-only findings, which are left out)

def sh(script, *a):
    r = subprocess.run([sys.executable, str(HERE / script), *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    sys.stdout.write(r.stdout); sys.stderr.write(r.stderr)
    log_run(ROOT, "exit", f"(exit {r.returncode}) {script} {' '.join(a)}")  # the code first, so a long command line never cuts it off (self-review)  # P8: a crash or a refusal no longer looks like a run that worked
    if r.returncode not in (0, 3): sys.exit(f"critic_run: {script} {' '.join(a)} failed (exit {r.returncode}); fix that, then run next again")
    return r

def ledger():
    try: return json.loads((D / "ledger.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): return {}

def mtime(p): return p.stat().st_mtime if p.exists() else 0

SCAN, OUTSIDE, NO_SCAN = D / "scan" / "report.json", D / "outside" / "outside-review.json", D / "scan-skipped"

def chosen_tier(tier, why="the owner's choice"):
    """The change map shows the tier in force: when the owner chose a different one, both (run report N6: it kept saying
    trivial after begin --tier full, while the plan and briefs said full)."""
    try:
        cmj = json.loads((D / "change-map.json").read_text(encoding="utf-8"))
        mapped = cmj.get("tier")
        if not mapped or mapped == tier or (D / "change-map.json").is_symlink() or (D / "change-map.md").is_symlink(): return
        cmj["tier"], cmj["mapped_tier"] = tier, mapped
        (D / "change-map.json").write_text(json.dumps(cmj) + "\n", encoding="utf-8")
        md = (D / "change-map.md").read_text(encoding="utf-8")
        (D / "change-map.md").write_text(md.replace(f"**Tier: {mapped}**", f"**Tier: {tier}** (mapped {mapped}; run at {tier}: {why})", 1), encoding="utf-8")
    except (OSError, ValueError, AttributeError): pass

def scan_cmd(sec=None):
    """The scan command for this run, as begin prints it: limited to the change's files (scan-only.txt) and to security in
    the security scan mode, so a scan started later (a new round) covers the same ground (§5.56 round 3). Every path is
    the project's own, in full, so it runs the same from whatever folder the shell is in (run report N1)."""
    only = f" --only {sh_path(D / 'scan-only.txt')}" if (D / "scan-only.txt").is_file() and not (D / "scan-only.txt").is_symlink() else ""
    if sec is None:
        try: sec = json.loads((D / "focus.json").read_text(encoding="utf-8")).get("focus") == "security" if (D / "focus.json").is_file() else False
        except (OSError, ValueError): sec = False
    r = sh_path(ROOT)
    return f"{py_cmd(HERE / 'critic_scan.py')} {r} --root {r}{only}{' --focus security' if sec else ''}"

SCAN_WAIT = 60  # seconds begin waits for the scripted checks (about 1 on a small project); past that they go to the background

def run_scan(security, started):
    """Run the scripted checks inside begin (03 §5.57 item 89), so the lead needs no request for them. Returns "" when
    this run's report was written, else why it wasn't: begin then prints the command for the lead to run."""
    a = [str(ROOT), "--root", str(ROOT)]
    if (D / "scan-only.txt").is_file() and not (D / "scan-only.txt").is_symlink(): a += ["--only", str(D / "scan-only.txt")]
    if security: a += ["--focus", "security"]
    kw = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    p = subprocess.Popen([sys.executable, str(HERE / "critic_scan.py"), *a], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", **kw)
    try: err = p.communicate(timeout=SCAN_WAIT)[1]
    except subprocess.TimeoutExpired:
        kill_tree(p)
        try: p.communicate(timeout=10)
        except (subprocess.TimeoutExpired, ValueError): pass  # something it started still holds the pipe: never wait for it
        log_run(ROOT, "exit", f"(stopped after {SCAN_WAIT} s) critic_scan.py {' '.join(a)}")
        return f"they need more than {SCAN_WAIT} seconds here"
    log_run(ROOT, "exit", f"(exit {p.returncode}) critic_scan.py {' '.join(a)}")
    if is_fresh(SCAN, started): return ""
    return f"they wrote no report (exit {p.returncode}{': ' + err.strip().splitlines()[-1][:200] if err.strip() else ''})"

def is_fresh(p, started): return p.is_file() and not p.is_symlink() and mtime(p) >= started

def tally_extra(started, reviews=()):
    """What a tally gets besides the reviews (§5.56): the scan's FAILs and the outside review, when this run has them,
    and the dedup agent's groups when they were made for these reviews. A scan or an outside answer that arrives after
    the dedup step reruns the tally; without the groups that rerun would drop every issue the dedup agent merged."""
    extra = ["--scan", SCAN.relative_to(ROOT).as_posix()] if is_fresh(SCAN, started) else ["--no-scan"]
    extra += ["--outside", OUTSIDE.relative_to(ROOT).as_posix()] if is_fresh(OUTSIDE, started) else []
    G = D / "groups.json"
    if is_fresh(G, started) and reviews and mtime(G) >= max(mtime(p) for p in reviews): extra += ["--groups", G.relative_to(ROOT).as_posix()]
    return extra

def state():
    L = ledger(); tier = L.get("tier") or "full"
    started = L.get("started_at") or 0
    if not started or mtime(D / "last-review.md") >= started: return "idle", L, tier, []
    if any(isinstance(a, dict) and a.get("run") == L.get("run") for a in L.get("aborted") or []): return "stopped", L, tier, []  # the owner stopped it (critic_ledger.py abort)
    letters = REVIEWERS.get(tier, REVIEWERS["full"])
    from critic_findings import boundary_mode
    if boundary_mode(ROOT) == "require" and (boundary(started) or {}).get("result") != "os-enforced": return "boundary", L, tier, []  # the owner requires the OS boundary: no reviewer starts without it
    reviews = [D / "reviews" / f"review-{x}.json" for x in letters]
    have = [p for p in reviews if p.exists() and mtime(p) >= started - 2]
    if len(have) < len(reviews): return "reviewing", L, tier, [p for p in reviews if p not in have]
    tally, groups = D / "tally.json", D / "groups.json"
    if not is_fresh(SCAN, started) and not is_fresh(NO_SCAN, started): return "scan", L, tier, []  # scanner FAILs are findings: never tally without them unless told to
    inputs = reviews + [p for p in (SCAN, OUTSIDE) if is_fresh(p, started)]
    if mtime(tally) < max(mtime(p) for p in inputs): return "tally", L, tier, reviews
    cands = D / "dedup-candidates.json"
    try: listed = json.loads(cands.read_text(encoding="utf-8") or "{}").get("findings_by_file") or {} if cands.exists() and mtime(cands) >= started else {}
    except (OSError, ValueError): listed = {}
    try: can_merge = json.loads(tally.read_text(encoding="utf-8")).get("dedup_can_merge", True)
    except (OSError, ValueError, AttributeError): can_merge = True
    need_dedup = can_merge is not False and sum(len(v) for v in listed.values()) > 1  # the merge script's own rules: one issue has nothing to group with, and one source's findings are never merged
    newest_review = max(mtime(p) for p in reviews + ([OUTSIDE] if is_fresh(OUTSIDE, started) else []))  # a late outside answer brings new candidates: the dedup agent judges them too (SKILL.md 3b)
    if need_dedup and mtime(groups) < newest_review: return "dedup", L, tier, [cands]  # tally rewrites the candidates every time, so the groups are judged against the reviews
    if need_dedup and mtime(tally) < mtime(groups): return "tally-groups", L, tier, reviews
    verdicts = sorted((D / "verdicts").glob("*.json")) if (D / "verdicts").is_dir() else []
    fresh = [v for v in verdicts if mtime(v) >= mtime(tally)]  # a verdict file older than this tally is from an earlier one: never applied
    packets = sorted((D / "verify").glob("*.json")) if (D / "verify").is_dir() else []
    covered = set()
    for v in fresh:
        try: rows = json.loads(v.read_text(encoding="utf-8"))
        except (OSError, ValueError): continue
        covered |= {str(r.get("id")) for r in (rows if isinstance(rows, list) else [rows]) if isinstance(r, dict)}
    try: t = json.loads(tally.read_text(encoding="utf-8"))
    except (OSError, ValueError): t = {}
    contested = {str(f.get("id")) for f in t.get("contested", []) if isinstance(f, dict)}
    found = {str(f.get("id")): f for f in t.get("kept", []) + t.get("contested", []) if isinstance(f, dict)}
    from critic_findings import verdict_required
    def wanted(p):  # the review skill's step 4.2: what each tier verifies (one rule, shared with apply)
        return p.stem not in found or verdict_required(tier, found[p.stem], p.stem in contested)
    missing = [p for p in packets if p.stem not in covered and wanted(p)]
    if missing and not FORCE: return "verify", L, tier, missing
    if mtime(D / "findings.jsonl") < max([mtime(tally)] + [mtime(v) for v in fresh]): return "apply", L, tier, fresh
    if tier == "full":  # SKILL.md step 4.5, the variant hunt: the full tier runs it before the teardown (ultimate audit Q07)
        try: rows = [json.loads(x) for x in (D / "findings.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        except (OSError, ValueError): rows = []
        if any(isinstance(f, dict) and f.get("impact") in ("Critical", "High") and f.get("confidence") in ("confirmed", "likely") for f in rows):
            found_mark = D / "variants-found.json"
            if mtime(found_mark) < mtime(D / "findings.jsonl"): return "variants-find", L, tier, []
            vpk = sorted((D / "verify-variants").glob("*.json")) if (D / "verify-variants").is_dir() else []
            vv = [v for v in (sorted((D / "verdicts-variants").glob("*.json")) if (D / "verdicts-variants").is_dir() else []) if mtime(v) >= mtime(found_mark)]
            got = set()
            for v in vv:
                try: rr = json.loads(v.read_text(encoding="utf-8"))
                except (OSError, ValueError): continue
                got |= {str(r.get("id")) for r in (rr if isinstance(rr, list) else [rr]) if isinstance(r, dict)}
            vmiss = [p for p in vpk if p.stem not in got]
            if vmiss and not FORCE: return "variants-verify", L, tier, vmiss
            if vpk and mtime(D / "variants.md") < max([mtime(found_mark)] + [mtime(v) for v in vv]): return "variants-apply", L, tier, vv
    return "teardown", L, tier, []

def early(force=False):
    """The scan's FAIL rows, once per scan report (SC-80). Returns True when it printed something."""
    rp = D / "scan" / "report.json"; mark = D / "early-shown"
    L = ledger(); started = L.get("started_at") or 0
    if not rp.is_file() or mtime(rp) < started: return False
    try: shown = float(mark.read_text(encoding="utf-8").strip() or 0)
    except (OSError, ValueError): shown = 0
    if not force and shown >= mtime(rp): return False
    try: j = json.loads(rp.read_text(encoding="utf-8"))
    except (OSError, ValueError): return False
    fails = [x for x in j.get("findings", []) if x.get("sev") == "FAIL"]
    deg = j.get("degraded") or []
    print(f"early results (scripted checks, not yet reviewed; the teardown repeats them): {len(fails)} FAIL" + (f"; could not run: {', '.join(deg)}" if deg else ""))
    for x in fails[:10]: print(f"  - {x.get('id', '')} {x.get('where', '')}: {x.get('what', '')}")
    if len(fails) > 10: print(f"  - and {len(fails) - 10} more in .critic/scan/report.md")
    if not mark.is_symlink(): mark.write_text(str(mtime(rp)) + "\n", encoding="utf-8")
    return True

def max_effort_tier(rest, audit=False):
    """--max-effort (03 §5.57 item 81) is an option on top of the full tier, off by default: with no --tier it means full,
    and with another tier it is refused, so nobody pays maximum effort for a one-reviewer run by mistake. Returns the
    arguments without it (with --tier full added when it was missing) and whether it was asked for."""
    if "--max-effort" not in rest: return rest, False
    rest = [x for x in rest if x != "--max-effort"]
    eq = [x for x in rest if x.startswith("--tier=")]
    if eq: sys.exit(f"critic_run: write the tier as two words with --max-effort (--tier full), not {eq[0]}")  # never read past, so a lighter tier asked that way can't run full at maximum effort (blind review)
    if "--tier" in rest and (rest.index("--tier") + 1 >= len(rest) or rest[rest.index("--tier") + 1].startswith("-")):
        sys.exit("critic_run: --tier needs a value (full, with --max-effort)")
    tier = rest[rest.index("--tier") + 1] if "--tier" in rest else ""
    if tier and tier != "full": sys.exit(f"critic_run: --max-effort is an option on top of the full tier, not {tier}: drop --tier {tier}, or use --tier full")
    if not tier and not audit: rest = rest + ["--tier", "full"]
    return rest, True

def reviewer_effort():
    """'max' when this run's owner asked for maximum effort (critic_run.py begin --max-effort), else ''."""
    ef = D / "effort.json"
    if ef.is_symlink() or not ef.is_file(): return ""
    try: return "max" if json.loads(ef.read_text(encoding="utf-8")).get("reviewer_effort") == "max" else ""
    except (OSError, ValueError, AttributeError): return ""

def say_next(st, tier, items):
    rel = lambda p: p.relative_to(ROOT).as_posix()
    if st == "scan":
        print(f"next: the scripted checks have not written a report for this run (or round) yet. If the background scan is running, wait for it; if none was started "
              f"(a new round, say), run it now: {scan_cmd()} Then run critic_run.py next again. "
              "Only if it can't run at all: critic_run.py next --no-scan goes on without it, and the counts say the run is DEGRADED.")
    elif st == "reviewing" and not briefs_ready(ledger(), [p.stem[-1] for p in items]):  # 10 Nov run report, runs 5 and 7: round 2 was never re-reviewed
        L = ledger(); letters = ",".join(REVIEWERS.get(tier, REVIEWERS["full"]))
        print(f"next: review round {L.get('round', 1)} needs fresh blind reviewers on the fix (SKILL.md step 8.4), and their briefs aren't written yet. "
              f"Map what the fix changed: {py_cmd(HERE / 'critic_map.py')} --base <the commit before the fix> (or --files <the files it changed>); "
              f"then write the briefs: {py_cmd(HERE / 'critic_brief.py')} --letters {letters}; run the scan again: {scan_cmd()}; then critic_run.py next starts the reviewers.")
    elif st == "reviewing":
        print(f"next: start {len(items)} curmudgeon:curmudgeon-reviewer agent(s) by name (never a fork), blind, one per letter: "
              + ", ".join(p.stem[-1] for p in items) + ". Give each the text of its brief, unchanged, as its prompt: " + ", ".join(f".critic/briefs/brief-{p.stem[-1]}.md" for p in items) + ". Each writes " + ", ".join(rel(p) for p in items) + "."
              + (" The owner asked for maximum effort: start each reviewer with the Agent tool's effort parameter set to \"max\" (Claude Code 2.1.292 or later; "
                 "if the tool has no effort parameter, say so in the teardown's Not checked line and run them as usual)." if reviewer_effort() == "max" else ""))
    elif st == "dedup": print(f"next: start curmudgeon:curmudgeon-dedup on {rel(items[0])}; it writes .critic/groups.json. Then run critic_run.py next.")
    elif st == "verify":
        batches = verifier_batches(items, tier)
        print(f"next: start {len(batches)} curmudgeon:curmudgeon-verifier agent(s), blind, on these packets without a verdict yet (each verifier's ```json verdict list is saved in .critic/verdicts/ by the stop hook, unchanged; don't copy verdicts yourself); "
              "then critic_run.py next. If a verifier can't answer, critic_run.py next --apply-now applies what there is (a finding with no verdict stays at lower confidence, except one reviewer's Medium or Low and an outside-only finding, which are left out):")
        for i, b in enumerate(batches, 1): print(f"  verifier {i}: " + " ".join(rel(p) for p in b))
    elif st == "variants-find":
        print("next: the full tier's variant hunt (SKILL.md step 4.5): run critic_variants.py find, then critic_run.py next.")
    elif st == "variants-verify":
        batches = verifier_batches(items, tier)
        print(f"next: start {len(batches)} curmudgeon:curmudgeon-verifier agent(s), blind, on these variant packets (the stop hook saves each verdict list in .critic/verdicts-variants/; don't copy verdicts yourself); then critic_run.py next:")
        for i, b in enumerate(batches, 1): print(f"  verifier {i}: " + " ".join(rel(p) for p in b))
    elif st == "variants-apply":
        files = " ".join(rel(p) for p in items)
        if files: print(f"next: critic_variants.py apply {files}, then critic_run.py next. Confirmed variants go in the teardown's own section, from .critic/variants.md.")
        else: print("next: no variant verdicts came back. Run critic_variants.py apply with no files (every variant is listed as not verified), then critic_run.py next.")
    elif st == "teardown":
        print("next: write the teardown from .critic/counts.md (references/output-contract.md), save .critic/last-review.md, then critic_ledger.py stamp <payload>.")
    elif st == "boundary":
        b = boundary(ledger().get("started_at") or 0)
        print(("next: the owner requires the OS boundary (critic_ledger.py boundary require) and " + (f"the check says {b['result']}: {b['why']}. " if b else "it hasn't been checked for this run. ")
               + f"Check it: cd {sh_path(ROOT)} && {py_cmd(HERE / 'critic_run.py')} probe, then the boundary-record command it prints. If it isn't os-enforced, show the user critic_run.py boundary-settings and stop: no reviewer starts until it is."))
    elif st == "idle": print("next: no run is active; critic_run.py begin starts one.")
    elif st == "stopped": print("next: the owner stopped this run (critic_ledger.py abort), so nothing more runs in it; critic_run.py begin starts a new one.")

PROBE, BOUNDARY = D / "proctor" / "probe.txt", D / "boundary.json"

def probe(path=None):
    """Try to read the probe token the way a reviewer's command would, and say what happened, as one code for the lead
    to record: SAW <hash> (the read worked), MISSING (the file looked absent: on Linux and WSL2 the sandbox covers a
    denied folder with an empty one) or REFUSED (the read was refused). It writes nothing: what a sandboxed command
    writes in .critic/ may not last (5.6.0 blind round)."""
    path = pathlib.Path(path or PROBE)
    try: return "SAW " + __import__("hashlib").sha256(path.read_bytes()).hexdigest()[:16]
    except FileNotFoundError: return "MISSING"
    except OSError: return "REFUSED"

def sandbox_may_be_on():
    """False only when Claude Code's sandbox can't cover a command here, as far as this script can see: native Windows has
    none, and elsewhere no Claude Code settings file on this machine mentions a sandbox. A file that can't be read, or
    that says the word at all, means maybe, so the probe decides. A sandbox switched on where this can't see it (settings
    sent from a server, say) is then recorded as tripwire-only: that claims less than is true, never more."""
    if os.name == "nt": return False
    home = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR") or pathlib.Path.home() / ".claude")
    managed = pathlib.Path("/Library/Application Support/ClaudeCode" if sys.platform == "darwin" else "/etc/claude-code")
    files = [home / "settings.json", home / "settings.local.json", home / "remote-settings.json", managed / "managed-settings.json"]
    for d in {ROOT, pathlib.Path.cwd(), *ROOT.parents}: files += [d / ".claude" / "settings.json", d / ".claude" / "settings.local.json"]
    try: files += sorted((managed / "managed-settings.d").glob("*.json"))
    except OSError: return True
    for f in files:
        try:
            if "sandbox" in f.read_text(encoding="utf-8", errors="replace").lower(): return True
        except (FileNotFoundError, NotADirectoryError): continue
        except OSError: return True
    return False

def record_unprobed():
    """This run's boundary record when no sandbox can be on: tripwire-only, and it says it wasn't probed."""
    if BOUNDARY.is_symlink(): return None
    why = ("only Curmudgeon's guard keeps reviewers out: " + ("native Windows has no Claude Code sandbox (WSL2 has one)" if os.name == "nt" else "no Claude Code settings file here mentions a sandbox, so it wasn't probed"))
    rec = {"result": "tripwire-only", "why": why, "at": time.time(), "platform": sys.platform, "probed": False}
    BOUNDARY.write_text(json.dumps(rec) + "\n", encoding="utf-8"); return rec

def record_boundary(code):
    """Turn the probe's code into this run's boundary record, outside the sandbox, against the token begin wrote. Only
    the token's own hash means tripwire-only; MISSING or REFUSED while the token is there means os-enforced. One record
    per run: a tripwire-only result can't be replaced by os-enforced in the same run (5.6.0 blind round)."""
    import hashlib
    if not PROBE.is_file() or PROBE.is_symlink(): return None, "there is no probe token for this run: run critic_run.py begin"
    want = "SAW " + hashlib.sha256(PROBE.read_bytes()).hexdigest()[:16]
    if code == want: result, why = "tripwire-only", "a command could read .critic/: only Curmudgeon's guard keeps reviewers out" + (" (native Windows: Claude Code has no sandbox there; WSL2 has one)" if os.name == "nt" else "")
    elif code in ("MISSING", "REFUSED"): result, why = "os-enforced", "a command inside Claude Code's sandbox couldn't read .critic/ (" + ("the folder looked empty" if code == "MISSING" else "the read was refused") + ")"
    else: return None, f"{code!r} is not what the probe printed for this run's token"
    old = boundary(ledger().get("started_at") or 0)
    if old and old.get("result") != result: return None, f"this run's boundary is already recorded as {old['result']}; a new run checks it again"
    if BOUNDARY.is_symlink(): return None, ".critic/boundary.json is a link; refusing"
    rec = {"result": result, "why": why, "at": time.time(), "platform": sys.platform}
    BOUNDARY.write_text(json.dumps(rec) + "\n", encoding="utf-8"); return rec, ""

def boundary(started):
    """The boundary record for this run, or None."""
    try: return json.loads(BOUNDARY.read_text(encoding="utf-8")) if is_fresh(BOUNDARY, started) else None
    except (OSError, ValueError): return None

def stopped_run():
    """The run in the ledger, when the owner stopped it (critic_ledger.py abort): its number, start time and files."""
    L = ledger()
    if not L.get("run") or not any(isinstance(a, dict) and a.get("run") == L.get("run") for a in L.get("aborted") or []): return None
    try: files = json.loads((D / "change-map.json").read_text(encoding="utf-8")).get("files") or [] if (D / "change-map.json").is_file() and not (D / "change-map.json").is_symlink() else []
    except (OSError, ValueError, AttributeError): files = []
    return {"run": L.get("run"), "started": L.get("started_at") or 0, "files": sorted(str(f) for f in files)}

def carry_outside(before, files):
    """P15 carry-over (03 §5.57 item 34): a run stopped and begun again on the same files is the same review, so an
    outside answer already loaded for the stopped run counts in this one too, without asking the user again. Only from
    the run directly before, only when it was stopped, and only for exactly the same files."""
    if not before or not files or before["files"] != sorted(files): return
    if not OUTSIDE.is_file() or OUTSIDE.is_symlink() or mtime(OUTSIDE) < before["started"]: return
    try: os.utime(OUTSIDE, None)  # loaded for this run now: tally_extra takes only an answer at least as new as the run
    except OSError: return
    print(f"carried over the outside reviewer's answer loaded in stopped run {before['run']} (same files, so the same review): it counts in this run's tally")

def briefs_ready(L, letters):
    """True when every reviewer's brief for this run or round is there: a new run or round moves the earlier briefs to
    .critic/history/ (critic_ledger.py), begin writes the run's, and a round needs its own."""
    return all((D / "briefs" / f"brief-{x}.md").is_file() and not (D / "briefs" / f"brief-{x}.md").is_symlink() for x in letters)

def map_arguments(rest):
    """critic_map.py's arguments from begin's or plan's: without --tier and --page (theirs, not the map's), and with the
    whole folder as the payload when git shows no change (it used to stop there and need a second begin)."""
    if "--page" in rest and (rest.index("--page") + 1 >= len(rest) or rest[rest.index("--page") + 1].startswith("--")): sys.exit("critic_run: --page needs a page")
    return [x for i, x in enumerate(rest) if not (x in ("--tier", "--page") or (i and rest[i - 1] in ("--tier", "--page")))] + ["--whole-if-unchanged"]

def main(a):
    if not a or a[0] in ("-h", "--help"): print(__doc__); return 0
    cmd, rest = a[0], a[1:]
    if cmd == "probe":  # inside the sandbox .critic/ can't even be looked at (macOS refuses the stat), so only the copy check runs here (5.6.0 blind round)
        from critic_findings import in_scratch
        if in_scratch(): print("critic: refusing to run from inside an agent's workspace (.critic/scratch): the lead checks the boundary, never a reviewer", file=sys.stderr); return 2
    if cmd in ("plan", "begin", "next", "early", "status", "boundary-record"):  # early and status too: they show the scan's FAIL rows, which a reviewer in its copy must never read (self-review)
        from critic_findings import refuse_linked_state; refuse_linked_state(ROOT)
    if cmd == "plan":  # run report N8: the plan before anything starts, so the owner's answer can still change it
        security = "--security" in rest; audit = "--audit" in rest
        rest, _max = max_effort_tier([x for x in rest if x not in ("--audit", "--fix", "--security")], audit)
        D.mkdir(parents=True, exist_ok=True); fp = D / "focus.json"
        touched = [fp] + [D / x for x in ("change-map.json", "change-map.md", "plan.json")]
        if any(p.is_symlink() for p in touched): sys.exit("critic_run: a .critic file plan would write is a link; refusing")
        kept = {p: (p.read_bytes() if p.is_file() else None) for p in touched}
        if security: fp.write_text(json.dumps({"focus": "security"}) + "\n", encoding="utf-8")
        elif fp.exists(): fp.unlink()
        tier = rest[rest.index("--tier") + 1] if "--tier" in rest and rest.index("--tier") + 1 < len(rest) else ""
        try:
            sh("critic_map.py", *map_arguments(rest))
            sh("critic_plan.py", *(["--tier", "full"] if audit else (["--tier", tier] if tier else [])))  # an audit runs at full (self-review: plan proposed another tier)
        finally:  # the plan is printed, then every file it wrote is put back: it changes nothing a run in progress reads (5.4.0 blind round)
            for p, data in kept.items():
                try:
                    if data is None: p.unlink(missing_ok=True)
                    elif not p.is_symlink(): p.write_bytes(data)
                except OSError: pass
        print("plan only: no run was started and no agent should start yet. Show the user the plan in two lines and let them "
              "change it; then run critic_run.py begin with the same arguments (plus --tier <their choice> if they changed it).")
        return 0
    if cmd == "begin":
        audit = "--audit" in rest; fix = "--fix" in rest and not audit; security = "--security" in rest
        replace = "--replace" in rest
        rest, max_effort = max_effort_tier([x for x in rest if x not in ("--audit", "--fix", "--security", "--replace")], audit)
        map_args = map_arguments(rest); page = rest[rest.index("--page") + 1] if "--page" in rest else ""  # a --page with no page stops here, before anything is written
        if not replace:  # before anything is written: a second session on one checkout stops here, not half way (SC-84)
            import critic_ledger as _cl
            live = _cl.live_agents(ledger())
            if live: sys.exit(f"critic_run: run {ledger().get('run')} is still in progress in this folder: {live}. Wait for it, stop it with "
                              "`critic_ledger.py abort \"<why>\"`, or begin anyway with --replace.")
        D.mkdir(parents=True, exist_ok=True); fp = D / "focus.json"
        if fp.is_symlink(): sys.exit("critic_run: .critic/focus.json is a link; refusing")
        if security: fp.write_text(json.dumps({"focus": "security"}) + "\n", encoding="utf-8")
        elif fp.exists(): fp.unlink()  # a plain run never inherits an earlier run's focus
        ef = D / "effort.json"
        if ef.is_symlink(): sys.exit("critic_run: .critic/effort.json is a link; refusing")
        if max_effort: ef.write_text(json.dumps({"reviewer_effort": "max"}) + "\n", encoding="utf-8")
        elif ef.exists(): ef.unlink()  # nor an earlier run's maximum effort: the option is asked for per run
        tier = rest[rest.index("--tier") + 1] if "--tier" in rest and rest.index("--tier") + 1 < len(rest) else ""
        asked_tier = "audit" if audit else (tier or "")  # the change map names the owner's choice only when they made one (5.4.0 blind round)
        if audit:
            tier = "full"
            mine = D / "audit-owner.json"  # written by an earlier begin --audit here: that ledger is ours, unless the repository shipped the marker
            shipped = safegit.run(["ls-files", "--error-unmatch", ".critic/audit-owner.json"], cwd=ROOT, capture_output=True).returncode == 0
            ours = mine.is_file() and not mine.is_symlink() and not shipped
            foreign = [n for n in ("ledger.json", "ledger.md", "decisions.md", "scope.json") if (D / n).is_file()] if not ours else []
            if foreign:  # the audited repository's own records are its owner's, not the auditor's: never their decisions, rulings or scope
                aside = D / "history" / ("audited-repo-" + time.strftime("%Y%m%d-%H%M%S")); aside.mkdir(parents=True, exist_ok=True)
                for n in foreign: (D / n).rename(aside / n)
                print(f"set aside the audited repository's own {', '.join(foreign)} (moved to {aside.relative_to(ROOT)}): its decisions, false-positive rulings and scope are its owner's, not yours. Write your own .critic/scope.json for any live checks.")
            D.mkdir(parents=True, exist_ok=True); mine.write_text(json.dumps({"audit_started": time.strftime("%Y-%m-%d %H:%M:%S")}) + "\n", encoding="utf-8")
            print("audit mode (someone else's system): audit, not repair; nothing is changed. Rules of engagement:")
            print("  - active checks beyond this computer only for origins in .critic/scope.json, confirmed per run with --allow-live HOST" + (" (scope.json present)" if (D / "scope.json").is_file() else " (no scope.json: nothing beyond this computer is loaded)"))
            print("  - every requirement is stated (with its file:line) or inferred (capped at Medium)")
            print("  - findings carry difficulty, an exploit scenario, a short-term and a long-term fix")
            if (ROOT / ".mcp.json").is_file():
                print("  - WARNING: this repository ships .mcp.json. Its servers start without a prompt in claude -p, SDK and cloud runs: "
                      "audit it with --strict-mcp-config, or block them with disabledMcpjsonServers, before running anything headless here.")
        before = stopped_run()  # P15 carry-over: read before critic_map rewrites the change map and the ledger starts a new run
        sh("critic_map.py", *map_args)
        sh("critic_plan.py", *(["--tier", tier] if tier else []))  # SC-69: the job plan (tier, agents, lenses, expected cost), showing the tier in force
        if not tier:
            try: tier = json.loads((D / "plan.json").read_text(encoding="utf-8")).get("tier") or "full"
            except (OSError, ValueError): tier = "full"
        chosen_tier(tier, "audit mode" if audit else ("the owner's choice" if asked_tier else "the job plan's choice"))
        from critic_findings import files_key
        cm_files = [str(f) for f in ((json.loads((D / "change-map.json").read_text(encoding="utf-8")) if (D / "change-map.json").is_file() else {}).get("files") or [])]
        key = files_key(cm_files) if cm_files else ""
        sh("critic_ledger.py", "start", "audit" if audit else ("full" if fix else "review"), "--tier", tier,
           *(["--files-key", key] if key else []), *(["--owner-tier"] if asked_tier and not audit else []), *(["--replace"] if replace else []))
        carry_outside(before, cm_files)
        sh("critic_brief.py", "--letters", ",".join(REVIEWERS.get(tier, REVIEWERS["full"])))
        cmj = json.loads((D / "change-map.json").read_text(encoding="utf-8")) if (D / "change-map.json").exists() else {}
        files = [str(f) for f in (cmj.get("files") or [])]
        if cmj.get("deleted"):  # a deletion: scan the callers it may have broken too, with or without other changes (Qodo on #17 and #20)
            files = sorted(set(files) | {u for k, v in (cmj.get("radius") or {}).items() if k.partition(": ")[0] in cmj["deleted"] for u in v})
        only = ""
        if files and not (D / "scan-only.txt").is_symlink():
            (D / "scan-only.txt").write_text("\n".join(files) + "\n", encoding="utf-8"); only = " --only .critic/scan-only.txt"
        elif not (D / "scan-only.txt").is_symlink():
            if cmj.get("deleted") and not cmj.get("files"): (D / "scan-only.txt").write_text("", encoding="utf-8"); only = " --only .critic/scan-only.txt"  # a deletion nothing calls: scan nothing, never the whole project (Qodo on #18)
            else: (D / "scan-only.txt").unlink(missing_ok=True)  # never an earlier run's list
        if security:
            r = subprocess.run([sys.executable, str(HERE / "security_feed.py"), "status"], capture_output=True, text=True, encoding="utf-8", errors="replace")
            print(r.stdout.strip().splitlines()[0] if r.stdout.strip() else "security feed: status unreadable")
            print(f"  feed step (03 §5.38, §5.40), only if it says never switched on and the user is present; never ask unattended (it stays off): "
                  f"1. ask once, default off: \"Build a local security database (OSV and CISA's exploited list) so dependency checks send nothing about your project?\" No: {py_cmd(HERE / 'security_feed.py')} set --cadence off. "
                  f"2. {py_cmd(HERE / 'security_feed.py')} pick-folder opens a folder window (prints the path; NO_WINDOW means ask for the full path instead). "
                  f"3. {py_cmd(HERE / 'security_feed.py')} estimate --folder <folder> (a size-only request to each source) and show the user the estimate. "
                  f"4. ask them to sign off on that size and pick a schedule (daily, weekly, biweekly, monthly). "
                  f"5. {py_cmd(HERE / 'security_feed.py')} set --cadence <schedule> --folder <folder> --signed-off <bytes>, then {py_cmd(HERE / 'security_feed.py')} update. "
                  f"If it is already on and due: {py_cmd(HERE / 'security_feed.py')} update (exit 5 means the database grew past the signed-off size: show the new estimate and ask again)")
        from critic_findings import boundary_mode
        if boundary_mode(ROOT) != "off" and not PROBE.parent.is_symlink():  # the sandbox switch: one token to try to read, from a command the sandbox covers
            import secrets, shutil; PROBE.parent.mkdir(parents=True, exist_ok=True)
            if PROBE.is_symlink() or (PROBE.exists() and not PROBE.is_file()):  # never a folder or a link a repository shipped (5.6.0 blind round)
                shutil.rmtree(PROBE, ignore_errors=True) if PROBE.is_dir() and not PROBE.is_symlink() else PROBE.unlink()
            PROBE.write_text(secrets.token_hex(16) + "\n", encoding="utf-8")
            rec = record_unprobed() if boundary_mode(ROOT) == "auto" and not sandbox_may_be_on() else None
            if rec: print(f"boundary: {rec['result']} ({rec['why']})")
            else: print(f"boundary check, now, in two commands. First, exactly as written (the cd keeps it inside Claude Code's sandbox when one is on): cd {sh_path(ROOT)} && {py_cmd(HERE / 'critic_run.py')} probe; "
                  f"then, without a cd, the boundary-record command it prints")
        why = "a page's browser checks take longer" if page else run_scan(bool(security), ledger().get("started_at") or 0)
        if why:
            print(f"the scripted checks are yours to run: {why}. Now, in the background (Bash with run_in_background), while the reviewers work: {scan_cmd(bool(security))}{' --page ' + sh_path(page) if page else ' (add --page <page> for a UI)'}. "
                  "Reviewers can't read its output (their private copies and the read guard).")
        else:
            print("the scripted checks are done (.critic/scan/report.md): don't run them again, unless a page needs the browser checks: " + f"{scan_cmd(bool(security))} --page <page>")
            early()
        st, L, tier, items = state(); say_next(st, tier, items); return 0
    if cmd == "probe":
        code = probe(); print(f"boundary probe: {code}")
        print(f"next, without a cd: {py_cmd(HERE / 'critic_run.py')} boundary-record {code}"); return 0
    if cmd == "boundary-record":
        if not rest: print(__doc__); return 2
        rec, why = record_boundary(" ".join(rest))
        if not rec: print(f"critic_run: boundary not recorded: {why}", file=sys.stderr); return 2
        print(f"boundary: {rec['result']} ({rec['why']})"); return 0
    if cmd == "boundary-settings":
        from critic_findings import boundary_settings
        print("To make Claude Code's sandbox the reviewers' boundary, these settings go in this project's .claude/settings.local.json "
              "(critic_ledger.py boundary write merges them in, only after the user says yes). Why, in one line: the operating system then refuses every "
              "reviewer command's read of .critic/ and of Curmudgeon's own records, whatever the command says. Tell the user too: every Bash command in this project's "
              "sessions then runs in the sandbox, theirs included, with no unsandboxed retry; Curmudgeon's own scripts run without a cd are excluded. It needs macOS, Linux or WSL2 "
              "(on Linux and WSL2, bubblewrap and socat), and a new Claude Code session to take effect. Where an administrator requires the sandbox, Claude Code ignores a project's "
              "excludedCommands: those entries then belong in ~/.claude/settings.json.")
        print(json.dumps(boundary_settings(ROOT, HERE), indent=1)); return 0
    if cmd == "early":
        if not early(force=True): print("early results: the scan has not written its report for this run yet")
        return 0
    if cmd == "status":
        st, L, tier, items = state(); print(f"run {L.get('run', 0)}, tier {tier}, round {L.get('round', 0)}: {st}"); say_next(st, tier, items); return 0
    if cmd == "next":
        global FORCE; FORCE = "--apply-now" in rest
        if "--no-scan" in rest and not NO_SCAN.is_symlink(): D.mkdir(parents=True, exist_ok=True); NO_SCAN.write_text("the tally went on without the scan (critic_run.py next --no-scan)\n", encoding="utf-8")
        early()  # fastest results first: the scan's FAILs as soon as they exist, once
        st, L, tier, items = state()
        letters = [f".critic/reviews/review-{x}.json" for x in REVIEWERS.get(tier, REVIEWERS["full"])]
        for _ in range(4):  # run the scripted steps back to back until one needs an agent (or the teardown)
            if st == "tally":
                sh("critic_merge.py", "tally", *letters, *tally_extra(L.get("started_at") or 0, [ROOT / x for x in letters]))
            elif st == "tally-groups":
                sh("critic_merge.py", "tally", *letters, *tally_extra(L.get("started_at") or 0, [ROOT / x for x in letters]))
            elif st == "apply":
                if not items:  # nothing needed a verdict, or --apply-now with none back: apply with an empty verdict list
                    (D / "verdicts").mkdir(exist_ok=True); none = D / "verdicts" / f"none-{int(time.time())}.json"; none.write_text("[]\n", encoding="utf-8"); items = [none]
                sh("critic_ledger.py", "acted"); sh("critic_merge.py", "apply", *[p.relative_to(ROOT).as_posix() for p in items])
            else: break
            st, L, tier, items = state()
        say_next(st, tier, items); return 0
    print(__doc__); return 2

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
