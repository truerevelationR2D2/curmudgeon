"""devtrace sampler: watches the machine while a traced command runs (development only, never shipped).

Every DEVTRACE_EVERY seconds (default 2) it writes one line to $DEVTRACE_DIR/samples.jsonl: load, free memory, free
disk in the working folder, and every process in the traced command's tree (pid, parent, state, CPU seconds, memory,
age, command). A process that has been alive longer than DEVTRACE_HANG seconds (default 20) and used no CPU over the
last DEVTRACE_STILL samples (default 5) is written as a "stalled" event once, with what it is waiting on (its kernel
wait channel on Linux) and its open files, which is what a hang looks like from outside.

usage: python3 sampler.py ROOT_PID     (devtrace run starts it; it stops when ROOT_PID is gone or on SIGTERM)
Linux reads /proc; elsewhere it falls back to `ps`.
"""
import json, os, shutil, signal, subprocess, sys, time

OUT = os.environ["DEVTRACE_DIR"]; EVERY = float(os.environ.get("DEVTRACE_EVERY", "2")); HANG = float(os.environ.get("DEVTRACE_HANG", "20"))
STILL = int(os.environ.get("DEVTRACE_STILL", "5")); ROOT = int(sys.argv[1]); TICK = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100
LOG = os.path.join(OUT, "samples.jsonl"); stop = False
signal.signal(signal.SIGTERM, lambda *a: globals().__setitem__("stop", True))


def emit(rec):
    with open(LOG, "a", encoding="utf-8") as f: f.write(json.dumps(rec, default=str) + "\n")


def procs_linux():
    boot = float(open("/proc/uptime").read().split()[0]); out = {}
    for d in os.listdir("/proc"):
        if not d.isdigit(): continue
        try:
            st = open(f"/proc/{d}/stat").read(); r = st.rfind(")"); f = st[r + 2:].split()
            cmd = open(f"/proc/{d}/cmdline", "rb").read().replace(b"\0", b" ").decode("utf-8", "replace").strip() or st[st.find("(") + 1:r]
            out[int(d)] = {"ppid": int(f[1]), "state": f[0], "cpu": (int(f[11]) + int(f[12])) / TICK,
                           "rss_kb": int(f[21]) * os.sysconf("SC_PAGE_SIZE") // 1024, "age": round(boot - int(f[19]) / TICK, 1), "cmd": cmd[:300]}
        except Exception: continue
    return out


def procs_ps():
    out = {}
    try:
        txt = subprocess.run(["ps", "-axo", "pid=,ppid=,state=,time=,rss=,etime=,command="], capture_output=True, text=True, timeout=10).stdout
    except Exception: return out
    def secs(s):
        d, _, s = s.rpartition("-"); parts = [float(x) for x in s.split(":")]
        v = 0
        for p in parts: v = v * 60 + p
        return v + (int(d) * 86400 if d else 0)
    for line in txt.splitlines():
        p = line.split(None, 6)
        if len(p) < 7: continue
        try: out[int(p[0])] = {"ppid": int(p[1]), "state": p[2][:1], "cpu": secs(p[3]), "rss_kb": int(p[4]), "age": secs(p[5]), "cmd": p[6][:300]}
        except ValueError: continue
    return out


def tree(all_, root):
    keep, kids = {}, {}
    for pid, p in all_.items(): kids.setdefault(p["ppid"], []).append(pid)
    todo = [root]
    while todo:
        pid = todo.pop()
        if pid in all_ and pid not in keep: keep[pid] = all_[pid]; todo += kids.get(pid, [])
    return keep


def detail(pid):
    d = {}
    try: d["wchan"] = open(f"/proc/{pid}/wchan").read().strip()
    except Exception: pass
    try: d["files"] = sorted({os.readlink(f"/proc/{pid}/fd/{x}") for x in os.listdir(f"/proc/{pid}/fd")})[:40]
    except Exception: pass
    return d


def main():
    read = procs_linux if os.path.isdir("/proc/self") else procs_ps
    hist, flagged = {}, set()
    while not stop:
        all_ = read(); mine = tree(all_, ROOT)
        if ROOT not in all_: break
        try: la = os.getloadavg()
        except Exception: la = None
        try: free_disk = shutil.disk_usage(os.getcwd()).free // (1 << 20)
        except Exception: free_disk = None
        mem = None
        try:
            for line in open("/proc/meminfo"):
                if line.startswith("MemAvailable"): mem = int(line.split()[1]) // 1024
        except Exception: pass
        emit({"ev": "sample", "t": round(time.time(), 2), "load": la, "mem_free_mb": mem, "disk_free_mb": free_disk,
              "n": len(mine), "procs": {str(k): v for k, v in mine.items() if k != os.getpid()}})
        kids = {}
        for pid, p in mine.items(): kids.setdefault(p["ppid"], []).append(pid)
        def subtree_cpu(pid):  # a parent waiting on a busy child isn't stalled: count the CPU of its whole subtree
            tot, todo = 0.0, [pid]
            while todo:
                q = todo.pop(); tot += mine[q]["cpu"]; todo += kids.get(q, [])
            return tot
        for pid, p in mine.items():
            h = hist.setdefault(pid, []); h.append(subtree_cpu(pid)); del h[:-STILL]
            if pid != os.getpid() and pid not in flagged and p["age"] > HANG and len(h) == STILL and h[-1] - h[0] < 0.01 and p["state"] in ("S", "D", "I"):
                flagged.add(pid); emit({"ev": "stalled", "t": round(time.time(), 2), "pid": pid, **p, **detail(pid)})
        time.sleep(EVERY)


if __name__ == "__main__":
    main()
