#!/usr/bin/env python3
"""SubagentStop check: a Curmudgeon reviewer or verifier may not finish until its output meets the contract. When it
does finish (the output passes, or this check already blocked once), its private copy of the project is deleted here,
in order: a separate stop hook would run in parallel and delete the copy while a blocked agent still needs it.
Reviewers must leave a valid .critic/reviews/review-<X>.json; verifiers must return a ```json verdict list, which this
hook saves, unchanged, as .critic/verdicts/<agent id>.json (variant packets: .critic/verdicts-variants/), so no model
copies a verdict (§5.56; guard_state.py keeps both folders from direct edits).
Never blocks twice in a row (stop_hook_active), and never blocks other agents. Fails open on errors, with a message."""
import json, os, pathlib, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import utf8io  # UTF-8 output on Windows too (03 §5.57 item 20)
import workspace  # this folder's helper: project root, agent workspaces
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "skills" / "review" / "scripts"))
try: from critic_findings import validate, parts_problems, refutation_problem, downgrade_problem, confirmation_problem, security_refutation_problem  # the same rules apply uses
except Exception as _e:  # a broken install must say so, not fail open silently, and still never leave a copy behind
    try:
        _d = json.load(sys.stdin); workspace.remove(workspace.project_root(_d), _d.get("agent_id"))
    except Exception: pass
    print(json.dumps({"systemMessage": f"Curmudgeon contract check skipped: its scripts could not be loaded ({type(_e).__name__}: {_e}). Reinstall the plugin."})); sys.exit(0)

def started_at(root, agent_id):
    """When this agent started: its workspace record (hooks/workspace.py), else None."""
    try:
        h = workspace.home_for(root, agent_id); p = h / "workspace.json" if h else None
        if not p or p.is_symlink() or not p.is_file(): return None
        v = json.loads(p.read_text(encoding="utf-8")).get("made_at"); return float(v) if isinstance(v, (int, float)) else None
    except Exception: return None

def worked_in_copy(root, agent_id):
    """True when this agent's private copy was finished being made (its workspace record says so)."""
    try:
        h = workspace.home_for(root, agent_id); p = h / "workspace.json" if h else None
        if not p or p.is_symlink() or not p.is_file(): return False
        j = json.loads(p.read_text(encoding="utf-8")); return isinstance(j, dict) and not j.get("building") and isinstance(j.get("made_at"), (int, float))
    except Exception: return False

def write_stop(root, me, rec):
    """The stop record (03 §5.56 item 15), in .critic/stops/, where agents can't write (guard_state) or read (read_guard);
    never through a link."""
    d = root / ".critic" / "stops"
    if d.is_symlink() or (root / ".critic").is_symlink(): return
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{me}.json"
    try:  # a reviewer that stops twice (blocked once, then done) keeps the time of its first stop: the copy check orders reviewers by it (5.8.1)
        old = json.loads(f.read_text(encoding="utf-8")) if f.is_file() and not f.is_symlink() else None
        first = old.get("first_at", old.get("at")) if isinstance(old, dict) and old.get("review") == rec.get("review") else None
        if isinstance(first, (int, float)) and not isinstance(first, bool) and first < rec.get("at", first + 1): rec = dict(rec, first_at=float(first))
    except (OSError, ValueError): pass
    fd = os.open(str(f), os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o644)
    with os.fdopen(fd, "w") as fh: fh.write(json.dumps(rec))

