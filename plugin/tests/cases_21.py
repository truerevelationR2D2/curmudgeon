"""Curmudgeon's script tests, part 21: a cheaper lead (03 §5.57 item 89). begin takes a whole folder, runs the setup it
used to ask the lead for, and the dedup agent starts only when it could merge something. The item 94 test
(what plugin.json declares) fails on 5.10.7, the others on 5.10.6. Run plugin/tests/run_tests.py, which defines the
helpers and runs every part. Not runnable on its own."""

def _begin21(d, *a, conf=None, tier="lite"):
    c = conf or pathlib.Path(TMP) / "no-conf"; c.mkdir(parents=True, exist_ok=True)
    return run(S / "critic_run.py", "begin", "--tier", tier, *a, cwd=d, env={"CLAUDE_CONFIG_DIR": str(c)})

@test("item 89: begin with no git change reviews the whole folder the first time, whether it is a clean repository (what git tracks, nothing it ignores) or no repository at all")
def _(d):
    r0 = d / "plain"; write(r0, "src/app.js", APP); write(r0, "node_modules/x/i.js", "var a;\n")
    r = _begin21(r0); assert r.returncode == 0 and "the whole folder is the payload: 1 file(s)" in r.stdout, r.stdout[-600:] + r.stderr[-300:]
    assert json.loads((r0 / ".critic/change-map.json").read_text(encoding="utf-8"))["files"] == ["src/app.js"]
    g = d / "repo"; write(g, "src/app.js", APP); write(g, ".gitignore", "build.js\n"); write(g, "build.js", "var made;\n")
    G = ["git", "-c", "user.email=t@example.invalid", "-c", "user.name=t"]
    for c in (["git", "init", "-q", "."], ["git", "add", "src", ".gitignore"], [*G, "commit", "-qm", "Add the list"]): subprocess.run(c, cwd=g, check=True, capture_output=True)
    r = _begin21(g); assert r.returncode == 0, r.stdout[-600:] + r.stderr[-300:]
    assert sorted(json.loads((g / ".critic/change-map.json").read_text(encoding="utf-8"))["files"]) == [".gitignore", "src/app.js"], "an ignored file is never the payload"
    write(g, "src/new.js", "const n = 1;\n"); r = _begin21(g)
    assert json.loads((g / ".critic/change-map.json").read_text(encoding="utf-8"))["files"] == ["src/new.js"], "a change is still reviewed on its own"

@test("item 89: a whole folder too big to review unasked is refused with its size, nothing is started, and naming the files still works")
def _(d):
    for i in range(61): write(d, f"src/f{i}.js", "const a = 1;\n")
    r = _begin21(d); out = r.stdout + r.stderr
    assert r.returncode != 0 and "61 files" in out and "--files" in out, out[-500:]
    assert not (d / ".critic/ledger.json").exists() and not (d / ".critic/briefs").exists(), "no run was started"
    assert _begin21(d, "--files", "src").returncode == 0
    m = d / "min"; write(m, "app.js", "var a=1;" * 60_000); r = _begin21(m); assert r.returncode != 0 and "480 KB" in r.stdout + r.stderr, ("one long line is still a big file", r.stdout[-300:] + r.stderr[-300:])

