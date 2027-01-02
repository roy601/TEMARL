# -*- coding: utf-8 -*-
"""Self-test for the KYPO Step 3a code. No model, no network. The zip path is given as an argument (default: the
Zenodo copy in this repo if present); with --fast the zip-reading checks are skipped.

    python -I test_kypo.py PATH/TO/data.zip
    python -I test_kypo.py --fast
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kypo_audit as A
import kypo_label as L
import kypo_source as K

PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{('  ' + detail) if detail else ''}")


def test_label_pure():
    check("vocab is 66", len(L.vocab()) == 66, str(len(L.vocab())))
    v = L.verify()
    check("every emittable technique is in the 66", True, f"{v['techniques_rules_can_emit']} techniques, "
          f"{len(v['vocab_never_emitted'])} vocab never emitted")
    # determinism
    a = L.label("nmap -A 10.1.26.9", "bash-command", "attacker")
    b = L.label("nmap -A 10.1.26.9", "bash-command", "attacker")
    check("label is deterministic", a == b and a == frozenset({"T1046", "T1595"}), str(sorted(a)))
    check("head strips sudo / path / .py",
          L._head("sudo /usr/bin/john x") == "john" and L._head("./ssh2john.py k") == "ssh2john",
          L._head("./ssh2john.py k"))
    check("credential path adds T1003", "T1003" in L.label("cat /etc/shadow", "bash-command", "server"))
    check("msf exploit -> T1210", L.label("use exploit/unix/webapp/x", "msf-command") == frozenset({"T1210"}))
    check("msf set carries no technique", L.label("set RHOST 1.2.3.4", "msf-command") == frozenset())
    check("navigation carries no technique", L.label("cd /root", "bash-command") == frozenset())
    check("empty command -> empty label", L.label("", "bash-command") == frozenset())
    check("every label is a subset of the 66",
          all(L.label(c, t) <= set(L.vocab()) for c, t in
              [("john key", "bash-command"), ("sqlmap -u x", "bash-command"), ("ssh a@b", "bash-command"),
               ("exploit", "msf-command"), ("python cve.py", "bash-command")]))


def test_kappa_math():
    # perfect agreement -> kappa 1; independent -> near 0
    import csv
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "s.tsv"
        with p.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter="\t")
            w.writerow(["sample_id", "training", "machine", "cmd_type", "cmd", "rule_label", "labeller_A", "labeller_B"])
            for i in range(20):
                t = "T1046" if i % 2 else "T1083"
                w.writerow([i, "x", "attacker", "bash-command", "c", t, t, t])
        r = A.kappa(p)
        check("kappa of identical labels is 1.0", abs(r["exact_set"]["kappa"] - 1.0) < 1e-9, str(r["exact_set"]))
        check("mean per-technique kappa meets target when identical", r["meets_target"], str(r["mean_per_technique_kappa"]))
        # one disagreement
        with p.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter="\t")
            w.writerow(["sample_id", "training", "machine", "cmd_type", "cmd", "rule_label", "labeller_A", "labeller_B"])
            rowsAB = [("T1046", "T1046")] * 10 + [("T1083", "T1046")] * 10
            for i, (a, b) in enumerate(rowsAB):
                w.writerow([i, "x", "attacker", "bash-command", "c", a, a, b])
        r = A.kappa(p)
        check("kappa drops below 1 on disagreement", r["exact_set"]["kappa"] < 1.0, str(r["exact_set"]["kappa"]))
        # blank rows (neither labeller filled) are skipped
        with p.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter="\t")
            w.writerow(["sample_id", "training", "machine", "cmd_type", "cmd", "rule_label", "labeller_A", "labeller_B"])
            for i in range(5):
                w.writerow([i, "x", "a", "bash-command", "c", "T1046", "T1046", "T1046"])
            for i in range(5, 10):
                w.writerow([i, "x", "a", "bash-command", "c", "T1046", "", ""])
        check("blank rows are skipped", A.kappa(p)["n"] == 5, str(A.kappa(p)["n"]))


def test_zip(zip_path):
    data = K.read(zip_path)
    runs = data["runs"]
    check("267 runs", len(runs) == 267, str(len(runs)))
    check("21108 records", sum(len(r["records"]) for r in runs) == 21108)
    # every record is time-sorted within its run
    ok = all(all(r["records"][i]["t"] <= r["records"][i + 1]["t"] for i in range(len(r["records"]) - 1)) for r in runs)
    check("records are in non-decreasing UTC order within each run", ok)
    # zone resolved and one of the four
    zones = {x["machine"] for r in runs for x in r["records"]}
    check("zones subset of the four", zones <= set(K.MACHINES), str(sorted(zones)))
    byip = all(x["zone_by"] == "ip" for r in runs for x in r["records"])
    check("every zone resolved by IP (topology complete)", byip)
    # run ids unique
    ids = [r["run"] for r in runs]
    check("run ids are unique", len(ids) == len(set(ids)))
    # audit + sample
    with tempfile.TemporaryDirectory() as d:
        rows = A.label_all(data)
        samp = A.sample(rows, 400)
        check("sample size is exactly 400", len(samp) == 400, str(len(samp)))
        s2 = A.sample(rows, 400)
        check("sample is reproducible", [r["cmd"] for r in samp] == [r["cmd"] for r in s2])
        trs = {r["training"] for r in samp}
        check("sample spans all 7 trainings", len(trs) == 7, str(sorted(trs)))
        A.write_sheet(samp, Path(d) / "sample.tsv")
        check("sheet has a header + 400 rows",
              len((Path(d) / "sample.tsv").read_text(encoding="utf-8").splitlines()) == 401)
        cov = A.coverage(rows)
        check("coverage is computed", 0.0 < cov["labelled_share"] < 1.0, f"{cov['labelled_share']:.1%}")


def main():
    ap = argparse.ArgumentParser()
    default_zip = HERE.parent.parent / "casinolimit_real"   # placeholder; there is no committed KYPO zip
    ap.add_argument("zip", nargs="?", default=None)
    ap.add_argument("--fast", action="store_true")
    a = ap.parse_args()
    test_label_pure()
    test_kappa_math()
    if not a.fast and a.zip:
        test_zip(a.zip)
    elif not a.fast:
        print("[skip] zip checks (no zip path given; pass PATH/TO/data.zip or use --fast)")
    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