def problems_review(root, msg, agent_id=None, review=None):
    d = root / ".critic" / "reviews"
    review = review or own_review(None, msg)[0]  # the file this reviewer wrote (own_review), not the last one its reply mentions (5.5.0 blind round 2)
    if review: rv = [d / review]
    else: return ["the reply must name the review file it wrote (.critic/reviews/review-<letter>.json)"]
    if not rv[0].exists(): return [f"{rv[0].name} was not written"]
    began = started_at(root, agent_id)
    if began and rv[0].stat().st_mtime < began - 2: return [f"{rv[0].name} was not written by you (it is older than your start); write your own review file"]
    if time.time() - rv[0].stat().st_mtime > 1800: return [f"{rv[0].name} is older than 30 minutes: this run didn't write it"]
    try: rows = json.loads(rv[-1].read_text(encoding="utf-8"))
    except Exception as e: return [f"{rv[-1].name} is not valid JSON ({e})"]
    errs = []
    if isinstance(rows, dict):  # {"findings": [...], "set_aside": [...]}: the set-aside list is logged, never counted
        aside = rows.get("set_aside", [])
        if not isinstance(aside, list) or any(not isinstance(x, dict) or not str(x.get("guard") or "").strip() for x in aside):
            errs.append("every set_aside entry must be an object naming the guard it relied on (guard: file:line and why)")
        rows = rows.get("findings")
    if not isinstance(rows, list): return [f"{rv[-1].name} must hold a JSON list of findings, or an object with a findings list"]
    for i, f in enumerate(rows):
        e = (validate({k: v for k, v in f.items() if k not in ("source", "parts")}) + parts_problems(f)) if isinstance(f, dict) else ["not an object"]  # the merge names the source from the file, so the hook judges the row the same way (batch 1 review)
        if e: errs.append(f"finding {i + 1}: {'; '.join(e)}")  # never its title: if a reviewer named another's file, the message must not carry that review's words
    return errs[:8]

TWO_DEFECTS = re.compile(r",\s+and\s+|;\s+")  # "X is wrong, and Y is missing" / "X; Y": a title that joins two clauses

def bundled(root, review):
    """The 1-based numbers of the findings in this reviewer's own review whose title joins two clauses: maybe two defects
    in one finding (03 §5.57 item 61, 1b). One finding is one fix, and a defect folded into another's finding can't vote with
    the other reviewers who raised it on its own, so the tally drops it (the milestone head to heads lost planted bugs
    this way). Asked once, never required: the reviewer decides. Numbers only, never titles (as problems_review)."""
    try:
        rows = json.loads((root / ".critic" / "reviews" / str(review)).read_text(encoding="utf-8"))
        rows = rows.get("findings") if isinstance(rows, dict) else rows
        return [i + 1 for i, f in enumerate(rows or []) if isinstance(f, dict) and not (isinstance(f.get("parts"), list) and f["parts"] and not parts_problems(f)) and TWO_DEFECTS.search(str(f.get("title") or ""))][:12]  # a finding whose parts would all be counted has split itself (03 §5.57 item 64; a broken parts value doesn't, 5.10.3 blind round F-5678a5ec)
    except Exception: return []

def split_mark(root, review):
    """Where the hook notes that it asked this review's reviewer the split question: in .critic/stops/, which agents
    can't write (guard_state) or read (read_guard). Its next stop is then checked against the contract once more."""
    return pathlib.Path(root) / ".critic" / "stops" / f"split-{pathlib.Path(str(review)).name}.asked"  # not .json: the merge and the proctor read every stops/*.json as a stop record