@test("item 89: an empty diff is not always no change: with --base, a repository git can't read, or only a binary file changed, begin never takes the whole folder")
def _(d):
    G = ["git", "-c", "user.email=t@example.invalid", "-c", "user.name=t"]; g = d / "g"; write(g, "src/app.js", APP); (g / "logo.png").write_bytes(b"\x89PNG\0\1")
    for c in (["git", "init", "-q", "."], ["git", "add", "."], [*G, "commit", "-qm", "Add the list"]): subprocess.run(c, cwd=g, check=True, capture_output=True)
    r = run(S / "critic_map.py", "--base", "HEAD", "--whole-if-unchanged", cwd=g); assert r.returncode == 2 and "nothing changed" in r.stdout and not (g / ".critic/change-map.json").exists(), (r.stdout, r.stderr)
    assert run(S / "critic_map.py", "--whole-if-unchanged", cwd=g).returncode == 0, "the same folder with no --base is taken whole"
    (g / "logo.png").write_bytes(b"\x89PNG\0\2"); r = _begin21(g); assert r.returncode != 0 and "none this review can read as text" in r.stderr, (r.stdout[-300:], r.stderr[-300:])
    ig = d / "ig"; write(ig, "keep.txt", "x\n"); write(ig, ".gitignore", "proj/\n"); write(ig, "proj/app.js", APP)
    for c in (["git", "init", "-q", "."], ["git", "add", "."], [*G, "commit", "-qm", "Start"]): subprocess.run(c, cwd=ig, check=True, capture_output=True)
    r = _begin21(ig / "proj"); assert r.returncode != 0 and "tracks no text file here" in r.stderr and "--files" in r.stderr, (r.stdout[-300:], r.stderr[-300:])
    s = d / "s"; write(s, "src/app.js", APP); write(s, "lib/a.js", "var a;\n")
    for c in (["git", "init", "-q", "lib"], ["git", "-C", "lib", "add", "."], ["git", "-C", "lib", *G[1:], "commit", "-qm", "One"], ["git", "init", "-q", "."], ["git", "add", "."], [*G, "commit", "-qm", "With a submodule"], ["git", "-C", "lib", *G[1:], "commit", "-q", "--allow-empty", "-m", "Two"]): subprocess.run(c, cwd=s, check=True, capture_output=True)
    r = _begin21(s); assert r.returncode != 0 and "a submodule moved to another commit" in r.stderr, (r.stdout[-300:], r.stderr[-300:])
    b = d / "b"; write(b, "src/app.js", APP); write(b, ".git", "gitdir: /nowhere/at/all\n"); r = _begin21(b)
    assert r.returncode != 0 and "git couldn't read it" in r.stderr and not (b / ".critic/ledger.json").exists(), (r.stdout[-300:], r.stderr[-300:])

@test("item 89: a whole folder isn't a change, so none of its findings is called pre-existing or introduced")
def _(d):
    write(d, "src/app.js", APP); _begin21(d); cm = json.loads((d / ".critic/change-map.json").read_text(encoding="utf-8")); assert cm["mode"] == "files" and cm["base"] is None, cm
    write(d, ".critic/scan/report.json", json.dumps({"findings": [], "degraded": []})); write(d, ".critic/reviews/review-A.json", json.dumps([finding(impact="Medium", verified="executed")]))
    run(S / "critic_run.py", "next", cwd=d); t = json.loads((d / ".critic/tally.json").read_text(encoding="utf-8")); assert len(t["kept"] + t["contested"]) == 1
    run(S / "critic_run.py", "next", cwd=d); assert "re-existing" not in ((d / ".critic/counts.md").read_text(encoding="utf-8") if (d / ".critic/counts.md").exists() else "") and not any(f.get("origin") for f in t["kept"] + t["contested"])

@test("item 89: begin --page leaves the checks to the lead, with the page in the command, and --page with no page stops before anything is written")
def _(d):
    write(d, "src/app.js", APP); r = _begin21(d, "--files", "src/app.js", "--page", "https://test.example/")
    assert r.returncode == 0 and "yours to run" in r.stdout and "--page https://test.example/" in r.stdout.replace("'", "") and not (d / ".critic/scan/report.json").exists(), r.stdout[-700:]
    e = d / "e"; write(e, "src/app.js", APP); r = _begin21(e, "--files", "src/app.js", "--page")
    assert r.returncode != 0 and "--page needs a page" in r.stderr and "Traceback" not in r.stderr and not (e / ".critic").exists(), r.stderr[-300:]

@test("item 89: begin runs the scripted checks itself and shows their FAIL rows, so the lead isn't told to run them; checks that don't finish leave no process or stale report, and the command is printed instead")
def _(d):
    write(d, "src/app.js", "function go(input) {\n  return eval(input);\n}\n"); r = _begin21(d, "--files", "src/app.js")
    assert "the scripted checks are done" in r.stdout and "early results" in r.stdout and "run_in_background" not in r.stdout, r.stdout[-900:]
    L = json.loads((d / ".critic/ledger.json").read_text(encoding="utf-8")); assert (d / ".critic/scan/report.json").stat().st_mtime >= L["started_at"]
    write(d, ".critic/reviews/review-A.json", "[]"); n = run(S / "critic_run.py", "next", cwd=d).stdout
    assert "scripted checks have not written" not in n and "kept 1" in n, n[-500:]
    import critic_run as cr
    old = cr.SCAN_WAIT, cr.ROOT, cr.D, cr.SCAN, cr.HERE; slow = d / "slow"; write(slow, "critic_scan.py", "import os, time\nopen(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'started'), 'w').write(str(os.getpid()))\ntime.sleep(45)\nopen(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ended'), 'w').close()\n")
    try:
        cr.SCAN_WAIT, cr.ROOT, cr.D, cr.SCAN, cr.HERE = 3, d, d / ".critic", d / ".critic/scan/report.json", slow
        t0 = time.time(); why = cr.run_scan(False, t0); took = time.time() - t0
        assert "need more than 3 seconds" in why and (slow / "started").exists() and took < 30, ("begin didn't wait for the checks", why, took)
        if os.name != "nt":
            pid = int((slow / "started").read_text(encoding="utf-8")); time.sleep(0.5)
            try: os.kill(pid, 0); alive = True
            except ProcessLookupError: alive = False
            assert not alive, "the checks were stopped, not left running beside the ones the lead is told to start"
        cr.SCAN_WAIT, cr.HERE = 60, old[4]; why = cr.run_scan(False, time.time() + 999); assert "wrote no report" in why, "an earlier run's report is never this run's"
    finally: cr.SCAN_WAIT, cr.ROOT, cr.D, cr.SCAN, cr.HERE = old

