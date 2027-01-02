# -*- coding: utf-8 -*-
"""Read the KYPO shell-command dataset (Švábenský, Vykopal, Seda, Čeleda, Data in Brief 38:107398, 2021; Zenodo record
8136017, CC BY 4.0) from its published zip. Reads only; writes nothing.

  file       data.zip of Zenodo record 8136017 (MD5 and SHA-256 pinned below; anything else is refused)
  run        one sandbox file = one trainee's attempt at one training. The run id comes from the file path
             (training code, date folder, sandbox number): 10 (pool, sandbox) ids repeat across date folders
  order      UTC time of each record (timezone offsets differ between hosts: the attacker logs local time with +01:00
             or +02:00, the targets log UTC), ties by the line order of the file. The files group records by host, so
             file order is not command order. Nothing is moved otherwise
  machine    the host that RECORDED the command, found by its IP in the training's topology.yml: attacker -> attacker;
             server, web, target -> server; client -> client (one client logs under the host name 'laboratory' at the
             client's IP). The fourth zone of the world is never used (KYPO sandboxes have at most three hosts)

The topology of every training is parsed from the zip and must equal TOPOLOGY below, so a changed file stops here.
"""
from __future__ import annotations

import collections
import hashlib
import json
import re
import zipfile
from datetime import datetime
from pathlib import Path

ZENODO_RECORD = "8136017"
ZENODO_URL = "https://zenodo.org/records/8136017/files/data.zip?download=1"
ZIP_MD5 = "a11b58d28a4c7d16482e84ed9540e238"
ZIP_SHA256 = "f1922981d9e96f8b02ac4e1a4608468189d8fe59a28228c3e0e6be27f4d6f176"
ZIP_BYTES = 411_710
CITATION = ("V. Švábenský, J. Vykopal, P. Seda, P. Čeleda. Dataset of shell commands used by participants of hands-on "
            "cybersecurity training. Data in Brief 38:107398, 2021. doi:10.1016/j.dib.2021.107398. Zenodo record 8136017 "
            "(CC BY 4.0).")

TRAININGS = {                      # folder in the zip -> short code used in run ids
    "House of cards": "hoc",
    "Junior hacker": "jh",
    "Junior hacker adaptive": "jha",
    "Locust 3302": "loc",
    "SQL injection": "sql",
    "Secret laboratory": "lab",
    "Webmin exploit practice": "wmp",
}
TOPOLOGY = {                       # training -> {topology host name: IP}; checked against each topology.yml
    "House of cards": {"target": "172.18.1.5", "attacker": "10.0.135.83"},
    "Junior hacker": {"attacker": "10.1.26.23", "server": "10.1.26.9", "client": "10.1.26.4"},
    "Junior hacker adaptive": {"attacker": "10.1.26.23", "server": "10.1.26.9", "client": "10.1.26.4"},
    "Locust 3302": {"web": "172.18.1.5", "client": "10.1.17.4", "attacker": "10.1.135.83"},
    "SQL injection": {"server": "10.1.0.3", "attacker": "10.1.0.100"},
    "Secret laboratory": {"server": "10.1.26.9", "client": "10.1.17.4", "attacker": "10.1.135.83"},
    "Webmin exploit practice": {"server": "10.1.26.9", "client": "10.1.17.4", "attacker": "10.1.135.83"},
}
ROLE = {"attacker": "attacker", "server": "server", "web": "server", "target": "server", "client": "client"}
HOSTNAME_ALIASES = {"laboratory": "client"}       # a recorded host name that is not a topology name (same IP)
MACHINES = ("attacker", "server", "client", "unused")   # the four zones of the world, in agent order
FIELDS = ("cmd_type", "pool_id", "sandbox_id", "timestamp_str", "hostname", "cmd", "ip", "username", "wd", "tags")
_FILE = re.compile(r"^(?P<training>[^/]+)/(?:(?P<date>\d{4}-\d{2}-\d{2})[^/]*/)?sandbox-(?P<n>\d+)-useractions\.json$")