def problems_verdict(msg, root=None):
    blocks = re.findall(r"```json\s*\n(.*?)```", msg or "", re.S)
    if not blocks: return ["no ```json verdict list in the reply"]
    try: rows = json.loads(blocks[-1])
    except Exception as e: return [f"the verdict block is not valid JSON ({e})"]
    errs = []
    for v in rows if isinstance(rows, list) else [rows]:
        if not isinstance(v, dict): errs.append("every verdict must be a JSON object"); continue
        if not v.get("id"): errs.append("a verdict has no id"); continue
        if v.get("verdict") not in ("confirmed", "refuted", "downgrade", "unclear"): errs.append(f"{v.get('id')}: verdict must be confirmed, refuted, downgrade or unclear")
        packet = {}
        for sub in ("verify", "verify-variants"):  # a variant packet is judged by its own impact and fields, like the main ones
            try: packet = json.loads((pathlib.Path(root or ".") / ".critic" / sub / f"{v['id']}.json").read_text(encoding="utf-8")); break
            except Exception: pass
        if v.get("verdict") == "confirmed":
            cp = confirmation_problem(v, root=root)
            if cp: errs.append(f"{v.get('id')}: the merge would count this as unclear: {cp}")
        if v.get("verdict") == "refuted":
            imp = packet.get("impact") or "Critical"  # unknown impact: hold it to the strictest rule
            prob = refutation_problem(v.get("refutation") or v.get("reason"), imp, v.get("reproduced"), root=root) or security_refutation_problem(v, packet)
            if prob: errs.append(f"{v.get('id')}: this refutation would be ignored by the merge: {prob}")
        if v.get("verdict") == "downgrade":  # 03 §5.57.2: the same rule apply uses, so the verifier hears it before stopping
            dp = downgrade_problem(packet.get("impact") or "Critical", v.get("impact_after"), v.get("reproduced"), v.get("note") or v.get("refutation") or v.get("reason"), root=root, finding=packet, verdict=v)  # the fields apply reads
            if dp: errs.append(f"{v.get('id')}: this downgrade would be ignored by the merge: {dp}")
    return errs[:8]