@test("item 89: with no Claude Code sandbox in sight begin records tripwire-only itself, saying it wasn't probed; any mention of a sandbox, an unreadable settings file, or the owner's require still gets the probe")
def _(d):
    a = d / "a"; write(a, "src/app.js", APP); r = _begin21(a, "--files", "src/app.js"); b = json.loads((a / ".critic/boundary.json").read_text(encoding="utf-8"))
    assert b["result"] == "tripwire-only" and b["probed"] is False and " probe;" not in r.stdout and "boundary: tripwire-only" in r.stdout, (b, r.stdout[-700:])
    if os.name != "nt":
        c = d / "conf"; write(c, "settings.json", '{"sandbox": {"enabled": true}}')
        e = d / "e"; write(e, "src/app.js", APP); r = _begin21(e, "--files", "src/app.js", conf=c)
        assert " probe;" in r.stdout and not (e / ".critic/boundary.json").exists(), "a sandbox that may be on is probed, never assumed"
        f = d / "f"; write(f, "src/app.js", APP); write(f, ".claude/settings.local.json", '{"sandbox": {}}'); r = _begin21(f, "--files", "src/app.js"); assert " probe;" in r.stdout, r.stdout[-400:]
        g = d / "g"; write(g, "src/app.js", APP); (g / ".claude/settings.json").mkdir(parents=True); r = _begin21(g, "--files", "src/app.js"); assert " probe;" in r.stdout, "a settings file that can't be read may say anything"
    h = d / "h"; write(h, "src/app.js", APP); run(S / "critic_ledger.py", "boundary", "require", cwd=h); r = _begin21(h, "--files", "src/app.js")
    assert " probe;" in r.stdout and not (h / ".critic/boundary.json").exists(), "an owner who requires the boundary always gets the check"

@test("item 89: the dedup agent is asked for only when findings came from more than one source: one reviewer's findings are never merged, so grouping them can't change a count")
def _(d):
    two = [finding(impact="High"), finding(impact="Medium", line=4, quote="const price = total * 1.0825;", title="Tax rate is hard-coded", category="logic", failing_case="a customer outside the state is charged 8.25%")]
    write(d, "src/app.js", APP); _begin21(d, "--files", "src/app.js"); write(d, ".critic/scan/report.json", json.dumps({"findings": [], "degraded": []}))
    write(d, ".critic/reviews/review-A.json", json.dumps(two)); n = run(S / "critic_run.py", "next", cwd=d).stdout
    assert "curmudgeon-dedup" not in n and "dedup:" not in n and "curmudgeon-verifier" in n, n[-600:]
    t = json.loads((d / ".critic/tally.json").read_text(encoding="utf-8")); assert t["dedup_can_merge"] is False
    ids = [x["id"] for L in json.loads((d / ".critic/dedup-candidates.json").read_text(encoding="utf-8"))["findings_by_file"].values() for x in L]
    before = sorted(f["id"] for f in t["kept"] + t["contested"]); write(d, ".critic/groups.json", json.dumps({"groups": [ids]}))
    run(S / "critic_merge.py", "tally", ".critic/reviews/review-A.json", "--scan", ".critic/scan/report.json", "--groups", ".critic/groups.json", cwd=d)
    t = json.loads((d / ".critic/tally.json").read_text(encoding="utf-8")); assert sorted(f["id"] for f in t["kept"] + t["contested"]) == before and len(before) == 2, "grouping one reviewer's findings changes nothing"
    e = d / "full"; write(e, "src/app.js", APP); _begin21(e, "--files", "src/app.js", tier="full"); write(e, ".critic/scan/report.json", json.dumps({"findings": [], "degraded": []}))
    write(e, ".critic/reviews/review-A.json", json.dumps(two[:1])); write(e, ".critic/reviews/review-B.json", json.dumps(two[1:])); write(e, ".critic/reviews/review-C.json", "[]")
    n = run(S / "critic_run.py", "next", cwd=e).stdout; assert "curmudgeon-dedup" in n, ("two reviewers' findings can be one issue", n[-600:])