def file_hashes(path) -> dict:
    raw = Path(path).read_bytes()
    return {"md5": hashlib.md5(raw).hexdigest(), "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def verify_zip(path) -> dict:
    h = file_hashes(path)
    if (h["md5"], h["sha256"], h["bytes"]) != (ZIP_MD5, ZIP_SHA256, ZIP_BYTES):
        raise RuntimeError(f"{path}: not Zenodo record {ZENODO_RECORD}'s data.zip (hashes {h}). Do not bypass this check.")
    return h


def utc(ts: str) -> float:
    """Seconds since the epoch of an ISO 8601 stamp with a zone ('Z' or an offset). A stamp without a zone is refused."""
    d = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError(f"time stamp without a zone: {ts!r}")
    return d.timestamp()


def parse_topology(text: str) -> dict:
    """{host name: IP} from the two topology.yml layouts of the zip (guests with hostname/ip, or net_mappings with
    host/ip). Only these keys are read; a layout without them gives an empty dict (and the check below fails)."""
    out, cur = {}, None
    for line in text.splitlines():
        s = line.strip()
        m = re.match(r"^-?\s*(hostname|host):\s*(\S+)\s*$", s)
        if m:
            cur = m.group(2)
            continue
        m = re.match(r"^ip:\s*([0-9.]+)\s*$", s)
        if m and cur is not None:
            out.setdefault(cur, m.group(1))
            cur = None
    return out


def _lines(raw: bytes):
    """(line number, record) of one useractions file: JSON lines, some with a trailing comma, inside [ ]."""
    for i, line in enumerate(raw.decode("utf-8").splitlines()):
        s = line.strip().rstrip(",")
        if not s or s in ("[", "]"):
            continue
        yield i, json.loads(s)


def read(path, verify: bool = True) -> dict:
    """{'hashes', 'topology': {training: {host: ip}}, 'runs': [run, ...]} with every record of the zip.
    run = {'run', 'training', 'code', 'date', 'file', 'records': [record in time order]}; each record keeps the raw
    fields plus 'line' (line number in its file), 'file_order' (its position in the file), 't' (UTC seconds),
    'machine' (zone name), 'zone_by' ('ip' or 'hostname')."""
    hashes = verify_zip(path) if verify else file_hashes(path)
    z = zipfile.ZipFile(path)
    topo = {}
    for tr in TRAININGS:
        topo[tr] = parse_topology(z.read(f"{tr}/topology.yml").decode("utf-8"))
        if topo[tr] != TOPOLOGY[tr]:
            raise RuntimeError(f"{tr}/topology.yml has hosts {topo[tr]}, expected {TOPOLOGY[tr]}")
    runs, seen = [], set()
    for name in sorted(z.namelist()):
        if not name.endswith("useractions.json"):
            continue
        m = _FILE.match(name)
        if not m or m.group("training") not in TRAININGS:
            raise RuntimeError(f"unexpected file in the zip: {name}")
        tr, date, n = m.group("training"), m.group("date"), int(m.group("n"))
        rid = "-".join(x for x in (TRAININGS[tr], date, f"s{n}") if x)
        if rid in seen:
            raise RuntimeError(f"two files give run id {rid}")
        seen.add(rid)
        by_ip = {ip: ROLE[h] for h, ip in TOPOLOGY[tr].items()}
        recs = []
        for k, (line, r) in enumerate(_lines(z.read(name))):
            extra = set(r) - set(FIELDS)
            if extra:
                raise RuntimeError(f"{name}:{line}: unknown fields {sorted(extra)}")
            if str(r.get("sandbox_id")) != str(n):
                raise RuntimeError(f"{name}:{line}: sandbox_id {r.get('sandbox_id')} differs from the file name")
            role = by_ip.get(r.get("ip"))
            zone_by = "ip"
            if role is None:
                role = ROLE.get(r.get("hostname")) or HOSTNAME_ALIASES.get(r.get("hostname"))
                zone_by = "hostname"
            if role is None:
                raise RuntimeError(f"{name}:{line}: host {r.get('hostname')!r} / {r.get('ip')!r} is not in the topology")
            named = ROLE.get(r.get("hostname")) or HOSTNAME_ALIASES.get(r.get("hostname"))
            if named != role:
                raise RuntimeError(f"{name}:{line}: host name {r.get('hostname')!r} disagrees with its IP's role {role}")
            recs.append({**r, "line": line, "file_order": k, "t": utc(r["timestamp_str"]), "machine": role,
                         "zone_by": zone_by})
        recs.sort(key=lambda x: (x["t"], x["file_order"]))
        runs.append({"run": rid, "training": tr, "code": TRAININGS[tr], "date": date, "file": name, "records": recs})
    return {"hashes": hashes, "topology": topo, "runs": runs}


def host_table(training: str) -> dict:
    """{'attacker_ips', 'target_ips', 'target_names'} of a training (for the labelling rules that need a direction)."""
    t = TOPOLOGY[training]
    att = frozenset(ip for h, ip in t.items() if ROLE[h] == "attacker")
    tgt = frozenset(ip for h, ip in t.items() if ROLE[h] != "attacker")
    names = frozenset(h for h in t if ROLE[h] != "attacker") | frozenset(
        a for a, r in HOSTNAME_ALIASES.items() if r in {ROLE[h] for h in t})
    return {"attacker_ips": att, "target_ips": tgt, "target_names": names}


def summary(data: dict) -> dict:
    """Counts only (no command text)."""
    c = collections.Counter()
    for r in data["runs"]:
        for x in r["records"]:
            c[(r["training"], x["machine"], x["cmd_type"])] += 1
    return {"runs": len(data["runs"]), "records": sum(len(r["records"]) for r in data["runs"]),
            "by_training_machine_type": {" / ".join(k): v for k, v in sorted(c.items())}}
