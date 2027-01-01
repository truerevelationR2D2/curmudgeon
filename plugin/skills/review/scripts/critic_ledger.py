#!/usr/bin/env python3
"""Curmudgeon's state ledger: .critic/ledger.json (rendered to ledger.md). It keeps findings under stable ids, what
happened to each (new, known, fixed, regressed, acted on), decisions, false positives, learned dismissals, fix
claims, scores, fingerprints, rounds, restore points, gate overrides and run costs, between runs and sessions.

usage (run from the project root, or set CRITIC_ROOT):
  boundary auto|require|off | boundary write
                                         the sandbox switch: whether each run checks the OS boundary (auto, the
                                         default), requires it, or skips it; write merges the sandbox settings into
                                         .claude/settings.local.json, only after the user says yes
  init | start review|full|audit [--tier trivial|lite|full] [--files-key K --owner-tier]
                                         begin a run (round 1; records mode and tier; an audit refuses fixes); with
                                         --owner-tier, remembers the tier the owner chose for the files keyed K (R4)
  import FINDINGS.jsonl                  record merged findings by stable id: new, known (still there) or regressed
  add ID SCORE WHERE "summary" [--verified]   record one finding by hand (round 3 accepts only --verified)
  status ID open|wontfix|refuted "note" update a finding (refuted: set by the merge script after a verifier's refutation;
                                         unlike the owner's wontfix, it opens again when a later run raises the finding)
  claim ID targeted|no-new-defect|behaviour-unchanged "evidence id or command"   one of the three fix claims
  fixed ID "how verified" [--untested]   mark fixed: needs all three claims (or --untested, which is recorded as such)
  defer ID impossible|conflicts|worse "note"   defer, only for one of the three valid reasons
  dismiss ID false-positive|out-of-scope|redundant|intended|preference "why"
                                         the owner dismisses a finding; 3 similar dismissals with the same reason
                                         become a learned memory that NOTES look-alike findings in later reviews
  fp ID "why"                            this exact finding (by stable id) is a false positive
  memories [--retire N]                  list learned memories (retire one by number)
  examples                               print up to 5 recent false positives as few-shot examples for reviewers
  acted                                  for findings open last run: check whether the quoted code is gone (acted on)
  consent live HOST | consent writes | consent online   the owner's consent for this run (after they typed the host or
                                         said yes): browse.py, the scan's live checks and --online refuse without it
  approve rules.md|scope.json [--show]   the owner approves that exact file (it shows the commands, test command,
                                         Not findings or live targets first; --show only shows). Project commands
                                         run, and a file git tracks is used, only while it matches (03 §5.56 item 9)
  adopt ledger-set-aside-...json [--show]   take back a ledger that was set aside because Curmudgeon didn't write it
                                         here (it shows every ruling first; --show only shows; run only after the owner says yes)
  decision "text" [SOURCE] | override "what" "who" "why"   recorded choices; overrides can't be by "author"
  decision --amend N "text" [SOURCE] | decision --retract N "why"   correct decision N (numbered from 1); its earlier
                                         words stay in the ledger, and a retracted one no longer reaches reviewers
  abort ["why"]                          the owner stopped this run: recorded as stopped (a new begin archives its files)
  log "command" EXIT                     a command the lead ran itself (a sandbox run, a re-check), with its exit code
  score NAME VALUE MAX | cost SECONDS [NOTE] | tokens [--all] | integrity | fresh [ID...]   (fresh: findings whose code changed since the review; tokens: what each agent role cost this run; integrity: outputs edited since the last apply)
  stamp [--add] PATH... | stale | round [--reset]   (--add keeps earlier stamps: use it for /curmudgeon:fix iterate)
  gate on|async|off                      turn the stop checks on or off (the guard blocks editing these files by hand)
  memories --hit N                       record that memory N noted a finding (keeps it from retiring)
  spotcheck [--n 3]                      pick a few random Medium+ findings and one refutation for the owner to judge
  spotcheck answer ID real|wrong|unsure  record the owner's answer; spotcheck stats shows precision from their answers
  dismiss --like N "why"                 dismiss, on purpose, every finding of the last review that memory N noted
                                         (memories never hide findings; they only note open Medium/Low ones)
  restore save [--ids ID,ID] PATH... | restore apply   (restore copies are exact, so rollback is exact: private (0700),
                                         git-ignored, a warning when a key shape is found; --ids records which findings
                                         the change is for; apply never writes outside the project)
  show | check                           check exits 1 if a Critical/High is open"""
import hashlib, json, os, pathlib, re, shutil, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import utf8io  # UTF-8 output on Windows too (03 §5.57 item 20)
from critic_findings import log_run, norm_code, read_jsonl, record_ledger, refuse_linked_state, tokens
RANK = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}

ROOT = pathlib.Path(os.environ.get("CRITIC_ROOT") or __import__("projroot").project_of(os.getcwd())).resolve(); D = ROOT / ".critic"; F = D / "ledger.json"
SCORES = ("Critical", "High", "Medium", "Low"); STATES = ("open", "fixed", "deferred", "wontfix", "dismissed", "refuted")  # refuted: written by the merge after a verifier refutation (ultimate audit V28: it used to load back as open)
REASONS = ("impossible", "conflicts", "worse"); DISMISS = ("false-positive", "out-of-scope", "redundant", "intended", "preference")
CLAIMS = ("targeted", "no-new-defect", "behaviour-unchanged")
try:  # the same provider key shapes the secret scan uses, so a restore point never stores a key the scan would flag
    from scan_secrets import PROVIDERS as _P
    SECRET = re.compile("|".join((f"(?i:{x[4:]})" if x.startswith("(?i)") else f"(?:{x})") for rid, _s, x, _l in _P if rid not in ("private-key", "gcp-service-account")) + r"|\b(sk|pk|rk)_(live|test)_[A-Za-z0-9]{8,}")
except Exception:
    SECRET = re.compile(r"\b(sk|pk|rk)_(live|test)_[A-Za-z0-9]{8,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|xox[bp]-[A-Za-z0-9-]{10,}")
HARD = re.compile(r"secur|xss|inject|secret|auth|data.?loss|corrupt|race|crash|money|refund|payment|privacy|leak", re.I)
BLANK = {"version": 4, "mode": "", "tier": "", "round": 0, "run": 0, "findings": {}, "decisions": [], "overrides": [], "false_positives": [],
         "dismissals": [], "memories": [], "scores": [], "costs": [], "stamps": {}, "restore": [], "spotchecks": [], "spotcheck_pending": []}
MEMORY_TTL_DAYS = 90

def die(msg, code=2): print(f"critic_ledger: {msg}", file=sys.stderr); sys.exit(code)

def set_aside_if_shipped():
    """A ledger git doesn't track but Curmudgeon didn't write here (a zip, a folder inside another repository, an edit
    after the last save) is moved aside, never loaded: otherwise the next save would record its checksum and bless its
    rulings (ultimate audit H1, 03 §5.57). A tracked ledger stays where it is; its rulings never apply anyway. If the
    owner's record can't be written, nothing is moved: the command stops instead (batch 1 review: an unwritable
    record used to set the owner's own ledger aside on every command)."""
    import critic_findings as cf_
    if not F.is_file() or F.is_symlink() or cf_.git_tracked(ROOT, ".critic/ledger.json"): return
    if not cf_.owner_state_writable(ROOT):
        die(f"Curmudgeon's own records folder outside the project ({cf_.owner_state_base()}) can't be written, so this ledger "
            "can't be told from one that came with the code; nothing was changed. Make that folder writable (or set CURMUDGEON_STATE_DIR) and run again.")
    if not cf_.ledger_shipped(ROOT): return
    aside = D / f"ledger-set-aside-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}-{time.time_ns() % 1_000_000_000:09d}.json"  # unique: two set-asides in one second never overwrite each other
    os.replace(F, aside)
    print(f"critic_ledger: .critic/ledger.json wasn't written by Curmudgeon on this machine (it came with the folder, or was changed "
          f"after the last save), so it was set aside as .critic/{aside.name} and a new ledger was started; its rulings never apply. "
          f"If it is the owner's own ledger from before this check, show them its rulings with `critic_ledger.py adopt {aside.name} --show`, "
          f"and adopt it only after they say yes.", file=sys.stderr)

READ_ONLY = ("show", "check", "examples", "memories", "tokens", "integrity", "fresh", "stale")

LOADED_SHIPPED = False  # a read-only command loaded a ledger that came with the code: save() must never bless it

def load(read_only=False):
    global LOADED_SHIPPED
    if not read_only: set_aside_if_shipped()  # a read-only command moves nothing
    else:
        import critic_findings as cf_
        LOADED_SHIPPED = cf_.ledger_shipped(ROOT)
    if not F.exists(): return json.loads(json.dumps(BLANK))
    try: L = json.loads(F.read_text(encoding="utf-8"))
    except Exception as e: die(f"ledger is unreadable ({e}); nothing was changed. Fix or move {F}, then run init.")
    if not isinstance(L, dict): die(f"ledger has the wrong shape; nothing was changed. Move {F}, then run init.")
    for k, v in BLANK.items(): L.setdefault(k, json.loads(json.dumps(v)))
    if isinstance(L["findings"], list):  # an older or hand-made ledger: key the rows by their id
        L["findings"] = {str(x.get("id")): x for x in L["findings"] if isinstance(x, dict) and x.get("id")}
    if not isinstance(L["findings"], dict): die(f"ledger 'findings' has the wrong shape; nothing was changed. Fix or move {F}, then run init.")
    for k in ("decisions", "overrides", "false_positives", "dismissals", "memories", "scores", "costs", "restore", "spotchecks", "spotcheck_pending"):
        if not isinstance(L[k], list): die(f"ledger '{k}' has the wrong shape; nothing was changed. Fix or move {F}, then run init.")
    if any(not isinstance(x, dict) or not isinstance(x.get("history", []), list) for x in L["decisions"]): die(f"ledger 'decisions' has the wrong shape; nothing was changed. Fix or move {F}, then run init.")
    bad = [i for i, x in L["findings"].items() if not isinstance(x, dict)]
    if bad: die(f"ledger finding(s) {', '.join(map(str, bad[:5]))}{' and more' if len(bad) > 5 else ''} are not records, so they would be lost on the next save; nothing was changed. Fix or remove them in {F}, then run again (audit Q10).")
    for i, x in list(L["findings"].items()):
        sc = str(x.get("score", "Medium")).title(); x["score"] = sc if sc in SCORES else "Medium"
        st = str(x.get("status", "open")).lower(); x["status"] = st if st in STATES else "open"
        for k in ("where", "summary", "quote", "category"): x.setdefault(k, "")
        x.setdefault("claims", {}); x.setdefault("history", [])
    return L

