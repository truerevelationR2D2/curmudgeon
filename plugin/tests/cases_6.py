"""Curmudgeon's script tests, part 6: batch 4 of the combined review of 29 Oct 2026, cost, process and platforms (03
§5.56, items 22-25, 27 and 28). Run plugin/tests/run_tests.py, which defines the helpers and runs every part. Not runnable on its
own. Each test here failed on the code before the change."""

@test("§5.56 item 22: one PreToolUse process runs the blindness guard and the stuck refusal; calls that aren't Curmudgeon's return at once with no output")
def _(d):
    hooks = json.loads((H / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    cmds = [hook_cmd(h) for ev in ("PreToolUse", "PostToolUse") for m in hooks.get(ev, []) for h in m.get("hooks", [])]
    assert any("pre_tool.py" in c for c in cmds) and any("post_tool.py" in c for c in cmds), cmds
    assert not any(re.search(r"read_guard\.py|stuck\.py", c) for c in cmds), "the two old hooks are replaced, not doubled"
    write(d, ".critic/reviews/review-B.json", "[]"); (d / ".critic/scratch/me").mkdir(parents=True)
    ask = lambda agent, tool="Read", **ti: run(H / "pre_tool.py", cwd=d, stdin=json.dumps({"tool_name": tool, "tool_input": ti, "cwd": str(d), "agent_type": agent, "agent_id": "me"})).stdout
    assert "deny" in ask("curmudgeon:curmudgeon-reviewer", file_path=str(d / ".critic/reviews/review-B.json"))
    assert ask("", file_path=str(d / ".critic/reviews/review-B.json")) == "" and ask("general-purpose", file_path="x") == "", "the user's own calls and other agents: nothing"
    write(d, ".critic/ledger.json", json.dumps({"started_at": time.time()}))
    assert "deny" in ask("", tool="Agent", subagent_type="fork"), "the fork check still sees the main session's Agent calls"

@test("§5.56 item 25: every design ruling the plugin's code, tests and eval kit cite is in plugin/RULINGS.md, so a reviewer can look it up")
def _(d):
    cited = set()
    for f in list(HERE.rglob("*.py")) + list((HERE.parent / "eval").glob("*.py")) + list((HERE.parent / "eval").glob("*.md")):
        if f.name != "cases_6.py": cited |= set(re.findall(r"§(5\.\d+|2)\b", f.read_text(encoding="utf-8", errors="replace")))
    idx = (HERE / "RULINGS.md").read_text(encoding="utf-8")
    missing = sorted(c for c in cited if not re.search(rf"^\| §{re.escape(c)}\b", idx, re.M))
    assert cited and not missing, missing

@test("RULINGS.md: every numbered §5.57 item and sub-ruling the plugin, eval kit and docs cite has its own row, so a reader can look each one up", repo=True)
def _(d):
    root = HERE.parent; cited = set()
    files = [f for top in ("plugin", "eval") for f in (root / top).rglob("*") if f.suffix in (".py", ".md") and f.is_file()] + [root / n for n in ("README.md", "CONTRIBUTING.md", "CHANGELOG.md")]
    for f in files:
        if f.name in ("RULINGS.md", "cases_6.py"): continue
        text = f.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"§5\.57 items?\s+(\d+(?:(?:,\s*| and | to |, and )\d+(?!\w))*)", text): cited |= {f" item {n}" for n in re.findall(r"\d+", m.group(1))}; cited |= {f" item {n}" for lo, hi in re.findall(r"(\d+) to (\d+)", m.group(1)) for n in range(int(lo), int(hi) + 1)}  # "items 56 to 58" cites 57 too
        cited |= {f".{n}" for n in re.findall(r"§5\.57\.(\d+)", text)}
    idx = (HERE / "RULINGS.md").read_text(encoding="utf-8")
    missing = sorted(c for c in cited if f"\n| §5.57{c} |" not in idx)
    assert cited and not missing, missing

@test("§5.56 item 24: the eval's list of unmatched findings is scratch state kept outside the source tree", repo=True)
def _(d):
    src = (HERE.parent / "eval" / "score.py").read_text(encoding="utf-8")
    assert ".last-unmatched.json" not in src and "CURMUDGEON_STATE_DIR" in src, "score.py writes its scratch list beside itself"

@test("§5.56 items 23 and 28: CI pins the v7 actions by commit and tests Python 3.9 to 3.15, with Windows and macOS runs", repo=True)
def _(d):
    ci = (HERE.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    for sha in ("3d3c42e5aac5ba805825da76410c181273ba90b1", "6d4fd22b20465ccc0f7354476588e8df7c9ca0e0", "8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce"):
        assert sha in ci, sha
    assert "python: [" + ", ".join(f'"3.{n}"' for n in range(9, 16)) + "]" in ci, "every version from 3.9 to 3.15"
    assert "macos" in ci and "Windows" in ci, "macOS and Windows"
    assert not re.search(r"uses:\s*actions/[\w-]+@v\d", ci), "every action is pinned by commit, not by tag"

@test("§5.56 item 19: the planted key is filled in on each harness's copy, so no arm sees the word PLANTED, and the repository never holds the key", repo=True)
def _(d):
    E = HERE.parent / "eval"; sys.path.insert(0, str(E)); import importlib, plant_keys; importlib.reload(plant_keys)
    shutil.copytree(E / "fixture2", d / "f")
    assert plant_keys.fill(d / "f") == 1 and "PLANTED" not in (d / "f/api.js").read_text(encoding="utf-8") and plant_keys.FAKE_KEY in (d / "f/api.js").read_text(encoding="utf-8")
    assert plant_keys.PLACEHOLDER in (E / "fixture2/api.js").read_text(encoding="utf-8"), "the fixture itself keeps the placeholder"
    for name in ("deathmatch.py", "golden.py"):
        assert re.search(r"copytree\(.*\n\s*plant_keys\.fill\(", (E / name).read_text(encoding="utf-8")) or "plant_keys.fill(dst)" in (E / name).read_text(encoding="utf-8"), f"{name} fills its copy"
    assert run(E / "plant_keys.py", str(E / "fixture2"), cwd=d).returncode != 0, "it never fills in the fixture in the repository"
    assert run(E / "plant_keys.py", str(HERE.parent), cwd=d).returncode != 0, "nor anywhere else in the repository, its own source included"
    write(d, "g/plant_keys.py", f"P = {plant_keys.PLACEHOLDER!r}\n"); plant_keys.fill(d / "g"); assert plant_keys.PLACEHOLDER in (d / "g/plant_keys.py").read_text(encoding="utf-8")

@test("§5.56 batch 3: the answer key credits E02 when a review says the query goes into the URL 'without encoding' (the lite smoke dip), and still not for an unrelated finding on that line", repo=True)
def _(d):
    k = json.loads((HERE.parent / "eval" / "answer_key2.json").read_text(encoding="utf-8"))
    e02 = next(v for n, v in k.items() if n.startswith("E02"))
    hit = lambda text: any(re.search(p, text, re.I) for p in e02["any"])
    for text in ("The status filter is interpolated into the URL without encoding", "query value is never URL-encoded", "The search and status values are not URL-encoded", "no percent-encoding of the query"):
        assert hit(text), text
    for text in ("A live secret key is shipped in client JavaScript", "The fetch has no timeout", "order fields returned by getOrders are rendered without escaping (XSS)",
                 "secret key hard-coded without any encoding or obfuscation"):
        assert not hit(text), f"an unrelated finding near api.js:6 isn't E02: {text}"
