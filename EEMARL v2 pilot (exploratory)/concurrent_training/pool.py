# -*- coding: utf-8 -*-
"""Persistent spawned worker pool with liveness and heartbeat monitoring (orchestration only).

- `workers` processes are started ONCE (spawn) and each takes jobs from a shared queue until the queue is empty.
  No worker recycling (pilot5's `max_tasks_per_child` stalled on the lab PC and is not used here).
- A job function is given as "module:function" and returns (kind, message), kind in {"done", "skip", "failed"}.
- A worker that dies (out of memory, driver error, killed) is detected by its exit code. Its job is reported as
  failed ("worker lost"); the other workers keep going. When every worker has exited, any job that never reported
  is counted as failed ("never finished").
- Every `status_every` seconds a progress line is reported: done / failed / running / waiting, and per running job
  its heartbeat (phase, update, commands, seconds since the last heartbeat, PID). A heartbeat older than
  `stall_seconds` is reported as a WARNING (silent inactivity).
- Jobs write heartbeats with `try_write_heartbeat`: a heartbeat that cannot be written (a file held by another
  program) is a stderr WARNING and the job goes on; the monitor then shows the old heartbeat as above.
This module decides nothing about results: what a job computes is the caller's (scientific identity is separate).
"""
from __future__ import annotations

from contextlib import contextmanager
import errno
import importlib
import json
import multiprocessing as mp
import os
import queue
import sys
import time
import traceback
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence


@contextmanager
def single_writer(path):
    """Nonblocking OS lock, released automatically if the owning process exits."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as fh:
        fh.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                raise RuntimeError(f"Another training process owns {path}") from exc
            raise
        yield  # closing the handle releases the lock; keep the path stable across retries


def _worker(wid, fn_ref, extra_paths, jobs_q, results_q):
    for p in extra_paths:
        if p not in sys.path:
            sys.path.insert(0, p)
    mod, name = fn_ref.split(":")
    fn = getattr(importlib.import_module(mod), name)
    while True:
        item = jobs_q.get()
        if item is None:
            break
        idx, job = item
        results_q.put(("start", wid, idx, os.getpid()))
        try:
            kind, msg = fn(job)
        except BaseException:                       # the job's own failure; the worker stays alive
            kind, msg = "failed", traceback.format_exc()
        results_q.put(("end", wid, idx, kind, msg))
    results_q.put(("exit", wid))


def read_heartbeat(path) -> Optional[dict]:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return None


def write_heartbeat(path, **fields):
    """Atomic small JSON file: pid, time, and whatever the job reports (phase, update, commands...)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps({"pid": os.getpid(), "time": time.time(), **fields}), encoding="utf-8")
    for _ in range(20):
        try:
            tmp.replace(path)
            return
        except PermissionError:                     # Windows: a reader holds the file for a moment
            if _ == 19:
                raise
            time.sleep(0.05)


_HEARTBEAT_FAILURES: Dict[str, int] = {}


def try_write_heartbeat(path, **fields) -> bool:
    """write_heartbeat for a running job. A heartbeat is monitoring only, so a failed write never stops the job:
    it is reported on stderr (the first failure per file, then every 100th) and False is returned."""
    try:
        write_heartbeat(path, **fields)
        return True
    except OSError as exc:
        n = _HEARTBEAT_FAILURES[str(path)] = _HEARTBEAT_FAILURES.get(str(path), 0) + 1
        if n == 1 or n % 100 == 0:
            print(f"WARNING: heartbeat not written ({n} failure(s) so far) {path}: {exc!r}; the job continues",
                  file=sys.stderr, flush=True)
        return False


