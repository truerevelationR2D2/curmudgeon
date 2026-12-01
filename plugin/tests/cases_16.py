"""Curmudgeon's script tests, part 16: release 5.10.2, winning back the recall the vote stage lost (03 §5.57 item 61; evidence:
the Project's "Milestones 24 Nov 2026 - 4.2.2 to 5.10.1"). Run plugin/tests/run_tests.py, which defines the helpers
and runs every part. Not runnable on its own."""

def _tally16(e, rows_by_letter, tier="full"):
    write(e, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", "--tier", tier, cwd=e)
    letters = "ABC" if tier == "full" else "A"
    for L in letters: write(e, f".critic/reviews/review-{L}.json", json.dumps(rows_by_letter.get(L, [])))
    run(S / "critic_merge.py", "tally", *[f".critic/reviews/review-{L}.json" for L in letters], cwd=e)
    return json.loads((e / ".critic/tally.json").read_text(encoding="utf-8"))

def _apply16(e, t, verdict):
    rows = [dict(verdict, id=t["contested"][0]["id"])] if verdict else []
    vp = hook_verdicts(e, rows); run(S / "critic_merge.py", "apply", str(vp), cwd=e)
    return [json.loads(x) for x in (e / ".critic/findings.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]

LOW16 = dict(category="domain", impact="Low", line=4, quote="const price = total * 1.0825;", title="Tax rate hard-coded in render code")

@test("03 §5.57 item 61 (1): a Low only one of three reviewers raised, with a checked quote, goes to one blind verifier instead of being dropped, and is kept only if it confirms")
def _(d):
    t = _tally16(d / "a", {"A": [finding(**LOW16)]})
    assert not t["dropped"], ("a quoted single-vote Low is no longer dropped unverified (the milestones lost planted bugs this way)", t["dropped"])
    assert len(t["contested"]) == 1 and t["contested"][0].get("single_vote"), t["contested"]
    assert (d / "a/.critic/verify" / f"{t['contested'][0]['id']}.json").exists(), "it gets a verifier packet"
    good = {"verdict": "confirmed", "reproduced": "traced", "entry": "render() runs on every update", "path": ["src/app.js:4 multiplies by a hard-coded rate"]}
    assert len(_apply16(d / "a", t, good)) == 1, "confirmed: kept"
    for name, v in (("b", {"verdict": "unclear", "reproduced": "no"}), ("c", None), ("e", {"verdict": "refuted", "reproduced": "traced", "refutation": "src/app.js:4 computes the price once per render from a fixed rate, so no wrong total reaches the user here."})):
        t = _tally16(d / name, {"A": [finding(**LOW16)]})
        assert _apply16(d / name, t, v) == [], (name, "anything but a confirmation drops it: no Low is kept on one vote alone")
    t = _tally16(d / "f", {"A": [finding(**dict(LOW16, line=0, quote=""))]})
    assert not t["contested"] and t["dropped"], ("a single-vote Low with nothing the script could check (no quote) is still dropped", t)
    t = _tally16(d / "g", {"A": [finding(**LOW16)], "B": [finding(**LOW16)]})
    assert t["kept"] and not t["contested"], ("a Low two reviewers agree on is kept by the vote, as before", t)
    t = _tally16(d / "h", {"A": [finding(**LOW16)]}, tier="lite")
    assert t["kept"] and not t["contested"], ("the lite tier's one reviewer is unchanged: its Low is kept by its vote", t)

@test("03 §5.57 item 61 (1b): at a reviewer's stop, a review that meets the contract but has a title joining two clauses is sent back once to be split, unstamped and with its copy kept; the rewrite is checked against the contract once more; a clean title or a reviewer that already handed back is let through")
def _(d):
    def stop(p, active=False, transcript=None, aid=None):
        data = {"agent_type": "curmudgeon:curmudgeon-reviewer", "cwd": str(p), "last_assistant_message": "Wrote .critic/reviews/review-A.json", "stop_hook_active": active}
        if transcript: data["agent_transcript_path"] = str(transcript)
        if aid: data["agent_id"] = aid
        o = run(H / "check_contract.py", cwd=p, stdin=json.dumps(data)).stdout.strip()
        return json.loads(o) if o else {}
    two = finding(**dict(LOW16, title="Tax rate hard-coded in render code, and the price is never rounded"))
    one = finding(**LOW16)
    a = d / "a"; write(a, "src/app.js", APP); rec = _ws(a, "r1")
    rv = write(a, ".critic/reviews/review-A.json", json.dumps({"findings": [one, two]}))
    before = rv.read_text(encoding="utf-8")
    o = stop(a, aid="r1")
    assert o.get("decision") == "block" and "finding 2 " in o.get("reason", "") and "once" in o.get("reason", ""), ("asked to split finding 2, by number", o)
    assert "never rounded" not in o.get("reason", ""), "numbers only, never a title, in the message"
    assert rv.read_text(encoding="utf-8") == before, "the review is not stamped while the reviewer may still rewrite it (blind round 1, C1)"
    assert pathlib.Path(rec["payload"]).is_dir(), "its private copy stays: it still has work to do (blind round 1, C1)"
    o = stop(a, active=True, aid="r1")
    assert o.get("decision") != "block", ("asked once: the second stop goes through, the reviewer's choice stands", o)
    assert '"mark"' in rv.read_text(encoding="utf-8") and not pathlib.Path(rec["payload"]).exists(), "on the stop that goes through, the review is stamped and the copy removed, as before"
    f = d / "f"; write(f, "src/app.js", APP); write(f, ".critic/reviews/review-A.json", json.dumps([two]))
    assert stop(f).get("decision") == "block", "asked"
    assert list((f / ".critic/stops").glob("split-*")) and not list((f / ".critic/stops").glob("*.json")), "the hook notes that it asked, in a file the merge and the proctor never read as a stop record"
    write(f, ".critic/reviews/review-A.json", json.dumps([dict(one, impact="Severe"), dict(LOW16, title="The price is never rounded")]))
    o = stop(f, active=True)
    assert o.get("decision") == "block" and "contract" in o.get("reason", ""), ("the rewrite the question asked for is still checked against the contract (blind round 1, L2)", o)
    assert stop(f, active=True).get("decision") != "block", "and only once: the next stop goes through, as the stop hook always has"
    b = d / "b"; write(b, "src/app.js", APP); write(b, ".critic/reviews/review-A.json", json.dumps([one]))
    assert stop(b).get("decision") != "block", "a title with one clause is never held"
    c = d / "c"; write(c, "src/app.js", APP); write(c, ".critic/reviews/review-A.json", json.dumps([two]))
    tr = write(c, "t.jsonl", json.dumps({"message": {"role": "assistant", "content": [{"type": "tool_use", "name": "SubagentHandback", "input": {"report": "Wrote .critic/reviews/review-A.json"}}]}}) + "\n")
    assert stop(c, transcript=tr).get("decision") != "block", "a reviewer that already handed back can't act on the question, so it isn't asked"
    e = d / "e"; write(e, "src/app.js", APP); write(e, ".critic/reviews/review-A.json", json.dumps([dict(two, impact="Severe")]))
    o = stop(e)
    assert o.get("decision") == "block" and "contract" in o.get("reason", ""), ("a contract problem is reported as before, not as the split question", o)

@test("outside review 30 Nov 2026, N1: the clean-twin gate counts Low false alarms too: a rise in false Lows fails it, an unlabelled Low counts against it until labelled, a baseline that never counted Lows makes it NOT MEASURED, and --set-baseline records them", repo=True)
def _(d):
    EV = HERE.parent / "eval"; FIELDS = ("file", "line", "category", "title", "quote", "evidence", "failing_case", "remediation")
    def run_(name, lows):
        r = d / name; write(r, ".critic/teardown.md", "**CONCERNS** · Counts: 0 Critical, 0 High, 0 Medium, %d Low\n\n#### 5. VERDICT\n**CONCERNS**\n" % len(lows))
        rows = [{"id": f"F-{i}", "file": "app.js", "line": 3 + i, "category": "style", "impact": "Low", "title": t, "quote": "x"} for i, t in enumerate(lows)]
        write(r, ".critic/findings.jsonl", "".join(json.dumps(x) + "\n" for x in rows))
        return str(r / ".critic/teardown.md"), [re.sub(r"\W+", " ", " ".join(str(x.get(k, "")) for k in FIELDS).lower())[:160] for x in rows]
    clean = [run_(f"c{i}", []) for i in range(2)]
    noisy = [run_(f"n{i}", [f"Invented nit {i}"]) for i in range(2)]
    write(d, "labels.json", json.dumps({k: "hallucinated" for _, ks in noisy for k in ks}))
    sc = lambda *a: subprocess.run([sys.executable, str(EV / "score.py"), *a, "--clean", "1", "--baseline", str(d / "bl.json"), "--labels", str(d / "labels.json")], capture_output=True, text=True, encoding="utf-8")
    assert sc(*[t for t, _ in clean], "--set-baseline").returncode == 0
    bl = json.loads((d / "bl.json").read_text(encoding="utf-8"))["clean1"]
    assert bl["fp_clean"] == 0 and bl["fp_clean_low"] == 0, ("the baseline records Low false alarms", bl)
    g = sc(*[t for t, _ in noisy], "--gate")
    assert g.returncode == 1 and "Low false alarms" in g.stdout, ("two runs that each add a false Low fail the gate (it passed before: only Critical/High/Medium counted)", g.stdout)
    assert sc(*[t for t, _ in clean], "--gate").returncode == 0, "the same clean runs as the baseline still pass"
    un = [run_(f"u{i}", [f"Unjudged nit {i}"]) for i in range(2)]
    g = sc(*[t for t, _ in un], "--gate")
    assert g.returncode == 1 and "Low false alarms" in g.stdout, ("an unlabelled Low counts as a false alarm until it is labelled, as a Medium does: never a pass", g.stdout)
    write(d, "bl.json", json.dumps({"clean1": {"fp_clean": 0, "false_block": 0, "stamp": {}, "scoring": "strict"}}))
    g = sc(*[t for t, _ in clean], "--gate")
    assert g.returncode == 3 and "counts Low false alarms" in g.stdout, ("a baseline recorded before Lows were counted can't vouch for them", g.stdout)
    md = d / "md"; write(md, ".critic/teardown.md", "**CONCERNS** · Counts: 0 Critical, 0 High, 0 Medium, 2 Low\n\n- **C1** `app.js:3` | **IMPACT: Low** | a nit\n- **C2** `app.js:4` | **IMPACT: Low** | another nit\n")
    write(d, "bl.json", json.dumps({"clean1": {"fp_clean": 0, "fp_clean_low": 0, "false_block": 0, "stamp": {}, "scoring": "strict"}}))
    o = sc(str(md / ".critic/teardown.md")).stdout
    assert "2 Low" in o and "BELOW BASELINE" in o and "fp_clean_low 2.00" in o, ("a teardown with no findings.jsonl has its Lows counted too", o)