def cell(s): return str(s).replace("|", "\\|").replace("\n", " ")

def render(L):
    order = lambda kv: (["open", "regressed", "deferred", "fixed", "wontfix", "dismissed"].index(kv[1]["status"]) if kv[1]["status"] in ("open", "regressed", "deferred", "fixed", "wontfix", "dismissed") else 9, SCORES.index(kv[1]["score"]), kv[0])
    rows = [f"| {cell(i)} | {f['score']} | {f['status']}{' (regressed)' if f.get('regressed') else ''} | {cell(f['where'])} | {cell(f['summary'])} | {cell(f.get('note', ''))} |" for i, f in sorted(L["findings"].items(), key=order)]
    acted = [f for f in L["findings"].values() if "acted_on" in f]
    rate = f"{sum(1 for f in acted if f['acted_on'])} of {len(acted)} acted on" if acted else "no data yet"
    md = ["# Curmudgeon ledger", f"Updated {time.strftime('%Y-%m-%d %H:%M')}. Run {L['run']}. Mode: {L['mode'] or 'none'}. Tier: {L['tier'] or 'n/a'}. Review round: {L['round']} of 3.", "",
          "## Findings", "| ID | Impact | Status | Where | Finding | Note |", "| --- | --- | --- | --- | --- | --- |", *rows,
          "", f"## Acted-on rate: {rate}",
          "", "## Decisions to respect", *[f"- {i}. {d['text']} ({d.get('source', '')})" + (" (amended; earlier: " + "; then ".join(repr(h.get("text", "")) for h in d["history"]) + ")" if d.get("history") else "") for i, d in enumerate(L["decisions"], 1) if not d.get("retracted")],  # numbered as decision --amend/--retract take them (self-review)
          *([""] + ["## Retracted decisions"] + [f"- {i}. ~~{d['text']}~~ ({d.get('source', '')}): retracted {d['retracted']['at']}: {d['retracted']['why']}" for i, d in enumerate(L["decisions"], 1) if d.get("retracted")] if any(d.get("retracted") for d in L["decisions"]) else []),
          *([""] + ["## Stopped runs"] + [f"- run {a['run']}, stopped {a['at']}: {a['why'] or 'no reason given'}" for a in L.get("aborted", [])] if L.get("aborted") else []),
          "", "## Gate overrides", *[f"- {o['at']}: {o['what']} — by {o['who']}: {o['why']}" for o in L["overrides"]],
          "", "## Known false positives", *[f"- {x.get('id', x.get('rule', ''))} {x.get('where', '')}: {x['why']}" for x in L["false_positives"]],
          "", "## Spot-checks (the owner's own answers)", spot_stats(L),
          "", "## Learned memories (from dismissals; they add notes, never hide findings)", *[f"- {i + 1}. [{m['reason']}] {m['pattern']}{' (retired)' if m.get('retired') else ''} — hits {m.get('hits', 0)}" for i, m in enumerate(L["memories"])],
          "", "## Scores", *[f"- {x['at']} {x['name']}: {x['value']:g}/{x['max']:g}" for x in L["scores"]],
          "", "## Restore points", *[f"- {r['at']}: {r['dir']} ({len(r['files'])} files)" for r in L["restore"][-5:]]]
    return "\n".join(md) + "\n"

def render_decisions(L):
    """The recorded decisions alone, for the verifier: no statuses, notes, dismissals or memories, which could sway a
    blind check (memories note findings for the owner; they never reach a verifier)."""
    return "\n".join(["# Recorded decisions", "Choices the owner made on purpose. Respect them; they are not defects to re-argue.", "",
                      *([f"- {d['text']} ({d.get('source', '')})" for d in L["decisions"] if not d.get("retracted")] or ["_None recorded._"])]) + "\n"

def save(L):
    if LOADED_SHIPPED: die("this ledger may have come with the code and was only read; nothing was saved. Run any other critic_ledger.py command to set it aside first")
    md = render(L); D.mkdir(parents=True, exist_ok=True)
    for path, body in ((F, json.dumps(L, indent=1, ensure_ascii=False)), (D / "ledger.md", md), (D / "decisions.md", render_decisions(L))):
        tmp = path.with_name(path.name + ".tmp"); tmp.write_text(body, encoding="utf-8"); os.replace(tmp, path)
    try:  # Curmudgeon's own write, recorded so the outcome check never charges it to a reviewer whose command was running (5.10.0 round 3, F-87045c9b)
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "hooks")); import outcome; outcome.known(ROOT, F)
    except Exception: pass
    try: record_ledger(ROOT)  # so the merge, scan and brief know this ledger is the owner's own (ultimate audit H1)
    except OSError as e: die(f"saved the ledger, but couldn't record its checksum outside the project ({e}); its rulings won't apply until a save records it")

def rel(p):
    p = pathlib.Path(p).resolve()
    try: return p.relative_to(ROOT).as_posix()
    except ValueError: die(f"{p} is outside the project root {ROOT}")

def need(rest, n, usage):
    if len(rest) < n: die("usage: " + usage)

LIVE_SECONDS = 1800
def live_agents(L):
    """What shows the current run still has agents working: a private copy (.critic/scratch/<agent>/payload, which the
    agent's stop hook deletes) whose folder, copy or notes changed in the last LIVE_SECONDS, while the run has neither a
    counts.md nor a teardown of its own and isn't recorded as stopped. A time in the future (a skewed clock) counts as
    no sign of life. "" when none (SC-84 and its blind review)."""
    import critic_findings as cf_
    started = L.get("started_at") or 0
    if not started or any(a.get("run") == L.get("run") for a in L.get("aborted", [])): return ""
    try:
        if cf_.ledger_shipped(ROOT): return ""  # a ledger that came with the code says nothing about this machine's runs
    except Exception: pass
    for done in (D / "counts.md", D / "last-review.md"):
        if done.is_file() and not done.is_symlink() and done.stat().st_mtime >= started: return ""
    sc, now, busy = D / "scratch", time.time(), []
    if not sc.is_dir() or sc.is_symlink(): return ""
    for pl in sc.glob("*/payload"):
        try:
            if not pl.is_dir() or pl.is_symlink(): continue
            t = max(q.stat().st_mtime for q in (pl, pl.parent, pl.parent / "notes") if q.exists())
            if -60 < now - t < LIVE_SECONDS: busy.append(pl.parent.name)
        except OSError: continue
    return f"{len(busy)} agent cop{'y' if len(busy) == 1 else 'ies'} changed in the last {LIVE_SECONDS // 60} minutes ({', '.join(sorted(busy)[:4])})" if busy else ""

def archive_reviews(L, label):
    """A new run or round starts with no reviews: earlier ones move to .critic/history/<label>/reviews/, and
    started_at is reset, so the tally refuses any review file written before it."""
    for sub in ("reviews", "briefs"):  # the briefs too: a new round writes its own, on the fix (10 Nov run report: round 2 started from round 1's briefs, or not at all)
        rv = D / sub
        if rv.is_dir() and not rv.is_symlink():
            olds = [p for p in rv.iterdir() if p.is_file() and not p.is_symlink()]
            if olds:
                dest, k = D / "history" / label / sub, 2
                while dest.exists():  # never overwrite an earlier archive (round --reset can repeat a label)
                    dest = D / "history" / f"{label}-{k}" / sub; k += 1
                dest.mkdir(parents=True)
                for p in olds: os.replace(p, dest / p.name)
    for name_ in ("verdicts", "verdicts-variants", "stops"):  # a round's verdicts were on its own packets: the next round starts without them (§5.56 round 2); its agents' stop records too, so "a stop record for every reviewer" reads one run (03 §5.57 item 70)
        vd_ = D / name_
        if vd_.is_dir() and not vd_.is_symlink() and any(vd_.iterdir()):
            dest, k = D / "history" / label / name_, 2
            while dest.exists(): dest = D / "history" / f"{label}-{k}" / name_; k += 1
            dest.parent.mkdir(parents=True, exist_ok=True); os.replace(vd_, dest)
    L["started_at"] = time.time()

def finding(L, fid):
    if fid not in L["findings"]: die(f"no finding {fid}")
    return L["findings"][fid]

def quote_present(f):
    q = norm_code(f.get("quote")); file = (f.get("where") or "").rsplit(":", 1)[0]
    if not q or not file: return None
    if "[redacted]" in str(f.get("quote")): return None  # a masked quote is not the code: it can't show whether the code is gone
    try: return q in norm_code((ROOT / file).read_text(encoding="utf-8", errors="replace"))
    except OSError: return False