def run_jobs(jobs: Sequence, fn_ref: str, workers: int, report: Callable[[str, str], None],
             names: Optional[Sequence[str]] = None, heartbeat_of: Optional[Callable[[int], Path]] = None,
             status_every: float = 60.0, stall_seconds: float = 1800.0, poll: float = 2.0,
             extra_paths: Sequence[str] = ()) -> Dict[str, int]:
    """Run every job on `workers` persistent spawned processes. Returns the tally {done, skip, failed}."""
    if workers < 1:
        raise ValueError("workers must be >= 1")
    names = list(names) if names is not None else [str(i) for i in range(len(jobs))]
    ctx = mp.get_context("spawn")
    jq, rq = ctx.Queue(), ctx.Queue()
    jq.cancel_join_thread()  # workers can all fail while unconsumed jobs remain in the pipe
    for i, j in enumerate(jobs):
        jq.put((i, j))
    n_w = min(workers, max(1, len(jobs)))
    for _ in range(n_w):
        jq.put(None)
    paths_ = [str(p) for p in extra_paths] + [p for p in sys.path if p]
    procs = [ctx.Process(target=_worker, args=(w, fn_ref, paths_, jq, rq), name=f"coord-worker-{w}")
             for w in range(n_w)]
    for p in procs:
        p.start()
    tally = {"done": 0, "skip": 0, "failed": 0}
    running: Dict[int, tuple] = {}                  # worker -> (job index, start time, pid)
    finished, exited = set(), set()
    last_status = time.time()

    def handle(msg):
        if msg[0] == "start":
            _, w, idx, pid = msg
            running[w] = (idx, time.time(), pid)
        elif msg[0] == "end":
            _, w, idx, kind, text = msg
            running.pop(w, None)
            if idx not in finished:
                finished.add(idx)
                tally[kind] = tally.get(kind, 0) + 1
                report(kind, text)
        elif msg[0] == "exit":
            exited.add(msg[1])

    def drain():
        while True:
            try:
                handle(rq.get_nowait())
            except queue.Empty:
                return

    try:
        while len(finished) < len(jobs):
            try:
                handle(rq.get(timeout=poll))
            except queue.Empty:
                pass
            for w, p in enumerate(procs):
                if w in exited or p.is_alive():
                    continue
                drain()                              # messages it sent before dying
                if w in exited:
                    continue
                exited.add(w)
                if w in running:
                    idx, _, pid = running.pop(w)
                    if idx not in finished:
                        finished.add(idx)
                        tally["failed"] += 1
                        report("failed", f"FAILED (worker lost, exit code {p.exitcode}, pid {pid}) {names[idx]}")
            if len(exited) == len(procs) and len(finished) < len(jobs):
                drain()
                for idx in range(len(jobs)):
                    if idx not in finished:
                        finished.add(idx)
                        tally["failed"] += 1
                        report("failed", f"FAILED (never finished: every worker has exited) {names[idx]}")
            if time.time() - last_status >= status_every:
                last_status = time.time()
                waiting = len(jobs) - len(finished) - len(running)
                report("status", f"progress: done {tally['done']}, skipped {tally['skip']}, failed {tally['failed']}, "
                                 f"running {len(running)}, waiting {waiting} (of {len(jobs)})")
                for w, (idx, t_start, pid) in sorted(running.items()):
                    hbd = read_heartbeat(heartbeat_of(idx)) if heartbeat_of else None
                    if hbd and hbd.get("pid") == pid and hbd.get("time", 0) >= t_start - poll:
                        age = time.time() - hbd.get("time", 0)
                        frac = (f" {100 * hbd['commands'] / hbd['budget']:.0f}%"
                                if hbd.get("budget") and hbd.get("commands") is not None else "")
                        line = (f"  {names[idx]}: {hbd.get('phase')} update {hbd.get('update')}{frac}, "
                                f"heartbeat {age:.0f}s ago, pid {hbd.get('pid')}, running {time.time() - t_start:.0f}s")
                        report("status", line + ("  WARNING: no heartbeat for over "
                                                 f"{stall_seconds:.0f}s" if age > stall_seconds else ""))
                    else:
                        age = time.time() - t_start
                        report("status", f"  {names[idx]}: no heartbeat yet, pid {pid}, running {age:.0f}s"
                               + (f"  WARNING: no heartbeat for over {stall_seconds:.0f}s"
                                  if age > stall_seconds else ""))
    except KeyboardInterrupt:
        report("failed", "interrupted by the user: stopping workers (finished cells are kept; rerun to resume)")
        for p in procs:
            p.terminate()
        raise
    finally:
        for p in procs:
            p.join(timeout=30)
            if p.is_alive():
                p.terminate()
    return tally
