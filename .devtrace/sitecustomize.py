"""devtrace: a development-only tracer for Curmudgeon. Never shipped in the plugin or merged to main.

Python imports a module named sitecustomize at start-up when it is on sys.path, so `devtrace run` puts this folder on
PYTHONPATH and every Python process under it (Curmudgeon's hooks, its scripts, the tests and their children) records,
to $DEVTRACE_DIR/events.jsonl, one line per event:
  start   the process began: pid, parent, argv, folder, Python version
  sub     a subprocess it started finished (or failed to start): argv, time, exit code
  end     the process ended: exit code (or the uncaught exception), wall time, CPU time, peak memory
and, for a process still running after DEVTRACE_HANG seconds (default 20), the stacks of all its threads every
DEVTRACE_HANG seconds to $DEVTRACE_DIR/stacks-<pid>.txt, so a hang shows where it is stuck.

It does nothing when DEVTRACE_DIR isn't set, and every part is wrapped so a fault in the tracer never changes what the
traced program does (python -I and -S runs skip it, as Python skips sitecustomize there).
"""
import os

_DIR = os.environ.get("DEVTRACE_DIR")
if _DIR:
    try:
        import atexit, faulthandler, json, sys, threading, time
        _T0, _C0, _PID = time.time(), time.process_time(), os.getpid()
        _LOG = os.path.join(_DIR, "events.jsonl")
        _MAX = 3800  # one line stays under the 4096-byte atomic append size, so parallel processes never interleave

        def _emit(kind, **f):
            try:
                f.update(ev=kind, t=round(time.time(), 3), pid=_PID)
                line = json.dumps(f, default=str)
                if len(line) > _MAX:
                    for k in ("argv", "err", "cmd"):
                        if k in f: f[k] = str(f[k])[:600] + "..."
                    line = json.dumps(f, default=str)[:_MAX]
                fd = os.open(_LOG, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
                try: os.write(fd, (line + "\n").encode("utf-8", "replace"))
                finally: os.close(fd)
            except Exception:
                pass

        _emit("start", ppid=os.getppid(), argv=sys.argv if hasattr(sys, "argv") else [], cwd=os.getcwd(),
              py=sys.version.split()[0], exe=sys.executable)

        _exit = {"code": 0, "exc": None}
        _real_exit = sys.exit
        def _sys_exit(code=0):
            _exit["code"] = code
            _real_exit(code)
        sys.exit = _sys_exit
        _real_hook = sys.excepthook
        def _hook(t, v, tb):
            if not issubclass(t, SystemExit): _exit["exc"] = f"{t.__name__}: {str(v)[:300]}"
            _real_hook(t, v, tb)
        sys.excepthook = _hook

        def _end():
            try:
                try:
                    import resource
                    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                except Exception: rss = None
                code = _exit["code"]
                if code is not None and not isinstance(code, int): code = 1  # sys.exit("message") exits 1
                _emit("end", rc=code, exc=_exit["exc"], wall=round(time.time() - _T0, 3),
                      cpu=round(time.process_time() - _C0, 3), maxrss_kb=rss, threads=threading.active_count())
                faulthandler.cancel_dump_traceback_later()
            except Exception:
                pass
        atexit.register(_end)

        _hang = float(os.environ.get("DEVTRACE_HANG", "20") or 20)
        if _hang > 0:
            _sp = os.path.join(_DIR, f"stacks-{_PID}.txt")
            _sf = open(_sp, "w", encoding="utf-8")
            _sf.write(f"# pid {_PID} argv {sys.argv if hasattr(sys, 'argv') else []}\n# stacks every {_hang:g} s while it runs\n"); _sf.flush()
            _head = _sf.tell()
            faulthandler.dump_traceback_later(_hang, repeat=True, file=_sf)
            def _drop_empty():  # a process that ended in time leaves no stacks file; one killed before atexit keeps its header, which is itself a sign
                try:
                    faulthandler.cancel_dump_traceback_later(); _sf.flush()
                    if os.path.getsize(_sp) <= _head: _sf.close(); os.unlink(_sp)
                except Exception: pass
            atexit.register(_drop_empty)

        def _wrap_popen():
            import subprocess
            real_init, real_wait = subprocess.Popen.__init__, subprocess.Popen.wait
            def init(self, args, *a, **k):
                self._dt_t0, self._dt_args = time.time(), args
                try: real_init(self, args, *a, **k)
                except Exception as e:
                    _emit("sub", argv=args, err=f"{type(e).__name__}: {e}", wall=round(time.time() - self._dt_t0, 3)); raise
            def wait(self, *a, **k):
                rc = real_wait(self, *a, **k)
                if not getattr(self, "_dt_done", False):
                    self._dt_done = True
                    _emit("sub", argv=self._dt_args, rc=rc, child=self.pid, wall=round(time.time() - self._dt_t0, 3))
                return rc
            subprocess.Popen.__init__, subprocess.Popen.wait = init, wait
        _wrap_popen()
    except Exception:
        pass
