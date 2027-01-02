# -*- coding: utf-8 -*-
"""Audit the KYPO rule labels and build the human double-labelling sheet (EEMARL v3, Step 3a). Reads the zip; writes
only to --out. Standard library plus kypo_source and kypo_label (both in this folder). Runs no model.

    python -I kypo_audit.py PATH/TO/data.zip --out OUTDIR            # coverage audit + the 400-command sample sheet
    python -I kypo_audit.py PATH/TO/data.zip --out OUTDIR --kappa SHEET.filled.tsv   # agreement of two humans

The audit reports, never changing a command:
  * coverage      commands the rules label vs. leave empty, by machine and command type
  * distribution  technique counts and how many of the 66 vocabulary labels the rules actually use on KYPO
  * the sample    400 commands drawn stratified by training x command head, deterministic (SAMPLE_SEED), for two
                  people to label by hand. The rule's own label is shown so disagreement can be measured against it.

The sheet (sample.tsv) has one row per command with the raw fields and a rule label, and two empty columns
labeller_A, labeller_B. A human writes a space-separated set of technique ids (e.g. "T1046 T1595"), or "-" for no
technique. --kappa reads the filled sheet and reports exact-set agreement, Cohen's kappa on the set-as-category, and
mean per-technique kappa; the protocol's target is kappa >= 0.70.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kypo_label as L
import kypo_source as K

SAMPLE_SEED = 30_110_202        # declared before the sample is drawn (no model has seen KYPO)
SAMPLE_N = 400


def label_all(data: dict) -> list:
    """Every command of the corpus with its rule label. [{run, training, machine, cmd_type, cmd, head, techs}]."""
    out = []
    for r in data["runs"]:
        for x in r["records"]:
            techs = L.label(x.get("cmd") or "", x["cmd_type"], x["machine"])
            out.append({"run": r["run"], "training": r["training"], "machine": x["machine"],
                        "cmd_type": x["cmd_type"], "cmd": x.get("cmd") or "", "head": L._head(x.get("cmd") or ""),
                        "techs": sorted(techs)})
    return out


def coverage(rows: list) -> dict:
    by = collections.Counter()
    empty_heads = collections.Counter()
    for r in rows:
        key = (r["machine"], r["cmd_type"], bool(r["techs"]))
        by[key] += 1
        if not r["techs"]:
            empty_heads[r["head"] or "<empty>"] += 1
    labelled = sum(v for (m, t, ok), v in by.items() if ok)
    total = len(rows)
    return {"total": total, "labelled": labelled, "labelled_share": labelled / total,
            "by_machine_type": {f"{m} / {t} / {'labelled' if ok else 'empty'}": v for (m, t, ok), v in sorted(by.items())},
            "top_unlabelled_heads": empty_heads.most_common(40)}


def distribution(rows: list) -> dict:
    tech = collections.Counter()
    per_cmd = collections.Counter()
    for r in rows:
        tech.update(r["techs"])
        per_cmd[len(r["techs"])] += 1
    chk = L.verify()
    return {"labels_per_command": dict(sorted(per_cmd.items())),
            "technique_counts": dict(tech.most_common()),
            "vocab_used_by_rules_on_kypo": len(tech), "vocab_size": chk["vocab"],
            "vocab_rules_can_emit": chk["techniques_rules_can_emit"]}


def _largest_remainder(weights: dict, n: int) -> dict:
    """Hamilton apportionment: integer quotas summing to exactly `n`, proportional to `weights`."""
    total = sum(weights.values()) or 1
    raw = {k: n * w / total for k, w in weights.items()}
    quota = {k: int(v) for k, v in raw.items()}
    rem = n - sum(quota.values())
    for k in sorted(weights, key=lambda k: (raw[k] - quota[k], weights[k]), reverse=True)[:max(0, rem)]:
        quota[k] += 1
    return quota


def sample(rows: list, n: int = SAMPLE_N, seed: int = SAMPLE_SEED) -> list:
    """`n` commands, stratified by training (exact Hamilton quota) and spread across command heads within each
    training by systematic sampling over a (head, run, order) sort. Deterministic; always returns min(n, len(rows))."""
    n = min(n, len(rows))
    by_tr = collections.defaultdict(list)
    for i, r in enumerate(rows):
        by_tr[r["training"]].append(i)
    quota = _largest_remainder({tr: len(ix) for tr, ix in by_tr.items()}, n)
    picks = []
    for tr in sorted(by_tr):
        q = quota[tr]
        idx = sorted(by_tr[tr], key=lambda i: (rows[i]["head"], rows[i]["run"], i))
        if q <= 0 or not idx:
            continue
        step = len(idx) / q
        off = (seed % max(1, len(idx))) * 0.0 + step / 2.0            # fixed half-step offset (deterministic)
        picks += [idx[min(len(idx) - 1, int(off + j * step))] for j in range(q)]
    return [rows[i] for i in sorted(set(picks))]


def write_sheet(rows: list, path: Path):
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["sample_id", "training", "machine", "cmd_type", "cmd", "rule_label", "labeller_A", "labeller_B"])
        for i, r in enumerate(rows):
            w.writerow([i, r["training"], r["machine"], r["cmd_type"], r["cmd"].replace("\t", " ").replace("\n", " "),
                        " ".join(r["techs"]) or "-", "", ""])


def _parse_set(s: str) -> frozenset:
    s = (s or "").strip()
    if s in ("", "-", "none", "NONE"):
        return frozenset()
    return frozenset(t.strip().upper() for t in s.replace(",", " ").split() if t.strip())


def kappa(sheet: Path) -> dict:
    """Agreement of labeller_A and labeller_B on a filled sheet. Exact-set Cohen's kappa and mean per-technique kappa."""
    A, B = [], []
    with sheet.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            a, b = _parse_set(row.get("labeller_A", "")), _parse_set(row.get("labeller_B", ""))
            if row.get("labeller_A", "").strip() == "" and row.get("labeller_B", "").strip() == "":
                continue
            A.append(a)
            B.append(b)
    n = len(A)
    if n == 0:
        return {"n": 0, "note": "no rows are filled in"}

    def ck(pairs):
        cats = sorted({x for p in pairs for x in p})
        idx = {c: i for i, c in enumerate(cats)}
        po = sum(a == b for a, b in pairs) / len(pairs)
        ca = collections.Counter(a for a, _ in pairs)
        cb = collections.Counter(b for _, b in pairs)
        pe = sum(ca.get(c, 0) * cb.get(c, 0) for c in cats) / len(pairs) ** 2
        return po, pe, (po - pe) / (1 - pe) if pe < 1 else 1.0
    exact_po, exact_pe, exact_k = ck([(frozenset(a), frozenset(b)) for a, b in zip(A, B)])
    techs = sorted({t for s in A + B for t in s})
    per = {}
    for t in techs:
        po, pe, k = ck([((t in a), (t in b)) for a, b in zip(A, B)])
        per[t] = round(k, 3)
    jac = sum(len(a & b) / len(a | b) if (a | b) else 1.0 for a, b in zip(A, B)) / n
    mean_per = sum(per.values()) / len(per) if per else None
    return {"n": n, "exact_set": {"observed_agreement": round(exact_po, 3), "kappa": round(exact_k, 3)},
            "mean_jaccard": round(jac, 3), "mean_per_technique_kappa": None if mean_per is None else round(mean_per, 3),
            "per_technique_kappa": per, "target": 0.70,
            "meets_target": bool(mean_per is not None and mean_per >= 0.70)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("zip")
    ap.add_argument("--out", required=True)
    ap.add_argument("--kappa", default=None, help="a filled sample.tsv; report agreement and exit")
    ap.add_argument("--n", type=int, default=SAMPLE_N)
    ap.add_argument("--no-verify-zip", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.kappa:
        res = kappa(Path(a.kappa))
        (out / "KAPPA.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
        print(json.dumps(res, indent=1))
        return
    data = K.read(a.zip, verify=not a.no_verify_zip)
    rows = label_all(data)
    cov, dist = coverage(rows), distribution(rows)
    samp = sample(rows, a.n)
    write_sheet(samp, out / "sample.tsv")
    report = {"version": L.VERSION, "source": {"citation": K.CITATION, "hashes": data["hashes"]},
              "labeller": L.VERSION, "coverage": cov, "distribution": dist,
              "sample": {"n": len(samp), "seed": SAMPLE_SEED, "file": "sample.tsv",
                         "trainings": dict(collections.Counter(r["training"] for r in samp))}}
    (out / "LABEL_AUDIT.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"commands {cov['total']}, labelled {cov['labelled']} ({cov['labelled_share']:.1%})")
    print(f"vocabulary used on KYPO: {dist['vocab_used_by_rules_on_kypo']} of {dist['vocab_size']} techniques")
    print(f"labels per command: {dist['labels_per_command']}")
    print(f"top unlabelled heads: {cov['top_unlabelled_heads'][:12]}")
    print(f"sample written: {out / 'sample.tsv'} ({len(samp)} commands)")


if __name__ == "__main__":
    main()
