"""Curmudgeon's script tests, part 18: release 5.10.4, three fixes from the 5.10.3 Windows acceptance run (03 §5.57
item 70). Run plugin/tests/run_tests.py, which defines the helpers and runs every part. Not runnable on its own."""

@test("03 §5.57 item 70 (1): after a dedup pass that found no repeats, the tally doesn't ask for the dedup pass again; before one, it does")
def _(d):
    write(d, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", cwd=d)
    rows = {L: [finding(line=i, quote=q, title=t)] for L, i, q, t in (("A", 1, "const list = document.getElementById('list');", "List element read before the DOM is ready"),
                                                                       ("B", 2, "list.innerHTML = `<li>${n.title}</li>`;", "Titles are written as HTML"),
                                                                       ("C", 4, "const price = total * 1.0825;", "Tax rate hard-coded in render code"))}
    for L, r in rows.items(): write(d, f".critic/reviews/review-{L}.json", json.dumps(r))
    revs = [f".critic/reviews/review-{L}.json" for L in "ABC"]
    first = run(S / "critic_merge.py", "tally", *revs, "--no-scan", cwd=d).stdout
    assert (d / ".critic/dedup-candidates.json").exists() and "have a dedup agent group them" in first, ("the first tally lists candidates and asks for the pass, or this test shows nothing (5.10.4 blind review)", first[-400:])
    write(d, ".critic/groups.json", json.dumps({"groups": []}))
    second = run(S / "critic_merge.py", "tally", *revs, "--groups", ".critic/groups.json", "--no-scan", cwd=d).stdout
    assert "have a dedup agent group them" not in second, ("a finished dedup pass with no groups is not asked for again", second[-400:])

@test("03 §5.57 item 70 (2): a verifier's blocked command is listed under 'Blocked, not cut' in counts.md, named as a verifier, as a reviewer's is")
def _(d):
    p = d / "proj"; write(p, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", "--tier", "lite", cwd=p)
    rec = _ws(p, "v1", "verifier"); w = rec["payload"]
    assert "deny" in _rg(p, "Bash", role="verifier", aid="v1", command=f"cd {w} && ls .."), "the guard still refuses it"
    write(p, ".critic/reviews/review-A.json", json.dumps([finding()])); run(S / "critic_merge.py", "tally", ".critic/reviews/review-A.json", "--no-scan", cwd=p)
    write(p, "v.json", "[]"); run(S / "critic_merge.py", "apply", "v.json", cwd=p)
    bl = [l for l in (p / ".critic/counts.md").read_text(encoding="utf-8").splitlines() if l.startswith("Blocked, not cut")]
    assert bl and "verifier v1" in bl[0] and "(verifier)" not in bl[0], ("the verifier's block is listed and named", bl)
    q = d / "proj2"; write(q, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", "--tier", "lite", cwd=q)
    w2 = _ws(q, "v2", "verifier")["payload"]
    o = run(H / "pre_tool.py", cwd=q, stdin=json.dumps({"tool_name": "Bash", "tool_input": {"command": f"cd {w2} && eval 'ls'"}, "cwd": str(q), "agent_type": "curmudgeon:curmudgeon-verifier", "agent_id": "v2"})).stdout
    assert "deny" in o, ("the command list refuses it", o)
    write(q, ".critic/reviews/review-A.json", json.dumps([finding()])); run(S / "critic_merge.py", "tally", ".critic/reviews/review-A.json", "--no-scan", cwd=q)
    write(q, "v.json", "[]"); run(S / "critic_merge.py", "apply", "v.json", cwd=q)
    bl = [l for l in (q / ".critic/counts.md").read_text(encoding="utf-8").splitlines() if l.startswith("Blocked, not cut")]
    assert bl and "verifier v2" in bl[0], ("a command the command list refused is named as the verifier's too (5.10.4 blind review)", bl)

@test("03 §5.57 item 70 (3): a new run moves the last run's stop records into its history, so .critic/stops/ holds only this run's")
def _(d):
    write(d, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", cwd=d)
    write(d, ".critic/stops/old-agent.json", json.dumps({"review": "review-A.json", "workspace": True, "at": time.time()}))
    run(S / "critic_ledger.py", "start", "review", cwd=d)
    assert not (d / ".critic/stops/old-agent.json").exists(), "the earlier run's record is gone from stops/"
    assert list((d / ".critic/history").glob("*/stops/old-agent.json")), "and kept in the history, never deleted"
    write(d, ".critic/stops/round-agent.json", json.dumps({"review": "review-B.json", "workspace": True, "at": time.time()}))
    run(S / "critic_ledger.py", "round", cwd=d)
    assert not (d / ".critic/stops/round-agent.json").exists() and list((d / ".critic/history").glob("*/stops/round-agent.json")), "a new round moves them too (5.10.4 blind review)"
    write(d, ".critic/stops/again.json", json.dumps({"review": "review-C.json", "workspace": True, "at": time.time()}))
    run(S / "critic_ledger.py", "start", "review", cwd=d); write(d, ".critic/stops/again2.json", "{}"); run(S / "critic_ledger.py", "start", "review", cwd=d)
    assert len(list((d / ".critic/history").glob("*/stops/*.json"))) == 4, ("no earlier archive is overwritten", sorted(str(x.relative_to(d)) for x in (d / ".critic/history").glob("*/stops/*.json")))

@test("5.10.4 CI on #63 (Windows): a PermissionError on the marks lock while no lock is there (another writer's lock was just deleted) is retried, not taken for a denied folder, so four writers at once lose no mark")
def _(d):
    _run17(d)
    gone = ("_o = os.open\nn = [0]\ndef fo(p, *a, **k):\n    if str(p).endswith('marks.lock') and n[0] < 3:\n        n[0] += 1; raise PermissionError(13, 'delete pending')\n"
            "    return _o(p, *a, **k)\nos.open = fo")
    mk, _e = _mark17(d, "the scan report", gone)
    assert mk.startswith("cm-") and mk in json.loads((d / ".critic/proctor/marks.json").read_text(encoding="utf-8"))["marks"], ("a lock that was being deleted is waited out", mk)
    assert not (d / ".critic/proctor/unmarked.jsonl").exists(), "and nothing is noted as unmarked"
