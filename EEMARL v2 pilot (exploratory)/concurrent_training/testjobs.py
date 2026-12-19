# -*- coding: utf-8 -*-
"""Job functions for the worker-pool tests only (light imports: spawned workers start fast)."""
import os
import time
from pathlib import Path

import pool as PL


def ok(job):
    time.sleep(job.get("sleep", 0.0))
    return "done", f"done {job['i']}"


def mixed(job):
    """'die' kills the worker process; 'raise' fails inside the job; 'silent' runs without heartbeats."""
    kind = job.get("kind", "ok")
    if kind == "die":
        time.sleep(0.5)
        os._exit(3)
    if kind == "raise":
        raise ValueError(f"job {job['i']} failed on purpose")
    if kind == "silent":
        PL.write_heartbeat(Path(job["hb"]), phase="start", update=0)
        time.sleep(job.get("sleep", 4.0))
    return "done", f"done {job['i']}"