# Addresses in the shipped scripts that are never contacted: the changelog link check_updates.py prints, and scope.py's example.
NOT_CONTACTED = {("check_updates.py", "github.com"), ("scope.py", "staging.example.com")}

def _web_use(name, text):
    """(hosts named in https:// addresses, whether the file opens a connection itself). Any spelling of an address counts, so
    a new one has to be declared in plugin.json or named above."""
    hosts = {h for h in re.findall(r"https://([\w-]+(?:\.[\w-]+)+)", text) if (name, h) not in NOT_CONTACTED}
    return hosts, bool(re.search(r"urlopen|build_opener|HTTPS?Connection|create_connection|import (?:requests|httpx|aiohttp|ftplib)", text))

@test("item 94: plugin.json points at the icon, the documentation, support and the privacy policy, and lists exactly the hosts built into the scripts, each explained in PRIVACY.md; a new address or a new file that opens a connection fails")
def _(d):
    root = pathlib.Path(S).parents[2]; m = json.loads((root / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    icon = root / m["icon"]; assert m["icon"].startswith("./") and icon.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", m["icon"]
    for k in ("documentationUrl", "supportUrl", "privacyPolicyUrl"): assert m[k].startswith((m["repository"] + "/", m["repository"] + "#")), (k, m[k])
    assert m["privacyPolicyUrl"].endswith("/plugin/PRIVACY.md") and (root / "PRIVACY.md").is_file()
    assert "engines" not in m, "Claude Code 2.0.15 to 2.1.75 refuses a manifest with engines"
    feeds = json.loads((root / "skills/review/references/feed-rules.json").read_text(encoding="utf-8"))
    hosts = set(re.findall(r'"url": "https://([^/"]+)', json.dumps(feeds))); openers = set()
    for p in [*(root / "skills").rglob("*.py"), *(root / "hooks").glob("*.py")]:
        h, opens = _web_use(p.name, p.read_text(encoding="utf-8")); hosts |= h; openers |= {p.name} if opens else set()
    assert set(m["network"]["hosts"]) == hosts and len(hosts) == 4, (sorted(hosts), m["network"]["hosts"])
    assert openers == {"check_updates.py", "scan_deps.py", "security_feed.py"}, ("a new file opens connections: declare what it contacts", sorted(openers))
    policy = (root / "PRIVACY.md").read_text(encoding="utf-8"); assert all(f"`{h}`" in policy for h in hosts), "each host is explained in the privacy policy"
    for new in ('API_URL = "https://deps.example.net/v3"', 'url = "https://deps.example.net/x"', 'Request(url="https://deps.example.net")'):
        assert _web_use("scan_deps.py", new)[0] == {"deps.example.net"}, new
    assert _web_use("x.py", 'http.client.HTTPSConnection("deps.example.net")')[1]

@test("item 102: the README's December match rows, and the write-up's tables, are the numbers eval/heldout/results-2026-12-24.json gives", repo=True)
def _(d):
    import importlib.util
    root = HERE.parent; spec = importlib.util.spec_from_file_location("match_stats", root / "eval/heldout/match_stats.py"); ms = importlib.util.module_from_spec(spec); spec.loader.exec_module(ms)
    data = json.loads((root / "eval/heldout/results-2026-12-24.json").read_text(encoding="utf-8")); assert len(data["findings"]) == 594 and len(data["cases"]) == 24
    names = {"Plain Claude, Sonnet 5.6": "plain", "Curmudgeon 5.10.8, lite, verifier sees one file": "lite, one file", "Curmudgeon 5.10.8, lite, verifier sees the whole project": "lite, whole project"}
    for readme in (root / "README.md", root / "plugin/README.md"):
        rows = [[c.strip() for c in l.strip("|").split("|")] for l in readme.read_text(encoding="utf-8").splitlines() if l.startswith("|")]; rows = {r[0]: r[1:] for r in rows if r[0] in names}
        assert set(rows) == set(names), (readme, set(names) - set(rows))
        for name, view in names.items():
            c = ms.count(data, view)
            assert rows[name] == [f"{c['known']} of 48", f"{100 * c['real'] / c['reported']:.1f}% of {c['reported']}", str(c["wrong"]), f"{c['serious_real']} of {c['serious']}", f"${ms.cost(data, view):.2f}"], (name, rows[name], c)
    doc = (root / "eval/heldout/results-2026-12-24.md").read_text(encoding="utf-8"); C = [ms.count(data, v) for v in ("plain", "lite, one file", "lite, whole project", "lite, not verified")]
    row = lambda label, cells: "| " + " | ".join([label, *cells]) + " |"
    for want in (row("Findings reported", [str(c["reported"]) for c in C]), row("Real", [f"{c['real']} ({100 * c['real'] / c['reported']:.1f}%)" for c in C]), row("Trivial", [str(c["trivial"]) for c in C]),
                 row("Wrong", [str(c["wrong"]) for c in C]), row("Real, of those rated Critical or High", [f"{c['serious_real']} of {c['serious']}" for c in C]), row("Known bugs found", [f"{c['known']} of 48" for c in C]),
                 row("Known bugs rated Critical or High", [str(c["known_serious"]) for c in C])): assert want in doc, want
    I = [ms.intervals(data, v) for v in ("lite, one file", "lite, whole project")]
    for label, key, fmt in (("Real share, in points", "real_points", "{:+.1f} to {:+.1f}"), ("Wrong findings", "wrong", "{:+d} to {:+d}"), ("Known bugs", "known", "{:+d} to {:+d}")):
        assert row(label, [fmt.format(*i[key]) for i in I]) in doc, (label, [i[key] for i in I])

@test("item 103: the README's whole-project match rows, and the write-up's tables, are the numbers eval/heldout/results-2026-12-26.json gives", repo=True)
def _(d):
    import importlib.util
    root = HERE.parent; spec = importlib.util.spec_from_file_location("match_stats", root / "eval/heldout/match_stats.py"); ms = importlib.util.module_from_spec(spec); spec.loader.exec_module(ms)
    data = json.loads((root / "eval/heldout/results-2026-12-26.json").read_text(encoding="utf-8")); assert len(data["findings"]) == 638 and len(data["cases"]) == 24
    assert ms.views(data) == ["plain", "lite, whole project", "lite, not verified"], ms.views(data)
    names = {"Plain Claude, Sonnet 5.6, whole project": "plain", "Curmudgeon 5.10.8, lite, whole project": "lite, whole project"}
    for readme in (root / "README.md", root / "plugin/README.md"):
        rows = [[c.strip() for c in l.strip("|").split("|")] for l in readme.read_text(encoding="utf-8").splitlines() if l.startswith("|")]; rows = {r[0]: r[1:] for r in rows if r[0] in names}
        assert set(rows) == set(names), (readme, set(names) - set(rows))
        for name, view in names.items():
            c = ms.count(data, view)
            assert rows[name] == [f"{c['known']} of 48", f"{100 * c['real'] / c['reported']:.1f}% of {c['reported']}", str(c["wrong"]), f"{c['serious_real']} of {c['serious']}", f"${ms.cost(data, view):.2f}"], (name, rows[name], c)
        lite, plain = ms.count(data, "lite, whole project"), ms.count(data, "plain"); text = readme.read_text(encoding="utf-8")
        assert f"lite cost {ms.cost(data, 'lite, whole project') / ms.cost(data, 'plain'):.2f} times as much" in text and f"{lite['known_serious']} of its {lite['known']} catches were at Critical or High, against {plain['known_serious']} of plain" in text
    doc = (root / "eval/heldout/results-2026-12-26.md").read_text(encoding="utf-8"); V = ("plain", "lite, whole project", "lite, not verified"); C = [ms.count(data, v) for v in V]
    row = lambda label, cells: "| " + " | ".join([label, *cells]) + " |"
    for want in (row("Findings reported", [str(c["reported"]) for c in C]), row("Real", [f"{c['real']} ({100 * c['real'] / c['reported']:.1f}%)" for c in C]), row("Trivial", [str(c["trivial"]) for c in C]),
                 row("Wrong", [str(c["wrong"]) for c in C]), row("Real, of those rated Critical or High", [f"{c['serious_real']} of {c['serious']}" for c in C]), row("Known bugs found", [f"{c['known']} of 48" for c in C]),
                 row("Known bugs rated Critical or High", [str(c["known_serious"]) for c in C]), row("Cost a review, without the lead", [f"${ms.cost(data, v):.2f}" for v in V])): assert want in doc, want
    i = ms.intervals(data, "lite, whole project")
    for label, key, fmt in (("Real share, in points", "real_points", "{:+.1f} to {:+.1f}"), ("Wrong findings", "wrong", "{:+d} to {:+d}"), ("Known bugs", "known", "{:+d} to {:+d}")): assert row(label, [fmt.format(*i[key])]) in doc, (label, i[key])