def spot_stats(L):
    f = [x for x in L.get("spotchecks", []) if x.get("kind") == "finding" and x.get("answer") in ("real", "wrong")]
    r = [x for x in L.get("spotchecks", []) if x.get("kind") == "refutation" and x.get("answer") in ("real", "wrong")]
    a = f"findings judged {len(f)}: {sum(1 for x in f if x['answer'] == 'real')} real" + (f" (precision {sum(1 for x in f if x['answer'] == 'real') / len(f):.0%})" if f else "")
    drops = [x for x in r if x.get("ref_kind") != "downgraded"]; lows = [x for x in r if x.get("ref_kind") == "downgraded"]
    b = (f"; verifier decisions judged {len(r)}: {sum(1 for x in drops if x['answer'] == 'real')} of {len(drops)} drops removed a real bug, "
         f"{sum(1 for x in lows if x['answer'] == 'real')} of {len(lows)} downgrades lowered a real bug's impact") if r else "; no verifier decisions judged yet"
    return a + b

def read_rows(p):
    try: return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, ValueError): return []

def learn(L, d):
    """3 dismissals with the same reason and overlapping words become a memory. Dismissals of Critical or High findings
    never count, so a memory can't be built from serious findings and then hide smaller ones of the same kind."""
    same = [x for x in L["dismissals"] if x["reason"] == d["reason"] and not x.get("used") and not x.get("hard")]
    group = [x for x in same if len(tokens(x["text"]) & tokens(d["text"])) >= max(2, len(tokens(d["text"])) // 3)]
    if len(group) >= 3:
        common = set.intersection(*[tokens(x["text"]) for x in group])
        if len(common) >= 2:
            files = {x["file"] for x in group}; glob = files.pop() if len(files) == 1 else "*"
            L["memories"].append({"reason": d["reason"], "pattern": " ".join(sorted(common)), "file_glob": glob, "hits": 0, "count": len(group), "made": time.strftime("%Y-%m-%d"), "last_used": time.strftime("%Y-%m-%d")})
            for x in group: x["used"] = True
            return f"learned a memory from 3 '{d['reason']}' dismissals: {' '.join(sorted(common))}"
    return None

def family(cat):
    """The control a category is about: its first word (blindness-bypass and blindness-glob are one control)."""
    return (re.split(r"[-_ /:]", str(cat or "").strip().lower()) or [""])[0]

def moles(L):
    """SC-73: the same control in the same file keeps springing new holes. When at least two findings for one
    (file, control) were already marked fixed and another is open, patching is not converging: stop and escalate one
    design finding with up to five solutions ranked best to worst (references/escalation.md). Returns
    [(file, control, fixed_ids, open_ids)]."""
    groups = {}
    for k, v in L["findings"].items():
        fam = family(v.get("category")); file = str(v.get("where") or "").rsplit(":", 1)[0]
        if not fam or not file: continue
        g = groups.setdefault((file, fam), {"fixed": [], "open": []})
        if v.get("status") in ("open", "regressed"): g["open"].append(k)
        if v.get("status") == "fixed" or any("fixed" in h for h in v.get("history", [])): g["fixed"].append(k)
    return [(f, c, sorted(set(g["fixed"]) - set(g["open"])) or sorted(g["fixed"]), sorted(g["open"]))
            for (f, c), g in sorted(groups.items()) if len(set(g["fixed"]) | set(g["open"])) >= 3 and len(g["fixed"]) >= 2 and g["open"]]

def mole_lines(L):
    return [f"WHACK-A-MOLE in {f} ({c}): {len(fx)} fixed ({', '.join(fx[:5])}) and still open ({', '.join(op[:5])}). Stop patching this control. "
            f"Write one design finding with up to five solutions ranked best to worst (references/escalation.md) and give it to the owner." for f, c, fx, op in moles(L)]

COUNTS_RE = re.compile(r"Counts for the VERDICT \(copy exactly\): Critical (\d+) · High (\d+) · Medium (\d+) · Low (\d+)")
LEVELS = ("Critical", "High", "Medium", "Low")

def teardown_counts(text):
    """The four counts on a line, in one of the two written orders: "1 Critical, 2 High, 0 Medium, 3 Low" or counts.md's own
    "Critical 1 · High 2 · Medium 0 · Low 3" (labels may be bold, with a colon). None unless all four are there, in order."""
    t = re.sub(r"(?:\d+ (?:Critical|High)(?:, )?)+ unconfirmed", "", text.replace("*", "").replace("_", ""))  # D31's "1 Critical unconfirmed" is not a count (5.10.9 blind review)
    if re.search(r"\d+\s*Critical\b", t, re.I): m = re.search(r"(\d+)\s*Critical\W+(\d+)\s*High\W+(\d+)\s*Medium\W+(\d+)\s*Low\b", t, re.I)
    else: m = re.search(r"\bCritical\W*?(\d+)\W+High\W*?(\d+)\W+Medium\W*?(\d+)\W+Low\W*?(\d+)", t, re.I)
    return tuple(int(x) for x in m.groups()) if m else None

def teardown_problems(L):
    """The teardown is written by the lead model; its verdict words, its counts and its DEGRADED banner are checked here
    against counts.md, which the merge script wrote (§5.56). Applies once this run has a counts.md: the teardown must
    then exist and be written after it. [] when there is no counts.md for this run."""
    tr, cm = D / "last-review.md", D / "counts.md"
    started = L.get("started_at") or 0
    if not cm.is_file() or cm.is_symlink() or cm.stat().st_mtime < started:
        ty = D / "tally.json"  # this run was tallied but never applied (apply failed: a full disk), so any counts.md is an earlier run's (SC-84)
        if started and ty.is_file() and not ty.is_symlink() and ty.stat().st_mtime >= started:
            return ["this run was tallied but has no counts.md of its own (apply didn't finish): run critic_merge.py apply, then write the teardown from the new counts.md"]
        return []
    ty = D / "tally.json"
    if ty.is_file() and not ty.is_symlink() and ty.stat().st_mtime > cm.stat().st_mtime:  # tallied again after the last apply: counts.md is the earlier tally's (SC-84 blind review)
        return ["the tally changed after counts.md was written: run critic_merge.py apply, then write the teardown from the new counts.md"]
    ctext = cm.read_text(encoding="utf-8", errors="replace"); m = COUNTS_RE.search(ctext)
    if not m: return []
    if not tr.is_file() or tr.is_symlink(): return ["there is no .critic/last-review.md: save the teardown before stamping"]
    if tr.stat().st_mtime < cm.stat().st_mtime: return ["the teardown is older than counts.md (the counts changed after it was written)"]
    want = tuple(int(x) for x in m.groups())
    deg = next((x[len("DEGRADED:"):].strip() for x in ctext.splitlines()[:6] if x.startswith("DEGRADED:")), None)
    plain = lambda x: x.replace("**", "").replace("__", "").strip()
    lines = [x.strip() for x in tr.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
    probs = []
    if deg is not None and not (lines and plain(lines[0]).startswith("DEGRADED") and deg in plain(lines[0])):
        probs.append("counts.md says the run is DEGRADED (" + deg[:80] + "), but the teardown's first line doesn't carry that reason")
    vm = D / "variants.md"  # the variant hunt's own DEGRADED line is enforced the same way (batch 1 review round 2)
    if vm.is_file() and not vm.is_symlink() and vm.stat().st_mtime >= started:
        vdeg = next((x.strip() for x in vm.read_text(encoding="utf-8", errors="replace").splitlines() if x.startswith("DEGRADED:")), None)
        vstart = next((i for i, x in enumerate(lines) if (x.startswith("#") and "variant" in x.lower()) or re.match(r"variants\b", plain(x).lstrip("-* "), re.I)), None)  # the whole line, in or after the Variants part: the main banner shares its first words (round 3)
        if vdeg and (vstart is None or not any(plain(vdeg) in plain(x) for x in lines[vstart:])):
            probs.append("variants.md says its verdicts weren't all saved by the stop hook (" + vdeg[9:80].strip() + "), but the teardown's Variants section doesn't carry that DEGRADED line")
    first = next((x for x in lines if not plain(x).startswith(("DEGRADED", "BLOCKED"))), "")
    word = re.search(r"\*\*(BLOCK|CONCERNS|CLEAN)\*\*", first); got = teardown_counts(first)
    um = re.search(r"^Verdict word \(copy exactly\): \*\*BLOCK\*\*, ([\w, ]+ unconfirmed)", ctext, re.M); un = um.group(1) if um else ""  # D31 (03 §5.57 item 105): what the BLOCK rests on, copied, never dropped or made up
    said = plain(first).split("Counts:")[0]
    if un and f"BLOCK, {un}" not in said: probs.append(f"counts.md's verdict is \"BLOCK, {un}\", but the teardown's first line leaves that out")
    elif not un and "unconfirmed" in said: probs.append("the first line says a finding is unconfirmed, but counts.md's verdict line doesn't")
    if not word or not got: probs.append("the first line after any banner must be the verdict in bold and the counts (**BLOCK** · Counts: 1 Critical, 2 High, 0 Medium, 3 Low)")
    else:
        if got != want: probs.append(f"the first line's counts {'/'.join(map(str, got))} are not counts.md's {'/'.join(map(str, want))} (Critical/High/Medium/Low)")
        should = "BLOCK" if want[0] + want[1] else "CONCERNS" if want[2] + want[3] else "CLEAN"  # audit V08: the word follows from the counts (counts.md prints it)
        if word.group(1) != should: probs.append(f"the verdict is {should} for these counts (BLOCK: a Critical or High; CONCERNS: only Medium or Low; CLEAN: nothing), not {word.group(1)}")
    sec = next((i for i, x in enumerate(lines) if re.match(r"#+\s*5\.\s*VERDICT", plain(x), re.I)), None)
    if sec is not None:
        end = next((i for i, x in enumerate(lines[sec + 1:]) if x.startswith("#")), None)
        body = lines[sec + 1:sec + 1 + end] if end is not None else lines[sec + 1:]
        words = re.findall(r"\*\*(BLOCK|CONCERNS|CLEAN)\*\*", "\n".join(body))
        if word and words and words[0] != word.group(1): probs.append(f"the VERDICT section says {words[0]} but the first line says {word.group(1)}")
        if words and words[0] == "CLEAN" and want[0] + want[1]: probs.append("the VERDICT section says CLEAN with an open Critical or High")
        cl = next((x for x in body if re.match(r"[-*]?\s*\**Counts:", x)), None)
        if cl is not None:
            g2 = teardown_counts(cl)
            if g2 is None: probs.append("the VERDICT section's Counts line doesn't give all four counts")
            elif g2 != want: probs.append(f"the VERDICT section's Counts line {'/'.join(map(str, g2))} is not counts.md's {'/'.join(map(str, want))}")
    return probs

def memory_index(n, L):
    """The list index of memory number n as `memories` lists them (1 first); IndexError for 0, a negative number or one
    past the end, never Python's count from the end (5.6.0 re-review C12: --retire 0 retired the newest)."""
    if not 1 <= n <= len(L.get("memories") or []): raise IndexError(n)
    return n - 1

def main(a):
    if not a or any(x in ("-h", "--help") for x in a): print(__doc__); return 0  # help never changes the ledger
    cmd, rest = a[0], a[1:]; L = load(read_only=cmd in READ_ONLY and not (cmd == "memories" and rest)); msg = "ok"
    if LOADED_SHIPPED and cmd in ("examples", "memories"):  # a shipped ledger's rulings never reach reviewers, by this path either (batch 1 review round 2)
        print(f"none shown: .critic/ledger.json may have come with the code, so its rulings and memories are not used (run any other critic_ledger.py command to set it aside)"); return 0
    if cmd in ("show", "check", "stale", "tokens", "integrity", "fresh"):
        from critic_findings import in_scratch
        if in_scratch(): print("critic: refusing to run from inside an agent's workspace (.critic/scratch): the ledger holds the run's earlier findings, which reviewers and verifiers never see (5.6.0 re-review C6)", file=sys.stderr); return 2
    else:
        refuse_linked_state(ROOT)
        if cmd != "log": log_run(ROOT, "script", "critic_ledger.py " + " ".join(a))  # log writes its own line, once (Qodo on #37)
    if cmd in ("fixed", "claim", "restore") and L.get("mode") == "audit":
        die("this run is an audit of someone else's system: it changes nothing, so nothing is fixed, claimed or restored here (start a review of your own code to fix)")
    if cmd == "init": pass
    elif cmd == "start":
        need(rest, 1, "start review|full|audit [--tier trivial|lite|full]")
        if rest[0] not in ("review", "full", "audit"): die("start review|full|audit")
        tier = rest[rest.index("--tier") + 1] if "--tier" in rest and rest.index("--tier") + 1 < len(rest) else ""
        if tier and tier not in ("trivial", "lite", "full"): die("tier must be trivial, lite or full")
        live = live_agents(L)
        if live and "--replace" not in rest:  # a second session on one checkout would move the first run's reviews aside and delete its agents' copies mid-run (SC-84)
            die(f"run {L['run']} is still in progress in this folder: {live}. Starting another would move its reviews aside and remove its agents' copies. "
                f"Wait for it, stop it with `critic_ledger.py abort \"<why>\"`, or start anyway with --replace.")
        L["mode"], L["round"], L["tier"] = rest[0], 1, tier; L["run"] += 1
        key = rest[rest.index("--files-key") + 1] if "--files-key" in rest and rest.index("--files-key") + 1 < len(rest) else ""
        if tier and key and "--owner-tier" in rest and re.fullmatch(r"[0-9a-f]{16}", key):  # R4: the tier the owner chose for these files, so the next plan can mention it
            ch_ = L.get("tier_choices") if isinstance(L.get("tier_choices"), dict) else {}
            ch_[key] = {"tier": tier, "run": L["run"]}; L["tier_choices"] = dict(list(ch_.items())[-200:])  # the newest 200 file sets
        for m in L["memories"]:  # retire memories unused for MEMORY_TTL_DAYS
            try:
                if not m.get("retired") and (time.time() - time.mktime(time.strptime(m.get("last_used", m.get("made")), "%Y-%m-%d"))) > MEMORY_TTL_DAYS * 86400: m["retired"] = True
            except Exception: pass
        archive_reviews(L, f"run-{L['run'] - 1}")
        sc = D / "scratch"  # the last run's agent scratch folders move aside too: a new run's agents start empty
        if sc.is_dir() and not sc.is_symlink():
            left = 0
            for pl in sc.glob("*/payload"):  # an agent's copy of the project (hooks/workspace.py) left by a stop that never ran: a copy, never history
                if pl.is_dir() and not pl.is_symlink() and not pl.parent.is_symlink(): shutil.rmtree(pl, ignore_errors=True); left += 1
            if left: print(f"removed {left} private cop{'y' if left == 1 else 'ies'} of the project left by earlier agents whose stop hook never ran (.critic/scratch/*/payload)")
        for name_ in ("verdicts", "verdicts-variants"):  # the last run's verifier answers: never applied to this run (critic_run.py), kept for audit
            vd_ = D / name_
            if vd_.is_dir() and not vd_.is_symlink() and any(vd_.iterdir()):
                dest = D / "history" / f"run-{L['run'] - 1}" / name_; k = 2
                while dest.exists(): dest = D / "history" / f"run-{L['run'] - 1}-{k}" / name_; k += 1
                dest.parent.mkdir(parents=True, exist_ok=True); os.replace(vd_, dest)
        if sc.is_dir() and not sc.is_symlink() and any(sc.iterdir()):
            dest = D / "history" / f"run-{L['run'] - 1}" / "scratch"; k = 2
            while dest.exists(): dest = D / "history" / f"run-{L['run'] - 1}-{k}" / "scratch"; k += 1
            dest.parent.mkdir(parents=True, exist_ok=True); os.replace(sc, dest)
        msg = f"{rest[0]} run {L['run']} started{' (' + tier + ' tier)' if tier else ''}, round 1 of 3"
    elif cmd == "import":
        need(rest, 1, "import FINDINGS.jsonl")
        try: rows = read_jsonl(rest[0])
        except ValueError as e: die(str(e))
        new = known = regressed = held = 0
        from critic_findings import fingerprint2 as fp2_
        by_fp2 = {}
        for k_, v_ in L["findings"].items():
            q_ = fp2_({"file": str(v_.get("where", "")).rsplit(":", 1)[0], "quote": v_.get("quote")})
            if q_: by_fp2.setdefault(q_, k_)
        seen_now = set()
        for r in rows:
            fid = r.get("id")
            if not fid: continue
            imp = RANK.get(str(r.get("impact", "Medium")).title(), 2)
            if fid not in L["findings"]:  # the same code under another category is the same finding: keep its history
                same = by_fp2.get(fp2_(r) or "")
                fp_ids = {x.get("id") for x in L.get("false_positives", [])}
                if same and same not in fp_ids and imp >= RANK.get(L["findings"][same].get("score"), 2): L.setdefault("aliases", {})[fid] = same; fid = same  # never alias across a rise in impact: a new Critical on a dismissed Low's line is new; never onto a finding the owner ruled false (an alias would make that ruling hide this one, 03 §5.56 item 14)
            seen_now.add(fid)
            ex = L["findings"].get(fid)
            if ex is None and L["round"] >= 3 and r.get("confidence") != "confirmed":
                held += 1
                if str(r.get("impact", "")).title() not in ("Critical", "High"):
                    print(f"round 3 is verify-only: not recording new unconfirmed finding {fid} ({r.get('title', '')[:60]})", file=sys.stderr); continue
                # a new Critical or High is never hidden from the stop gate: recorded open and marked held, for the owner (ultimate audit V29)
                print(f"round 3 is verify-only: new unconfirmed {r.get('impact')} {fid} recorded as held for the owner; the stop gate counts it", file=sys.stderr)
                r = dict(r, held_round3=True)
            base = {"score": str(r.get("impact", "Medium")).title(), "where": f"{r.get('file', '')}:{r.get('line', '')}", "summary": r.get("title", ""),
                    "quote": r.get("quote", ""), "category": r.get("category", ""), "confidence": r.get("confidence", ""), "votes": r.get("votes", 1),
                    **({"held_round3": True} if r.get("held_round3") else {})}
            if ex is None:
                L["findings"][fid] = dict(base, status="open", first_run=L["run"], claims={}, history=[f"run {L['run']}: new"]); new += 1
            elif ex["status"] == "fixed":
                ex.update(base, status="open", regressed=True); ex["history"].append(f"run {L['run']}: regressed"); regressed += 1
            elif ex["status"] == "refuted":  # a verifier's refutation is not the owner's ruling: raised again, it is open again
                ex.update(base, status="open"); ex["history"].append(f"run {L['run']}: raised again after a refutation; open again"); known += 1
            elif ex["status"] in ("dismissed", "wontfix") and imp < RANK.get(ex.get("score"), 2):  # the owner closed a less serious finding
                ex["history"].append(f"run {L['run']}: raised again at {base['score']}, above the {ex.get('score')} that was {ex['status']}; open again")
                ex.update(base, status="open"); known += 1
            elif ex["status"] in ("dismissed", "wontfix"):
                ex["history"].append(f"run {L['run']}: raised again while {ex['status']}")
            else:
                ex.update(base); ex["history"].append(f"run {L['run']}: still there"); known += 1
        try:  # anything a reviewer raised this run counts as seen, even if it was dropped, retracted or hidden by a ruling
            T_ = json.loads((D / "tally.json").read_text(encoding="utf-8"))
            for k_ in ("kept", "contested", "dropped", "retracted", "suppressed", "rejected"):
                for x_ in T_.get(k_, []):
                    f_ = x_.get("finding") or x_
                    sid = f_.get("id"); sid = (L.get("aliases") or {}).get(sid, sid)
                    if sid not in L["findings"]: sid = by_fp2.get(fp2_(f_) or "", sid)
                    if sid: seen_now.add(sid)
        except (OSError, ValueError): pass
        if L.get("tier") == "full" and L.get("mode") in ("review", "full", "audit"):  # a full review that didn't raise a finding again
            for k_, v_ in L["findings"].items():
                if k_ not in seen_now and v_.get("status") in ("open", "fixed") and v_.get("first_run", L["run"]) < L["run"]:
                    v_.setdefault("absent_in_full_runs", [])
                    if L["run"] not in v_["absent_in_full_runs"]: v_["absent_in_full_runs"].append(L["run"])
        msg = f"imported {len(rows)}: {new} new, {known} known, {regressed} regressed" + (f", {held} held (round 3: unconfirmed; any Critical or High among them is recorded for the owner)" if held else "")
        msg += "".join("\n" + x for x in mole_lines(L))
    elif cmd == "add":
        need(rest, 4, "add ID Critical|High|Medium|Low WHERE \"summary\" [--verified]")
        if L["round"] >= 3 and "--verified" not in rest: die("round 3 is verify-only: new findings need --verified (an executed failing case)")
        sc = rest[1].title()
        if sc not in SCORES: die("score must be Critical, High, Medium or Low")
        L["findings"][rest[0]] = {"score": sc, "where": rest[2], "summary": rest[3], "status": "open", "claims": {}, "history": [f"run {L['run']}: added"], "quote": "", "category": ""}
    elif cmd == "status":
        need(rest, 2, "status ID open|wontfix|refuted \"note\"")
        f = finding(L, rest[0])
        if rest[1] == "deferred": die("use: defer ID impossible|conflicts|worse \"note\"")
        if rest[1] == "fixed": die("use: fixed ID \"how verified\" (needs the three claims)")
        if rest[1] == "dismissed": die("use: dismiss ID REASON \"why\"")
        if rest[1] not in ("open", "wontfix", "refuted"): die("status must be open, wontfix or refuted")
        f.update(status=rest[1], note=rest[2] if len(rest) > 2 else "")
    elif cmd == "claim":
        need(rest, 3, "claim ID targeted|no-new-defect|behaviour-unchanged \"evidence\"")
        f = finding(L, rest[0])
        if rest[1] not in CLAIMS: die("claim must be targeted, no-new-defect or behaviour-unchanged")
        if not rest[2].strip(): die("a claim needs evidence (an evidence id, a test name or the command that was run)")
        f["claims"][rest[1]] = rest[2]; msg = f"{rest[0]}: {len(f['claims'])} of 3 claims"
    elif cmd == "fixed":
        need(rest, 2, "fixed ID \"how verified\" [--untested]")
        f = finding(L, rest[0]); missing = [c for c in CLAIMS if c not in f["claims"]]
        if missing and "--untested" not in rest: die(f"not fixed yet: missing claim(s) {', '.join(missing)}. Run the checks, or pass --untested to record it as untested")
        again = f.get("status") == "fixed" and f.get("fixed_run") == L["run"]  # fix, then approve: one fix, never "marked fixed twice"
        f.update(status="fixed", note=rest[1] + (" [untested: " + ", ".join(missing) + "]" if missing else ""), fixed_run=L["run"], regressed=False)
        if not again: f["history"].append(f"run {L['run']}: fixed{' (untested)' if missing else ''}")
        else: msg = f"{rest[0]} was already marked fixed in this run; note updated, history unchanged"
    elif cmd == "defer":
        need(rest, 3, "defer ID impossible|conflicts|worse \"note\"")
        f = finding(L, rest[0])
        if rest[1] not in REASONS: die("the only valid reasons are: impossible, conflicts, worse ('out of scope', 'pre-existing' and 'too complex' don't count)")
        if not rest[2].strip(): die("a deferral needs a note that shows the reason")
        f.update(status="deferred", reason=rest[1], note=f"{rest[1]}: {rest[2]}")
    elif cmd == "dismiss" and rest[:1] == ["--like"]:
        # the owner closes, on purpose, every finding of the last review that a memory noted; nothing was hidden before this
        need(rest, 3, "dismiss --like N \"why\"")
        try: n = int(rest[1]); mem = L["memories"][memory_index(n, L)]
        except (ValueError, IndexError): die(f"no memory {rest[1]}; see: memories")
        done, skipped = [], []
        for row in read_rows(D / "findings.jsonl"):
            fid = row.get("id")
            if (row.get("memory_note") or {}).get("memory") != n or fid not in L["findings"]: continue
            if L["findings"][fid].get("score") not in ("Medium", "Low"): skipped.append(f"{fid} ({L['findings'][fid].get('score')})"); continue  # the ledger's own score decides, as check does
            if L["findings"][fid].get("status") != "open": skipped.append(f"{fid} ({L['findings'][fid].get('status')})"); continue  # never overwrite fixed/wontfix: regressions must still show
            L["findings"][fid].update(status="dismissed", note=f"{mem['reason']} (like memory {n}): {rest[2]}"); done.append(fid)
            L["dismissals"].append({"id": fid, "reason": mem["reason"], "why": rest[2], "file": L["findings"][fid]["where"].rsplit(":", 1)[0], "text": "", "at": time.strftime("%Y-%m-%d"), "used": True, "via_memory": n})
        mem["hits"] = mem.get("hits", 0) + len(done); mem["last_used"] = time.strftime("%Y-%m-%d")
        msg = f"dismissed {len(done)} open Medium/Low finding(s) like memory {n}: {', '.join(done) or 'none'}" + (f"; left alone (High/Critical, or not open): {', '.join(skipped)}" if skipped else "")
    elif cmd == "dismiss":
        need(rest, 3, "dismiss ID false-positive|out-of-scope|redundant|intended|preference \"why\"")
        f = finding(L, rest[0])
        if rest[1] not in DISMISS: die("reason must be one of: " + ", ".join(DISMISS))
        f.update(status="dismissed", note=f"{rest[1]}: {rest[2]}")
        d = {"id": rest[0], "reason": rest[1], "why": rest[2], "file": f["where"].rsplit(":", 1)[0], "text": f"{f.get('category', '')} {f['summary']}", "at": time.strftime("%Y-%m-%d")}
        hard = f["score"] in ("Critical", "High")
        L["dismissals"].append(dict(d, hard=bool(hard)))
        if rest[1] == "false-positive": L["false_positives"].append({"id": rest[0], "where": f["where"], "why": rest[2]})
        if not hard:
            m = learn(L, d)
            if m: msg = m
        else: msg = "dismissed (a Critical or High finding never becomes a learned memory)"
    elif cmd == "fp":
        need(rest, 2, "fp ID \"why\" (or legacy: fp RULE_ID WHERE \"why\" for a scripted row)")
        if len(rest) >= 3: L["false_positives"].append({"rule": rest[0], "where": rest[1], "why": rest[2]})
        else: L["false_positives"].append({"id": rest[0], "where": L["findings"].get(rest[0], {}).get("where", ""), "why": rest[1]})
    elif cmd == "spotcheck":
        # a few random findings (and one refutation) for the owner to judge: real accuracy from their own projects
        if rest[:1] == ["answer"]:
            need(rest, 3, "spotcheck answer ID real|wrong|unsure [\"note\"]")
            if rest[2] not in ("real", "wrong", "unsure"): die("answer must be real, wrong or unsure")
            pend = {x["id"]: x for x in L["spotcheck_pending"]}
            if rest[1] not in pend: die(f"{rest[1]} is not in the current spot-check; run: spotcheck")
            L["spotchecks"].append(dict(pend.pop(rest[1]), answer=rest[2], note=rest[3] if len(rest) > 3 else "", run=L["run"], at=time.strftime("%Y-%m-%d")))
            L["spotcheck_pending"] = list(pend.values()); msg = f"recorded {rest[1]}: {rest[2]}. " + spot_stats(L)
        elif rest[:1] == ["stats"]:
            print(spot_stats(L)); return 0
        else:
            import random
            n = 3
            if rest[:1] == ["--n"] and len(rest) > 1 and rest[1].isdigit(): n = max(1, min(10, int(rest[1])))
            rows = [r for r in read_rows(D / "findings.jsonl") if r.get("impact") in ("Critical", "High", "Medium")]
            refs = [r for r in read_rows(D / "refutations.jsonl") if isinstance(r, dict) and r.get("run") == L["run"] and r.get("kind") in ("refuted", "downgraded")]
            ref = random.choice(refs) if refs else None
            # one item per id: a downgraded finding is still in findings.jsonl, so it is never also sampled as a finding,
            # and the owner's one answer always means one thing
            rows = [r for r in rows if not ref or r.get("id") != ref.get("id")]
            pick = [{"kind": "finding", "id": r["id"], "impact": r["impact"], "where": f"{r.get('file')}:{r.get('line', '')}", "title": r.get("title", "")} for r in random.sample(rows, min(n, len(rows)))]
            if ref:
                r = ref
                pick.append({"kind": "refutation", "ref_kind": "downgraded" if r.get("kind") == "downgraded" else "refuted", "id": r["id"], "impact": r.get("impact"),
                             "where": f"{r.get('file')}:{r.get('line', '')}", "title": r.get("title", ""),
                             "why": ("downgraded " if r.get("kind") == "downgraded" else "dropped: ") + str(r.get("why", ""))})
            L["spotcheck_pending"] = pick
            md = ["# Spot-check", "", "Judge each one in a few seconds. For a finding: is it a real problem (real) or not (wrong)? For a refutation: was the",
                  "verifier wrong to drop or lower it, meaning the finding was real at its first impact (real), or right (wrong)? Unsure is fine.", ""]
            md += [f"{i}. **{x['id']}** ({x['kind']}, {x['impact']}) {x['where']}: {x['title']}" + (f"\n   Verifier's reason: {x['why'][:300]}" if x["kind"] == "refutation" else "") for i, x in enumerate(pick, 1)]
            md += ["", "Record each with: `critic_ledger.py spotcheck answer <ID> real|wrong|unsure`"]
            (D / "spotcheck.md").write_text("\n".join(md) + "\n", encoding="utf-8")
            msg = f"{len(pick)} item(s) to spot-check in .critic/spotcheck.md" if pick else "nothing to spot-check (no Medium or worse findings and no refutations this run)"
    elif cmd == "memories":
        if rest[:1] == ["--hit"]:
            need(rest, 2, "memories --hit N")
            try: m = L["memories"][memory_index(int(rest[1]), L)]; m["hits"] = m.get("hits", 0) + 1; m["last_used"] = time.strftime("%Y-%m-%d"); msg = "ok"
            except (ValueError, IndexError): die("no such memory")
        elif rest[:1] == ["--retire"]:
            need(rest, 2, "memories --retire N")
            try: L["memories"][memory_index(int(rest[1]), L)]["retired"] = True; msg = f"memory {rest[1]} retired"
            except (ValueError, IndexError): die("no such memory")
        else:
            for i, m in enumerate(L["memories"], 1): print(f"{i}. [{m['reason']}] {m['pattern']} in {m['file_glob']} — hits {m.get('hits', 0)}{' (retired)' if m.get('retired') else ''}")
            return 0
    elif cmd == "examples":
        fps = L["false_positives"][-5:]
        for x in fps: print(f"- NOT a finding: {L['findings'].get(x.get('id', ''), {}).get('summary', x.get('rule', ''))} at {x.get('where', '')} — {x['why']}")
        if not fps: print("no recorded false positives yet")
        return 0
    elif cmd == "acted":
        checked = 0
        for fid, f in L["findings"].items():
            if f.get("first_run") == L["run"]: continue  # found this run: too early to say it was ignored
            if f["status"] in ("open", "fixed") and f.get("quote"):
                p = quote_present(f)
                if p is None: continue
                if p: f["acted_on"] = False; checked += 1; continue
                # the quote left the file; it counts as acted on only once a later full review didn't raise it again (SC-39)
                if any(r_ > f.get("first_run", 0) for r_ in f.get("absent_in_full_runs", [])): f["acted_on"] = True; checked += 1
                else: f.pop("acted_on", None); f["acted_pending"] = "quote gone; waiting for a full re-review"
        save(L); print(f"checked {checked} finding(s); see the acted-on rate in ledger.md"); return 0
    elif cmd == "gate":
        need(rest, 1, "gate on|async|off")
        D.mkdir(parents=True, exist_ok=True)
        if rest[0] == "on": (D / "gate").write_text("", encoding="utf-8"); (D / "watch-off").unlink(missing_ok=True); msg = "stop gate on"
        elif rest[0] == "async": (D / "gate-async").write_text("", encoding="utf-8"); (D / "watch-off").unlink(missing_ok=True); msg = "background stop check on"
        elif rest[0] == "off":
            for n_ in ("gate", "gate-async", "gate-count"): (D / n_).unlink(missing_ok=True)
            (D / "watch-off").write_text("", encoding="utf-8")  # also silences the while-you-work scan (SC-62)
            msg = "stop checks off, and the while-you-work scan"
        else: die("gate on|async|off")
        import critic_findings as cf_  # the owner's own record, outside the project: a marker a repository commits turns nothing on (ultimate audit V12)
        cur = cf_.read_owner_state(ROOT, "gate"); cur.pop("root", None); cur.pop("mode", None)
        cur = {} if rest[0] == "off" else dict(cur, **{rest[0]: True})  # each mode its own: gate on and gate async can both be on (batch 1 review)
        try: cf_.write_owner_state(ROOT, "gate", cur)
        except OSError as e: die(f"couldn't record the gate setting outside the project ({e}); the stop checks stay off")
        print(msg); return 0
    elif cmd == "adopt":  # ultimate audit H1: the owner takes back a ledger that was set aside (run only after they said yes to its rulings)
        need(rest, 1, "adopt ledger-set-aside-....json [--show]")
        import critic_findings as cf_
        src = D / pathlib.Path(rest[0]).name
        if not re.fullmatch(r"ledger-set-aside-[\w-]+\.json", src.name) or not src.is_file() or src.is_symlink(): die(f"adopt takes a .critic/ledger-set-aside-*.json file; {src.name} isn't one")
        try: A = json.loads(src.read_text(encoding="utf-8")); assert isinstance(A, dict)
        except Exception as e: die(f"{src.name} isn't a readable ledger ({e})")
        print(f".critic/{src.name}: adopting it makes its rulings apply again. Every one of them, as the reviews and the stop gate would use them:")
        for k in cf_.LEDGER_RULINGS:
            rows = A.get(k) or []
            print(f"  {k} ({len(rows)}):" + ("".join(f"\n    - {json.dumps(r, ensure_ascii=False)}" for r in rows) if rows else " none"))  # in full: nothing restored unseen (Qodo on PR #14)
        closed = {i: x.get("status") for i, x in (A.get("findings") or {}).items() if isinstance(x, dict) and str(x.get("status", "open")).lower() != "open"}
        print(f"  findings not open ({len(closed)}): " + (", ".join(f"{i} {s}" for i, s in closed.items()) or "none"))
        if "--show" in rest: return 0
        led = D / "ledger.json"
        if led.exists(): os.replace(led, D / f"ledger-replaced-{time.strftime('%Y%m%d-%H%M%S')}.json")
        os.replace(src, led); record_ledger(ROOT)
        print(f"adopted .critic/{src.name} as the ledger"); log_run(ROOT, "script", f"critic_ledger.py adopt {src.name}")
        return 0  # not main's closing save: that would write the ledger loaded before the adopt over the adopted one
    elif cmd == "approve":  # 03 §5.56 item 9: the owner approves the exact rules.md or scope.json (run only after they said yes to what it shows)
        need(rest, 1, "approve rules.md|scope.json [--show]")
        import critic_findings as cf_, hashlib as hl_
        which = rest[0]
        if which not in cf_.APPROVABLE: die(f"approve takes one of: {', '.join(cf_.APPROVABLE)}")
        p = D / which
        if not p.is_file() or p.is_symlink(): die(f".critic/{which} is missing, or a link")
        raw = p.read_bytes(); text = raw.decode("utf-8", errors="replace"); sha = hl_.sha256(raw).hexdigest()  # what is shown is what is hashed
        print(f".critic/{which} ({'tracked by git' if cf_.git_tracked(ROOT, '.critic/' + which) else 'not tracked'}), sha256 {sha[:16]}. Approving it approves the whole file: reviewers are given all of it, so the owner reads all of it.")
        print("----- the file -----\n" + text.rstrip("\n") + "\n----- end of the file -----\nWhat Curmudgeon itself does with it:")
        if which == "rules.md":  # the same parsers the scan, the mutation test and the brief use, so what is shown is what runs
            cmds = cf_.rules_commands(text); tc = cf_.rules_test_command(text)
            nf = [x.strip().lstrip("-*+ ").strip() for x in cf_.rules_sections(text, "Not findings").splitlines() if x.strip()]
            bd = [x.strip() for x in cf_.rules_sections(text, "Boundaries").splitlines() if x.strip()]
            print("  commands it runs with --project-checks: " + ("; ".join(f"{n}: {c}" for n, c in cmds) or "none"))
            print("  test command (mutation testing runs it): " + (tc or "none"))
            print("  'Not findings' (reviewers are told to skip these): " + ("; ".join(nf) or "none"))
            print("  layer rules for the scan: " + ("; ".join(bd) or "none"))
        else:
            try: tg = json.loads(text).get("targets") or []
            except (ValueError, AttributeError): tg = None
            print("  live targets it allows: " + ("(not valid JSON: it will be refused whole)" if tg is None else ", ".join(str(t.get("origin") if isinstance(t, dict) else t) for t in tg) or "none"))
        if "--show" in rest: return 0
        files = dict(cf_.read_owner_state(ROOT, "approvals").get("files") or {}); files[which] = sha
        try: cf_.write_owner_state(ROOT, "approvals", {"files": files})
        except OSError as e: die(str(e))
        msg = f"approved .critic/{which} as it is now (any change needs approving again); the approval is kept outside the project, where a repository can't ship one"
    elif cmd == "boundary":  # the sandbox switch (03 §5.57 items 17 and 20): the owner's choice, and the settings, written only on their yes
        need(rest, 1, "boundary auto|require|off | boundary write")
        import critic_findings as cf_
        if rest[0] in ("auto", "require", "off"):
            try: cf_.write_owner_state(ROOT, "boundary", {"mode": rest[0]})
            except OSError as e: die(str(e))
            print(f"boundary: {rest[0]}" + {"auto": " (checked each run and reported)", "require": " (no reviewer starts unless Claude Code's sandbox refuses a read of .critic/)", "off": " (not checked)"}[rest[0]]); return 0
        if rest[0] != "write": die("boundary auto|require|off | boundary write")
        f = ROOT / ".claude" / "settings.local.json"
        if f.is_symlink() or f.parent.is_symlink(): die(f"{f} is a link; refusing")
        try: cur = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
        except ValueError as e: die(f"{f} isn't valid JSON ({e}); nothing was written. Fix it, or add the settings by hand (critic_run.py boundary-settings)")
        if not isinstance(cur, dict): die(f"{f} isn't a JSON object; nothing was written")
        want = cf_.boundary_settings(ROOT, pathlib.Path(__file__).resolve().parent)["sandbox"]
        sb = cur.get("sandbox") if isinstance(cur.get("sandbox"), dict) else {}
        fs = sb.get("filesystem") if isinstance(sb.get("filesystem"), dict) else {}
        for k_ in ("denyRead", "allowRead"): fs[k_] = list(dict.fromkeys([*(fs.get(k_) or []), *want["filesystem"][k_]]))
        sb.update(enabled=True, allowUnsandboxedCommands=False, autoAllowBashIfSandboxed=sb.get("autoAllowBashIfSandboxed", False), filesystem=fs, excludedCommands=list(dict.fromkeys([*(sb.get("excludedCommands") or []), *want["excludedCommands"]])))
        cur["sandbox"] = sb; f.parent.mkdir(parents=True, exist_ok=True)
        import tempfile  # a temp name the repository can't have shipped as a link (5.6.0 blind round)
        fd_, tmp_ = tempfile.mkstemp(prefix=".settings.", suffix=".tmp", dir=str(f.parent))
        with os.fdopen(fd_, "w", encoding="utf-8") as fh_: fh_.write(json.dumps(cur, indent=2) + "\n")
        os.replace(tmp_, f)
        print(f"wrote the sandbox settings to {f} (the user said yes); they take effect in a new Claude Code session. Then critic_run.py probe should say os-enforced."); return 0
    elif cmd == "consent":  # 03 §5.56 item 12: run by the lead only after the owner said yes (live: they typed the host)
        need(rest, 1, "consent live HOST | consent writes | consent online")
        import critic_findings as cf_
        if not L.get("started_at"): die("start a run first: consent is recorded for one run")
        cur = cf_.read_owner_state(ROOT, "consent")
        if cur.get("run") != L.get("run") or cur.get("started_at") != L.get("started_at"): cur = {}  # a new run starts with no consent
        cur.pop("root", None); cur.update(run=L.get("run"), started_at=L.get("started_at"))
        if rest[0] == "writes": cur["writes"] = True; msg = "recorded the owner's consent to send writes to their own loopback server, for this run"
        elif rest[0] == "online": cur["online"] = True; msg = "recorded the owner's consent to send package names and versions to the OSV API (api.osv.dev), for this run"
        elif rest[0] == "live" and len(rest) > 1 and re.fullmatch(r"[A-Za-z0-9.-]+", rest[1]): cur["live"] = sorted(set(cur.get("live") or []) | {rest[1].lower()}); msg = f"recorded the owner's consent to load {rest[1].lower()}, for this run"
        else: die("consent live HOST | consent writes | consent online")
        try: cf_.write_owner_state(ROOT, "consent", cur)
        except OSError as e: die(str(e))
    elif cmd == "decision" and rest[:1] in (["--amend"], ["--retract"]):  # P11: a decision recorded wrongly is corrected, never edited by hand; its earlier words stay
        need(rest, 3, "decision --amend N \"text\" [SOURCE] | decision --retract N \"why\"")
        n = int(rest[1]) if re.fullmatch(r"\d+", rest[1]) else 0
        if not 1 <= n <= len(L["decisions"]): die(f"no decision {rest[1]}: they are numbered from 1 in the order recorded ({len(L['decisions'])} so far)")
        d = L["decisions"][n - 1]
        if not rest[2].strip(): die("give the new text (amend) or the reason (retract): it is what the ledger keeps")
        if rest[0] == "--amend" and len(rest) > 3 and rest[3].strip().lower() in ("author", "claude", "critic", "curmudgeon", "self"): die("a decision's source is the owner, not the author")
        if d.get("retracted"): die(f"decision {rest[1]} was retracted; record a new one instead")
        if rest[0] == "--amend":
            d.setdefault("history", []).append({"text": d["text"], "source": d.get("source", ""), "until": time.strftime("%Y-%m-%d %H:%M")})
            d["text"] = rest[2]
            if len(rest) > 3: d["source"] = rest[3]
        else: d["retracted"] = {"at": time.strftime("%Y-%m-%d %H:%M"), "why": rest[2]}
    elif cmd == "decision":
        need(rest, 1, "decision \"text\" [SOURCE]"); L["decisions"].append({"text": rest[0], "source": rest[1] if len(rest) > 1 else ""})
    elif cmd == "abort":  # P10: the owner stopped this run; it stays in the ledger as stopped, never as started with no outcome
        if not L.get("run"): die("no run has started")
        lr = D / "last-review.md"
        if lr.exists() and lr.stat().st_mtime >= (L.get("started_at") or 0): die(f"run {L['run']} already finished (its teardown is written); nothing to stop")
        if any(a.get("run") == L["run"] for a in L.get("aborted", [])): die(f"run {L['run']} is already recorded as stopped")
        L.setdefault("aborted", []).append({"run": L["run"], "at": time.strftime("%Y-%m-%d %H:%M"), "why": rest[0] if rest else ""})
    elif cmd == "log":  # P8: a command the lead ran itself (a sandbox run, a re-check), with its exit code, in the run log
        need(rest, 2, "log \"command\" EXIT")
        try: code = int(rest[1])
        except ValueError: die("log \"command\" EXIT: EXIT is the command's exit code, a number")
        log_run(ROOT, "command", f"(exit {code}) {rest[0]}"); print("logged"); return 0  # nothing in the ledger changes
    elif cmd == "override":
        need(rest, 3, "override \"what\" \"who\" \"why\"")
        if rest[1].strip().lower() in ("author", "claude", "critic", "curmudgeon", "self"): die("an override must come from the owner, not the author")
        L["overrides"].append({"what": rest[0], "who": rest[1], "why": rest[2], "at": time.strftime("%Y-%m-%d %H:%M")})
    elif cmd == "score":
        need(rest, 3, "score NAME VALUE MAX")
        try: v, m = float(rest[1]), float(rest[2])
        except ValueError: die("VALUE and MAX must be numbers")
        prev = [x for x in L["scores"] if x["name"] == rest[0]]
        L["scores"].append({"name": rest[0], "value": v, "max": m, "at": time.strftime("%Y-%m-%d %H:%M")})
        msg = f"{rest[0]}: " + (f"{prev[-1]['value']:g}/{prev[-1]['max']:g} → " if prev else "") + f"{v:g}/{m:g}"
    elif cmd == "fresh":  # SC-38: are these findings still about the code on disk? /curmudgeon:fix patch runs this first
        import critic_findings as cf_
        rows = cf_.read_jsonl(D / "findings.jsonl") if (D / "findings.jsonl").is_file() else []
        if not rows: print("fresh: no findings.jsonl (run a review first)"); return 1
        pick = [r for r in rows if not rest or r.get("id") in rest]
        if rest and len(pick) < len(set(rest)): print("fresh: unknown id(s): " + ", ".join(sorted(set(rest) - {r.get('id') for r in pick}))); return 1
        stale = 0
        for r in pick:
            if r.get("quote_redacted") or not str(r.get("quote") or "").strip():
                print(f"fresh: {r.get('id')} can't be checked (no quote, or its quote was masked); re-read {r.get('file')}:{r.get('line')} before fixing"); continue
            if cf_.quote_check(r, ROOT): continue
            hits = cf_.find_quote(r, ROOT)  # code that moved (an earlier fix added lines above it) is not stale (§5.56 round 1)
            moved = hits[0] if len(hits) == 1 else None
            if moved: print(f"fresh: {r.get('id')} moved to {r.get('file')}:{moved}"); continue
            print(f"fresh: {r.get('id')} is STALE: its quoted code is no longer at {r.get('file')}:{r.get('line')} (the file changed since the review)"); stale += 1
        if stale: print(f"fresh: {stale} finding(s) stale; review those files again before fixing them"); return 1
        print(f"fresh: {len(pick)} finding(s) still match the code on disk"); return 0
    elif cmd == "integrity":  # SC-72: outputs edited since the last apply (detectable, not impossible: see write_manifest)
        import critic_findings as cf_
        res = cf_.check_manifest(D)
        if res is None: print("integrity: no manifest yet (it is written at the end of each critic_merge.py apply)"); return 0
        if not res: print("integrity: every output matches the hashes recorded at the last apply"); return 0
        for name, what in res: print(f"integrity: .critic/{name} {what} since the last apply")
        return 1
    elif cmd == "tokens":  # what this run's agents cost, from .critic/cost.jsonl (written by the record_cost hook)
        rows = []
        cf = D / "cost.jsonl"
        if cf.is_file() and not cf.is_symlink():
            for line in cf.read_text(encoding="utf-8", errors="replace").splitlines():
                try: r_ = json.loads(line)
                except ValueError: continue
                if rest[:1] == ["--all"] or r_.get("run") == L["run"]: rows.append(r_)
        if not rows: print("tokens: unavailable (no agent costs recorded for this run; they need Claude Code's SubagentStop transcript)"); return 0
        F = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
        by = {}
        for r_ in rows:
            b_ = by.setdefault(r_.get("role", "unknown"), dict.fromkeys(F, 0) | {"agents": 0, "requests": 0, "unavailable": 0})
            b_["agents"] += 1
            if r_.get("unavailable"): b_["unavailable"] += 1; continue
            b_["requests"] += r_.get("requests", 0)
            for k in F: b_[k] += r_.get(k, 0)
        print("| role | agents | requests | input | cache write | cache read | output |"); print("| --- | --- | --- | --- | --- | --- | --- |")
        tot = dict.fromkeys(F, 0)
        for role, b_ in sorted(by.items()):
            print(f"| {role} | {b_['agents']}" + (f" ({b_['unavailable']} unavailable)" if b_["unavailable"] else "") + f" | {b_['requests']} | " + " | ".join(f"{b_[k]:,}" for k in F) + " |")
            for k in F: tot[k] += b_[k]
        print("| total | | | " + " | ".join(f"{tot[k]:,}" for k in F) + " |")
        return 0
    elif cmd == "cost":
        need(rest, 1, "cost SECONDS [NOTE]")
        try: L["costs"].append({"run": L["run"], "seconds": float(rest[0]), "note": rest[1] if len(rest) > 1 else ""})
        except ValueError: die("SECONDS must be a number")
    elif cmd == "stamp":
        bad = teardown_problems(L)
        if bad: die("stamp refused: the teardown in .critic/last-review.md doesn't match .critic/counts.md (§5.56): " + "; ".join(bad) + ". Copy the verdict, the counts and any DEGRADED line from counts.md, save the teardown again, then stamp")
        need(rest, 1, "stamp [--add] PATH...")
        add = rest[0] == "--add"; rest = rest[1:] if add else rest
        need(rest, 1, "stamp [--add] PATH...")
        from critic_findings import observe_deletions
        rv = D / "last-review.md"; rt = rv.stat().st_mtime if rv.is_file() else 0
        gone = observe_deletions(ROOT, L["stamps"])  # a deleted file leaves the stamps only once a review saved after it covers it (Qodo on #17)
        kept_gone = {k: L["stamps"][k] for k, t in gone.items() if t > rt}
        new = dict({k: v for k, v in L["stamps"].items() if (ROOT / k).exists()} if add else {}, **kept_gone)
        acked = []
        for a_ in rest:
            p = pathlib.Path(a_)
            if not p.exists() and not p.is_symlink() and rel(p) in L["stamps"]:  # a stamped file that is gone: the owner says the last review covered its deletion (Qodo on #18)
                new.pop(rel(p), None); acked.append(rel(p)); continue
            if not p.exists(): die(f"{a_} does not exist; nothing was stamped")
            files = [p] if p.is_file() else [x for x in p.rglob("*") if x.is_file() and not ({".critic", ".git", "node_modules", "__pycache__"} & set(x.parts))]
            for q in files: new[rel(q)] = hashlib.sha256(q.read_bytes()).hexdigest()[:16]
        L["stamps"] = new; msg = f"stamped {len(new)} file(s){' in total' if add else ''}" + (f"; the deletion of {', '.join(acked)} is covered by the last review" if acked else "")
    elif cmd == "stale":
        ch = [k for k, h in L["stamps"].items() if not (ROOT / k).exists() or hashlib.sha256((ROOT / k).read_bytes()).hexdigest()[:16] != h]
        print("\n".join(ch) if ch else ("nothing changed since the last stamp" if L["stamps"] else "nothing stamped yet")); return 1 if ch else 0
    elif cmd == "round":
        print("round: this round needs its own scan report: run critic_scan.py again before critic_run.py next (the tally waits for it)")
        if rest[:1] == ["--reset"]: L["round"] = 0; msg = "round reset"
        else:
            archive_reviews(L, f"run-{L['run']}-round-{L['round']}")
            # convergence (SC-36, after code-improver's detectors; our own rules): escalate instead of looping
            openf = {k: v for k, v in L["findings"].items() if v.get("status") in ("open", "regressed")}
            ch = sum(1 for v in openf.values() if v.get("score") in ("Critical", "High"))
            snaps = L.setdefault("round_snapshots", {}).setdefault(str(L["run"]), [])
            snaps.append({"round": L["round"], "open": sorted(openf), "critical_high": ch})
            esc = []
            esc += [f"{k} was marked fixed twice and is open again" for k, v in openf.items() if sum("fixed" in h for h in v.get("history", [])) >= 2]
            if len(snaps) >= 3: esc += [f"{k} has stayed open for 3 rounds" for k in sorted(set.intersection(*[set(x["open"]) for x in snaps[-3:]]))]
            if len(snaps) >= 2 and snaps[-1]["critical_high"] and snaps[-1]["critical_high"] >= snaps[-2]["critical_high"]:
                esc.append(f"open Critical+High did not fall ({snaps[-2]['critical_high']} -> {snaps[-1]['critical_high']})")
            L["round"] += 1; save(L)
            esc += mole_lines(L)
            for e in esc: print(e if e.startswith("WHACK-A-MOLE") else f"ESCALATE to the owner: {e}")
            print(f"review round {L['round']} of 3" + (" (verify-only: no new findings without an executed case)" if L["round"] == 3 else ""))
            if L["round"] <= 3: print(f"next: round {L['round']}'s blind re-review of the fix (SKILL.md step 8.4): run critic_run.py status; it names each step (map the fix, write the briefs, run the scan, start the reviewers)")  # 10 Nov run report, runs 5 and 7
            if esc: return 3
            return 1 if L["round"] > 3 else 0
    elif cmd == "restore":
        need(rest, 1, "restore save PATH... | restore apply")
        if rest[0] == "save":
            ids = []
            if len(rest) > 2 and rest[1] == "--ids": ids = [x for x in rest[2].split(",") if x]; rest = [rest[0]] + rest[3:]
            need(rest, 2, "restore save [--ids ID,ID] PATH...")
            # Exact copies, like git stash: a restore point that rewrites or redacts lines can't be trusted to put code back
            # (every redaction scheme we tried broke rollback in some case). The keys in them are no more exposed than
            # the live files they copy: the folder is private to the user (0700) and git-ignored, and no report reads it.
            base = D / "restore"; base.mkdir(parents=True, exist_ok=True)
            import privacy
            if not privacy.make_private(base): sys.exit("critic_ledger: .critic/restore could not be made private to you (its permissions could not be set); no restore copy was saved, since it can hold keys" + (f" ({privacy.WHY})" if privacy.WHY else ""))  # Qodo on #28
            gi = base / ".gitignore"
            if not gi.exists(): gi.write_text("# Curmudgeon restore points: exact copies of your files, possibly with keys. Never commit.\n*\n", encoding="utf-8")
            d = base / time.strftime("%Y%m%d-%H%M%S"); files = []
            for a_ in rest[1:]:
                p = pathlib.Path(a_)
                if not p.is_file(): die(f"{a_} is not a file; nothing was saved")
                r = rel(p); (d / r).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, d / r); files.append(r)
            if any(SECRET.search((d / r).read_text(encoding="utf-8", errors="replace")) for r in files):
                print("warning: a saved file holds a secret-looking key. The restore copy is exact (so rollback is exact), private and git-ignored. Rotate the key: it has already shipped.", file=sys.stderr)
            L["restore"].append({"at": time.strftime("%Y-%m-%d %H:%M"), "dir": d.relative_to(ROOT).as_posix(), "files": files, "ids": ids}); msg = f"saved {len(files)} file(s) to {d.relative_to(ROOT)}"
        elif rest[0] == "apply":
            if not L["restore"]: die("no restore point recorded")
            r = L["restore"][-1]; manual = []
            rroot, proot = str((ROOT / ".critic" / "restore").resolve()) + os.sep, str(ROOT.resolve()) + os.sep
            for f_ in r["files"]:  # checked in full before anything is copied: a cloned ledger can't write outside the project
                if not (str((ROOT / f_).resolve()).startswith(proot) and str((ROOT / r["dir"] / f_).resolve()).startswith(rroot)):
                    die(f"restore point names {f_!r} (or its folder) outside the project or .critic/restore; nothing was restored")
            for f_ in r["files"]:
                src = ROOT / r["dir"] / f_
                if (r.get("redacted") or {}).get(f_):
                    manual.append(f_); continue  # an older, redacted restore point: never write a placeholder over live code
                shutil.copy2(src, ROOT / f_)
            for fid in r.get("ids", []):
                if fid in L["findings"]: L["findings"][fid].update(status="open", note="rolled back"); L["findings"][fid]["history"].append(f"run {L['run']}: rolled back")
            msg = f"restored {len(r['files']) - len(manual)} file(s) from {r['dir']}" + (f"; reopened {', '.join(r['ids'])}" if r.get("ids") else "")
            if manual: msg += f"; NOT restored (saved by an older version with keys redacted): {', '.join(manual)}. Restore these from version control."
        else: die("restore save PATH... | restore apply")
    elif cmd == "show":
        for i, f in L["findings"].items():
            if f["status"] in ("open", "deferred"): print(f"{i}\t{f['score']}\t{f['status']}\t{f['where']}\t{f['summary']}")
        return 0
    elif cmd == "check":
        bad = [i for i, f in L["findings"].items() if f["status"] == "open" and f["score"] in ("Critical", "High")]
        dfr = [i for i, f in L["findings"].items() if f["status"] == "deferred" and f["score"] in ("Critical", "High")]
        print("open Critical/High: " + (", ".join(bad) or "none") + ("; deferred: " + ", ".join(dfr) if dfr else "")); return 1 if bad else 0
    else: die(f"unknown command {cmd}; see --help")
    save(L); print(msg); return 0

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
