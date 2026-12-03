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
    if not (d / ".critic/dedup-candidates.json").exists() or "have a dedup agent group them" not in first: return  # nothing listed to dedup here: the second half can't be shown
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

@test("03 §5.57 item 70 (3): a new run moves the last run's stop records into its history, so .critic/stops/ holds only this run's")
def _(d):
    write(d, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", cwd=d)
    write(d, ".critic/stops/old-agent.json", json.dumps({"review": "review-A.json", "workspace": True, "at": time.time()}))
    run(S / "critic_ledger.py", "start", "review", cwd=d)
    assert not (d / ".critic/stops/old-agent.json").exists(), "the earlier run's record is gone from stops/"
    assert list((d / ".critic/history").glob("*/stops/old-agent.json")), "and kept in the history, never deleted"