def save_verdicts(root, msg, agent_id):
    """Write the verifier's last ```json block, exactly as it returned it, where critic_run.py and the merge read it.
    Verdicts on variant packets (.critic/verify-variants/) go to their own folder. Links are refused; never raises."""
    blocks = re.findall(r"```json\s*\n(.*?)```", msg or "", re.S)
    aid = workspace.clean_id(agent_id) if agent_id else None
    if not blocks or not aid: return None
    try: rows = json.loads(blocks[-1])
    except ValueError: return None
    ids = [str(v.get("id")) for v in (rows if isinstance(rows, list) else [rows]) if isinstance(v, dict)]
    critic = pathlib.Path(root) / ".critic"
    variant = ids and all((critic / "verify-variants" / f"{i}.json").is_file() and not (critic / "verify" / f"{i}.json").is_file() for i in ids)
    d = critic / ("verdicts-variants" if variant else "verdicts")
    if critic.is_symlink() or d.is_symlink(): return None
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"{aid}.json"
    if out.is_symlink(): return None
    fd = os.open(str(out), os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh: fh.write(blocks[-1].strip() + "\n")
    return out

def _text(x):
    """Every string inside a transcript entry's content: text blocks and a tool call's input alike (an agent may hand its
    report back through a tool rather than a final message)."""
    if isinstance(x, str): return x
    if isinstance(x, dict): return "\n".join(_text(v) for k, v in x.items() if k not in ("id", "type", "signature"))
    if isinstance(x, list): return "\n".join(_text(v) for v in x)
    return ""

def _handback(content):
    """The report inside a SubagentHandback tool call, when this content block list has one. Claude's desktop app ends an
    agent with that call, its report in input.message (10 Nov Windows acceptance run, read from the real transcripts)."""
    if not isinstance(content, list): return ""
    for blk in content:
        if isinstance(blk, dict) and blk.get("type") == "tool_use" and blk.get("name") == "SubagentHandback":
            inp = blk.get("input")
            if isinstance(inp, dict): return inp["message"] if isinstance(inp.get("message"), str) else _text(inp)
    return ""

def read_transcript(path):
    """(the last hand-back report, the last assistant text, whether the last assistant entry was a hand-back)."""
    handback, last, ended = "", "", False
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"assistant"' not in line: continue
                try: j = json.loads(line)
                except ValueError: continue
                m = j.get("message") if isinstance(j, dict) else None
                if isinstance(m, dict) and m.get("role") == "assistant":
                    hb = _handback(m.get("content"))
                    if hb.strip(): handback = hb
                    ended = bool(hb.strip())
                    t = _text(m.get("content")).strip()
                    if t: last = t
    except (OSError, TypeError): pass
    return handback, last, ended

def own_review(transcript_path, msg):
    """The review file this reviewer wrote: the last one its own Write or Edit calls named (5.5.0 blind round: a reply
    that mentions another review file, as the instructions ask when one was seen by accident, named the wrong one).
    Without such a call, the one review file the reply names; none when it names several. Returns (name, wrote)."""
    wrote = None
    try:
        with open(str(transcript_path or ""), encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try: j = json.loads(line)
                except ValueError: continue
                c = (j.get("message") or {}).get("content") if isinstance(j, dict) and isinstance(j.get("message"), dict) else None
                for item in c if isinstance(c, list) else []:
                    if isinstance(item, dict) and item.get("type") == "tool_use" and item.get("name") in ("Write", "Edit", "MultiEdit"):
                        m = re.search(r"[\\/]\.critic[\\/]reviews[\\/](review-[A-Za-z0-9]+\.json)$", str((item.get("input") or {}).get("file_path") or ""), re.I)
                        if m: wrote = m.group(1)
    except (OSError, TypeError): pass
    if wrote: return wrote, True
    named = sorted(set(re.findall(r"review-[A-Za-z0-9]+\.json", msg or "")))
    return (named[0], False) if len(named) == 1 else (None, False)

def last_reply(data):
    """The agent's final words: the transcript first, because the host's last_assistant_message need not be the report
    (10 Nov acceptance run: the hook blocked replies whose hand-back named the review file and held the verdicts). The
    last hand-back wins; else the host's last_assistant_message; else the last assistant text. One source is checked,
    never two joined, so an earlier verdict block can't stand in for the final reply (Qodo on #41)."""
    handback, last, _ = read_transcript(data.get("agent_transcript_path"))
    if handback: return handback
    msg = data.get("last_assistant_message")
    if isinstance(msg, str) and msg.strip(): return msg  # one final source, never joined with earlier text: an older verdict can't win (Qodo on #41)
    return last

def main():
    try: data = json.load(sys.stdin)
    except Exception: return 0
    kind = str(data.get("agent_type") or "")
    root = workspace.project_root(data)
    if not (kind.endswith("curmudgeon-reviewer") or kind.endswith("curmudgeon-verifier")): return 0
    try:  # the outcome check's last look (03 §5.57 item 52): a write after a call ended, by a job left running
        import outcome, conduct
        me_ = workspace.clean_id(data.get("agent_id")); have_ = conduct.claimed_by(root, me_)
        outcome.record(root, outcome.sweep(root, own_of={me_: [root / ".critic" / "reviews" / have_] if have_ else []}))
    except Exception: pass
    msg = last_reply(data)
    # The reply is checked every time; only the block is skipped on a second stop (never block twice in a row). So a
    # verdict that still breaks the contract on the retry is never saved either (Qodo on #39).
    review, wrote = own_review(data.get("agent_transcript_path"), msg) if kind.endswith("curmudgeon-reviewer") else (None, False)
    problems = problems_review(root, msg, data.get("agent_id"), review) if kind.endswith("curmudgeon-reviewer") else problems_verdict(msg, root)
    errs = [] if data.get("stop_hook_active") else problems
    split = []  # 03 §5.57 item 61 (1b): asked once, on a review that already meets the contract, and only while the reviewer can still act on it
    asked = split_mark(root, review) if kind.endswith("curmudgeon-reviewer") and review else None
    if asked and data.get("stop_hook_active") and asked.is_file() and not asked.is_symlink():
        errs = problems  # the split question used the hook's one block, so the rewrite it asked for is checked against the contract here, once (blind round 1, L2)
        try: asked.unlink()
        except OSError: pass
    elif kind.endswith("curmudgeon-reviewer") and review and not problems and not data.get("stop_hook_active") and not read_transcript(data.get("agent_transcript_path"))[2]:
        split = bundled(root, review)
    if split:
        errs = ["split"]  # held like a contract problem: no stamp yet, the copy stays, so the reviewer's edit never meets a file the hook changed
        try:
            if asked and not asked.parent.is_symlink():
                asked.parent.mkdir(parents=True, exist_ok=True); asked.write_text(json.dumps({"findings": split, "at": time.time()}), encoding="utf-8")
        except OSError: pass
    # What can be recorded is recorded now, block or not: a host may ignore the block and never call again (R1), and
    # then the blindness record and the verdicts must already be saved.
    if kind.endswith("curmudgeon-reviewer"):  # 03 §5.56 item 15: the tally checks that each review came from an agent that worked in its private copy
        try:
            me = workspace.clean_id(data.get("agent_id")) if data.get("agent_id") else None
            if review and me:
                rec = {"review": review, "wrote": wrote, "workspace": worked_in_copy(root, data.get("agent_id")), "at": time.time()}  # wrote: its own Write or Edit made the file; only such a record speaks for the review when there is one (5.5.0 blind round 2)
                try:  # the proctor (03 §5.57 item 35): its review gets its marks, then what its tools showed it is checked
                    from critic_findings import stamp_review
                    import proctor
                    if not errs:
                        stamp_review(root, review)  # a review sent back to be fixed is stamped only once it passes (or on the second stop), so the reviewer's fix never meets a file the hook changed since it last read it (5.6.0 re-review C4)
                        try:
                            import outcome; outcome.known(root, pathlib.Path(root) / ".critic" / "reviews" / str(review))  # the stamp is the hook's own write, never charged to anyone (round 1, F-b4ea77d7)
                        except Exception: pass
                    rec["transcript"] = str(data.get("agent_transcript_path") or "")
                    rec["proctor"] = proctor.check(root, rec["transcript"], review)
                except Exception as e: rec["proctor"] = {"checked": False, "why": f"{type(e).__name__}"}
                write_stop(root, me, rec)
        except Exception: pass
    elif not problems:  # a verdict that fails the contract is never saved, on a retry too: the merge counts it missing and marks the run DEGRADED (Qodo on #38, #39)
        try: save_verdicts(root, msg, data.get("agent_id"))
        except Exception as e: print(json.dumps({"systemMessage": f"Curmudgeon could not save this verifier's verdicts ({type(e).__name__}: {e}); critic_run.py next will ask for them again"}))
    if split:
        print(json.dumps({"decision": "block", "reason": f"One question before you finish: the title of finding{'s' if len(split) > 1 else ''} {', '.join(map(str, split))} in your review joins two clauses. One finding is one fix. If a finding holds two problems that need different fixes, split it into two findings, each at its own file:line with its own quote and failing case, and rewrite the review file. If one fix covers it all, leave it as it is. Then finish. You are asked this once."}))
        return 0  # it can still act (it hasn't handed back), so its private copy stays
    if errs:
        print(json.dumps({"decision": "block", "reason": "Your output doesn't meet Curmudgeon contract yet: " + " | ".join(errs) + ". Fix it, then finish."}))
        if read_transcript(data.get("agent_transcript_path"))[2]:  # it already handed back: the host won't resume it, so its copy goes now (10 Nov acceptance run)
            try: workspace.remove(root, data.get("agent_id"))
            except Exception: pass
        return 0  # otherwise the agent keeps working, so its private copy stays
    try: workspace.remove(root, data.get("agent_id"))  # the agent is really finishing: delete its copy, keep its notes (§5.29)
    except Exception: pass
    return 0

if __name__ == "__main__":
    try: sys.exit(main())
    except Exception as e: print(json.dumps({"systemMessage": f"Curmudgeon contract check skipped: {type(e).__name__}: {e}"})); sys.exit(0)
