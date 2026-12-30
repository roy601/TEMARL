# -*- coding: utf-8 -*-
"""EEMARL v3 encoder study (exploratory, after the opening): the whole confirmation pipeline with another encoder.

Question. Does the result of the confirmation depend on the encoder's architecture? encoder v3 is a GRU. This study
runs the same pipeline with an LSTM and with a causal Transformer in its place; the GRU's results are the opened
confirmation (results/confirm_<dataset>_final), which is not run again.

What changes: only the recurrent part of the encoder. Everything else is the frozen code, unchanged:
  the input rows, the heads (score, tech, moved, goal) with their copy gates, the novelty fallback, the losses, the
  training (seeds 0-2, inner split, early stopping, refit, the same learning rate, weight decay, dropout and epoch
  cap), comparator (a) (the same rule, on this encoder's predictions), the BC starts and their gate, the arms
  (mappo_cf = EEMARL v3, strict ippo), Stage 4's training and selection, seeds 20-29, the opening bundles and
  the decision table of v3_confirm.
  lstm         nn.LSTM(64, 64), one layer (33,280 parameters in the recurrent part; GRU 24,960)
  transformer  one pre-LayerNorm causal self-attention block, width 64, 4 heads, feed-forward 128, final LayerNorm
               (33,600 parameters). No positional table: every input row already holds its index / 64, and the
               causal mask gives order. Parameter count matched to the LSTM; no setting was tuned.

How. This module changes nothing on disk outside its own outputs. In each process it replaces, in memory:
  v3_encoder.make_net (training), v3_rules.predictor_of (the predictor: this module's numpy ArchPredictor),
  v3_confirm.encoder_path / encoder_records / encoders / ENCODERS_FROZEN (this study's weights and records),
  v3_confirm._init_worker (workers get the same replacement), v3_confirm.code_identity (the architecture and this
  file are part of every code identity) and v3_confirm.write_md (the title says what this is).
Outputs: results/encoder_arch/<arch>/<dataset>/<fold>/weights.npz, ARCH_FOLDS.json (records);
         results/confirm_<dataset>_arch_<arch>/ (starts, cells, opening, CONFIRMATION.md);
         results/encoder_arch/COMPARE_<dataset>.md and .json (--compare).

GPU (0.2, the study owner's choice of 2026-12-30). --device cuda moves Stage 4's PPO update (about 70% of a cell's
time) to the GPU with v3_gpu.py; everything else stays on the CPU. Its runs go to results/confirm_<dataset>_arch_
<arch>_gpu/ and every cell records its device (DEVICE.json). GPU float32 sums differ from the CPU's in the last bits, so
a GPU cell is an equally valid run, not a bit-for-bit copy of a CPU cell. --arch gru (GPU only) runs the confirmation's
own encoder with the GPU update: a reference that shows what the device alone changes (compare: gru (GPU) - gru).

Status. EXPLORATORY: designed and run after the CAM-LDS opening, on the study owner's instruction of 2026-12-30. It
decides nothing; the confirmation's verdict is the GRU's. Its CONFIRMATION.md tables use the confirmation's rule only
as a common yardstick. The CasinoLimit opening of this study is refused until the GRU's CasinoLimit opening exists.

  python v3_arch.py --arch lstm --dataset camlds --encoders
  python v3_arch.py --arch lstm --dataset camlds --smoke | --starts | --cells | --open   [--workers N]
  python v3_arch.py --arch lstm --dataset camlds --device cuda --gpu-slots 20 --cells --workers 26
  python v3_arch.py --dataset camlds --compare
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

import v3_setup as V  # noqa: E402  first

VERSION = "EEMARL v3 encoder study 0.2 (2026-12-30)"
ARCHS = ("lstm", "transformer")
RUNS = ("gru",) + ARCHS             # gru: the confirmation's own encoder (GPU reference only; its CPU run is the confirmation)
ARCH_CODE = {"lstm": 1.0, "transformer": 2.0}
TF_HEADS = 4
TF_FF = 128
LN_EPS = 1e-5
ENV = "V3_ARCH"
HERE = V.HERE
_FILE_SHA = hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
STATE = {"arch": None}


def arch_root(arch, dataset):
    return V.RESULTS / "encoder_arch" / arch / dataset


def gpu():
    import v3_gpu as G
    return G.wanted()


def tag_of(arch, cuda=None):
    return f"arch_{arch}" + ("_gpu" if (gpu() if cuda is None else cuda) else "")


# ── the networks (training, torch) ───────────────────────────────────────────────────────────────────────────────
def make_net_for(arch):
    """make_net(D, NT, seed) of v3_encoder with another recurrent part (same heads, gates, dropout and forward)."""
    import v3_encoder as X

    def make_net(D, NT, seed):
        torch = X._torch()
        nn = torch.nn
        H = X.HIDDEN

        class Block(nn.Module):
            def __init__(self):
                super().__init__()
                self.ln1, self.ln2 = nn.LayerNorm(H, eps=LN_EPS), nn.LayerNorm(H, eps=LN_EPS)
                self.q, self.k, self.v, self.o = (nn.Linear(H, H) for _ in range(4))
                self.ff1, self.ff2 = nn.Linear(H, TF_FF), nn.Linear(TF_FF, H)

        class Net(nn.Module):
            def __init__(self):
                super().__init__()
                self.inp = nn.Linear(D, H)
                if arch == "lstm":
                    self.lstm = nn.LSTM(H, H, batch_first=True)
                else:
                    self.blocks = nn.ModuleList([Block()])
                    self.lnf = nn.LayerNorm(H, eps=LN_EPS)
                self.drop = nn.Dropout(X.DROPOUT)
                self.score = nn.Linear(H, 6)
                self.score_gate = nn.Linear(H, 1)
                self.tech = nn.Linear(H, NT)
                self.tech_gate = nn.Linear(H, 1)
                self.moved = nn.Linear(H, 1)
                self.goal = nn.Linear(H, 1)

            def body(self, a):
                if arch == "lstm":
                    h, _ = self.lstm(a)
                    return h
                B, L, _ = a.shape
                dh = H // TF_HEADS
                mask = torch.triu(torch.ones(L, L, dtype=torch.bool), diagonal=1)
                for b in self.blocks:
                    y = b.ln1(a)
                    q, k, v = (f(y).view(B, L, TF_HEADS, dh).transpose(1, 2) for f in (b.q, b.k, b.v))
                    s = (q @ k.transpose(-1, -2)) / float(np.sqrt(dh))
                    s = s.masked_fill(mask, float("-inf"))
                    att = (torch.softmax(s, -1) @ v).transpose(1, 2).reshape(B, L, H)
                    a = a + self.drop(b.o(att))
                    a = a + self.drop(b.ff2(torch.relu(b.ff1(b.ln2(a)))))
                return self.lnf(a)

            def forward(self, x, last_score):
                h = self.drop(self.body(self.drop(torch.relu(self.inp(x)))))
                gs, gt = torch.sigmoid(self.score_gate(h)), torch.sigmoid(self.tech_gate(h))
                return {"score": gs * last_score + (1 - gs) * torch.sigmoid(self.score(h)),
                        "tech": gt * x[..., :NT] + (1 - gt) * torch.sigmoid(self.tech(h)),
                        "moved": self.moved(h).squeeze(-1), "goal": self.goal(h).squeeze(-1),
                        "score_gate": gs.squeeze(-1), "tech_gate": gt.squeeze(-1)}

        torch.manual_seed(int(seed))
        return Net()

    return make_net


# ── the predictor (numpy) ────────────────────────────────────────────────────────────────────────────────────────
def _sig(z):
    return 1.0 / (1.0 + np.exp(-z))


def _ln(x, w, b):
    m = x.mean(-1, keepdims=True)
    v = ((x - m) ** 2).mean(-1, keepdims=True)
    return (x - m) / np.sqrt(v + LN_EPS) * w + b


def _predictor_class():
    import v3_encoder as X

    class ArchPredictor(X.Predictor):
        """v3_encoder.Predictor with an LSTM or a causal Transformer state. A node keeps, besides 'h' (the output the
        heads read): 'c' (LSTM cell) or 'kv' (Transformer: the keys and values of every command up to it, a tuple of
        references shared with its ancestors, so compaction keeps them)."""

        def __init__(self, W, scorer, NT, NP, sha=None):
            W = dict(W)
            code = float(np.asarray(W.pop("arch_code")).reshape(-1)[0]) if "arch_code" in W else None
            arch = {v: k for k, v in ARCH_CODE.items()}.get(code)
            if arch is None:
                raise ValueError("weights without a known arch_code (not this study's encoder)")
            self.arch = arch
            full = dict(W, arch_code=np.array([code], np.float32))
            super().__init__(W, scorer, NT, NP, sha or X.weights_sha(full))
            self.n_blocks = len({k.split(".")[1] for k in self.W if k.startswith("blocks.")})

        def reset(self):
            super().reset()
            n0 = self.nodes[0]
            if getattr(self, "arch", None) == "lstm":
                n0["c"] = np.zeros_like(n0["h"])
            else:
                n0["kv"] = ()

        def _l(self, name, x):
            return self._lin(name, x)

        def advance(self, p, x):
            """-> the new node's state entries from parent node p and input row x."""
            W, H = self.W, self.H
            a = np.maximum(np.einsum("shd,d->sh", W["inp.weight"], x) + W["inp.bias"], 0.0)
            if self.arch == "lstm":
                g = (np.einsum("sgh,sh->sg", W["lstm.weight_ih_l0"], a) + W["lstm.bias_ih_l0"] +
                     np.einsum("sgh,sh->sg", W["lstm.weight_hh_l0"], p["h"]) + W["lstm.bias_hh_l0"])
                i, f = _sig(g[:, :H]), _sig(g[:, H:2 * H])
                gg, o = np.tanh(g[:, 2 * H:3 * H]), _sig(g[:, 3 * H:])
                c = f * p["c"] + i * gg
                return {"h": o * np.tanh(c), "c": c}
            dh, own = H // TF_HEADS, []
            for b in range(self.n_blocks):
                pre = f"blocks.{b}."
                y = _ln(a, W[pre + "ln1.weight"], W[pre + "ln1.bias"])
                q, k, v = (self._l(pre + n, y) for n in ("q", "k", "v"))
                own.append((k, v))
                K = np.stack([e[b][0] for e in p["kv"]] + [k], 1)          # (S, L, H)
                Vv = np.stack([e[b][1] for e in p["kv"]] + [v], 1)
                S_, L = K.shape[0], K.shape[1]
                qh = q.reshape(S_, TF_HEADS, dh)
                Kh, Vh = K.reshape(S_, L, TF_HEADS, dh), Vv.reshape(S_, L, TF_HEADS, dh)
                s = np.einsum("snd,slnd->snl", qh, Kh) / np.sqrt(dh)
                s = np.exp(s - s.max(-1, keepdims=True))
                s /= s.sum(-1, keepdims=True)
                att = np.einsum("snl,slnd->snd", s, Vh).reshape(S_, H)
                a = a + self._l(pre + "o", att)
                y = _ln(a, W[pre + "ln2.weight"], W[pre + "ln2.bias"])
                a = a + self._l(pre + "ff2", np.maximum(self._l(pre + "ff1", y), 0.0))
            return {"h": _ln(a, W["lnf.weight"], W["lnf.bias"]), "kv": p["kv"] + (tuple(own),)}

        def child(self, parent, labels, zone):
            key = (int(parent), tuple(sorted(labels)), int(zone))
            nid = self.tree.get(key)
            if nid is None:
                p = self.nodes[parent]
                j = p["depth"]
                x = X.features(labels, zone, p["zone"] is not None and p["zone"] != int(zone), j, self.NT, self.NP)
                st = self.advance(p, x)
                node = dict(st, depth=j + 1, zone=int(zone), labels=tuple(labels))
                node["score"] = self.heads(st["h"], labels, full=False)["score"]
                self.nodes.append(node)
                nid = len(self.nodes) - 1
                self.tree[key] = nid
            return nid

        def step(self, h, x):
            raise RuntimeError("ArchPredictor: use child() (the state is more than h)")

    return ArchPredictor


_CLS = {}


def predictor_class():
    if "c" not in _CLS:
        _CLS["c"] = _predictor_class()
    return _CLS["c"]


def load_predictor(path):
    import v3_encoder as X
    import v3_rules as R
    w = R._W
    z = np.load(path)
    W = {k: z[k] for k in z.files}
    return predictor_class()(W, X.Scorer(w.MA.FrontAdapter(w.cfg, w.crules).env), R.E.NT, R.E.N_POS, X.weights_sha(W))


# ── training and records ─────────────────────────────────────────────────────────────────────────────────────────
def records_path(arch, dataset):
    return arch_root(arch, dataset) / "ARCH_FOLDS.json"


def records(arch, dataset):
    p = records_path(arch, dataset)
    if not p.exists():
        return {}
    return {f: x["weights_sha256"] for f, x in json.loads(p.read_text("utf-8"))["folds"].items()}


def train_fold(arch, data, fold):
    """v3_confirm.train_encoder with this architecture (same split, ensemble fit, refit and export) + arch_code."""
    import v3_encoder as X
    t0 = time.time()
    sp = X.split(fold)
    keep = X.make_net
    X.make_net = make_net_for(arch)
    try:
        nets, rec = X.fit_ensemble(data, sp, X.SEEDS, X.MAX_EPOCHS)
    finally:
        X.make_net = keep
    W, _ = X.export(nets, X.known_sets(data, sp["train"]))
    W["arch_code"] = np.array([ARCH_CODE[arch]], np.float32)
    sha = X.weights_sha(W)
    out = arch_root(arch, V.world().dataset) / fold
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "weights.npz", **W)
    params = sum(int(np.prod(v.shape)) for k, v in W.items() if k not in ("known_sets", "arch_code")) // len(X.SEEDS)
    return {"fold": fold, "arch": arch, "weights_sha256": sha, "parameters_per_seed": params,
            "split": {k: v for k, v in sp.items() if k != "select"}, "training": rec, "seconds": time.time() - t0,
            "select_scored": False}


def encoders(dataset, train=True):
    """v3_confirm.encoders for this study: every fold's weights, trained once if missing, checked against the
    records (the records play the part of ENCODERS_FROZEN). -> {fold: sha}."""
    import v3_confirm as C
    import v3_encoder as X
    import v3_rules as R
    arch, w = STATE["arch"], V.world()
    rp, data = records_path(arch, dataset), None
    for f in w.folds:
        p = arch_root(arch, dataset) / f / "weights.npz"
        if not p.exists():
            if not train:
                raise FileNotFoundError(f"{p.relative_to(HERE)}: run `python v3_arch.py --arch {arch} --dataset "
                                        f"{dataset} --encoders` (or git pull)")
            data = data or X.Data()
            r = train_fold(arch, data, f)
            rec = json.loads(rp.read_text("utf-8")) if rp.exists() else {"version": VERSION, "arch": arch, "folds": {}}
            rec["folds"][f] = dict(r, code=V.code_identity(), version=VERSION, arch_file=_FILE_SHA)
            rec["written"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            rp.parent.mkdir(parents=True, exist_ok=True)
            w.paths.write_json(rp, rec)
            print(f"encoder {arch} {dataset} {f}: trained in {r['seconds']:.0f}s, {r['parameters_per_seed']} "
                  f"parameters per seed (no select-run scoring)", flush=True)
    shas = {f: R.predictor_of(f).sha for f in w.folds}
    recs = records(arch, dataset)
    bad = [f for f in w.folds if recs.get(f) != shas[f]]
    if bad:
        raise RuntimeError(f"{dataset} {arch}: encoder weights differ from their records in {bad}")
    if any(R.predictor_of(f).arch != arch for f in w.folds):
        raise RuntimeError(f"{dataset}: a fold's weights are not {arch}")
    C.ENCODERS_FROZEN[dataset] = dict(shas)
    return shas


# ── the replacement in memory ────────────────────────────────────────────────────────────────────────────────────
def apply(arch):
    """Point the frozen pipeline of this process at this study's encoder (module docstring)."""
    if arch not in RUNS:
        raise ValueError(f"arch: one of {RUNS}")
    if arch == "gru" and not gpu():
        raise ValueError("arch gru is the GPU reference only (its CPU run is the confirmation itself)")
    import v3_confirm as C
    import v3_gpu as G
    import v3_rules as R
    if STATE["arch"] == arch:
        return
    if STATE["arch"] is not None:
        raise RuntimeError("one architecture per process")
    STATE["arch"] = arch
    os.environ[ENV] = arch
    G.apply()
    C._init_worker = init_worker
    if arch != "gru":
        _apply_encoder(arch, C, R)
    orig_ci, orig_md = C.code_identity, C.write_md
    on_gpu = gpu()
    if not getattr(orig_ci, "_arch", False):
        def code_identity(dataset):
            ident = {"confirm": orig_ci(dataset), "arch": arch, "arch_file": _FILE_SHA, "version": VERSION}
            if on_gpu:
                ident["gpu"] = G.identity()
            return V.world().paths.fingerprint(ident)
        code_identity._arch = True
        C.code_identity = code_identity

        def write_md(o, path):
            orig_md(o, path)
            what = f"{arch}{', GPU update' if on_gpu else ''}"
            L = Path(path).read_text("utf-8").split("\n")
            L[0] = L[0].replace("# EEMARL v3 confirmation:", f"# EEMARL v3 encoder study ({what}):")
            L[1:1] = ["", f"**EXPLORATORY, after the opening: encoder = {arch}"
                          + (" (the confirmation's own GRU)" if arch == "gru" else " instead of the GRU")
                          + (", Stage 4's PPO update on the GPU (v3_gpu.py; each cell's DEVICE.json)" if on_gpu else "")
                          + ". Decides nothing; the confirmation's verdict is the GRU's (results/confirm_<dataset>_final)."
                          " The tables use the confirmation's rule only as a common yardstick.** " + VERSION + "."]
            Path(path).write_text("\n".join(L), encoding="utf-8")
        C.write_md = write_md


def _apply_encoder(arch, C, R):
    """This study's encoder in place of the GRU (predictor, weights, records)."""
    R._PREDICTORS.clear()

    def predictor_of(fold):
        if fold not in R._PREDICTORS:
            path = arch_root(arch, R._W.dataset) / fold / "weights.npz"
            if not path.exists():
                raise FileNotFoundError(f"{path}: train this study's encoder first (v3_arch.py --encoders)")
            R._PREDICTORS[fold] = load_predictor(path)
        return R._PREDICTORS[fold]

    R.predictor_of = predictor_of
    C.encoder_path = lambda dataset, fold: arch_root(arch, dataset) / fold / "weights.npz"
    C.encoder_records = lambda dataset: records(arch, dataset)
    C.encoders = encoders


def init_worker(dataset, opening=False):
    import v3_confirm as C
    C.configure(dataset, opening)
    apply(os.environ[ENV])


# ── comparison of the three encoders ─────────────────────────────────────────────────────────────────────────────
def _per(root, folds, seeds):
    per, keys = {}, {}
    for f in folds:
        for s in seeds:
            p = Path(root) / "open" / "jobs" / f"{f}_s{s}.json"
            if not p.exists():
                return None, None
            j = json.loads(p.read_text("utf-8"))
            keys[(f, s)] = j["bundle_keys_sha256"]
            for k, v in j["summary"].items():
                per.setdefault(k, {}).setdefault(f, {})[s] = v
    return per, keys


def compare(dataset):
    """GRU (the opened confirmation) vs LSTM vs Transformer (and their GPU-update runs, when there) on the same
    opening bundles. 'gru (GPU)' - 'gru' is what the GPU update alone changes."""
    import v3_confirm as C
    import v3_headroom as HR
    d = C.DATASETS[dataset]
    folds, seeds, decisive = V.world().folds, C.SEEDS, d["decisive"]
    roots = {"gru": V.RESULTS / f"confirm_{dataset}_final"}
    for a in RUNS:
        if a != "gru":
            roots[a] = V.RESULTS / f"confirm_{dataset}_{tag_of(a, False)}"
        roots[f"{a} (GPU)"] = V.RESULTS / f"confirm_{dataset}_{tag_of(a, True)}"
    per, keys = {}, {}
    for a, r in roots.items():
        p, k = _per(r, folds, seeds)
        if p is not None:
            per[a], keys[a] = p, k
    if "gru" not in per or len(per) < 2:
        raise RuntimeError(f"{dataset}: needs the GRU opening and at least one other opened encoder ({sorted(per)})")
    for a in per:
        if keys[a] != keys["gru"]:
            raise RuntimeError(f"{dataset} {a}: opening bundles differ from the GRU's")
    M = C.METRICS
    out = {"version": VERSION, "dataset": dataset, "written": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "decisive": list(decisive), "encoders": list(per), "levels": {}, "vs_a": {}, "vs_gru": {}}
    for a, p in per.items():
        out["levels"][a] = {k: {m: HR.level({f: p[k][f] for f in decisive}, m) for m in M} for k in ("a", *C.ARMS)}
        out["vs_a"][a] = {arm: C.decide(p, arm, decisive, dataset) for arm in C.ARMS}
    for a, p in per.items():
        if a == "gru":
            continue
        out["vs_gru"][a] = {}
        for k in ("a", *C.ARMS):
            pair = {"a": per["gru"][k], "x": p[k]}
            out["vs_gru"][a][k] = {m: {"contrast": HR.contrast({f: pair["x"][f] for f in decisive},
                                                               {f: pair["a"][f] for f in decisive}, m),
                                       "prob_better": C.prob_better(pair["x"], pair["a"], m, decisive)} for m in M}
    od = V.RESULTS / "encoder_arch"
    od.mkdir(parents=True, exist_ok=True)
    (od / f"COMPARE_{dataset}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    f3 = lambda x: "–" if x is None else f"{x:.3f}"
    L = [f"# EEMARL v3 encoder study: {dataset} (EXPLORATORY, after the opening; decides nothing)", "",
         f"{VERSION}; written {out['written']}. Decisive folds {', '.join(decisive)}, seeds {seeds[0]}-{seeds[-1]}, "
         "the same opening bundles for every encoder (checked). gru = the opened confirmation (CPU). Every encoder has "
         "its own comparator (a): the same rule on that encoder's predictions. (GPU) = Stage 4's PPO update on the GPU "
         "(v3_gpu.py), everything else as on the CPU; gru (GPU) - gru shows what the device alone changes.", "",
         "## Levels (mean of the decisive fold means)", "", "| Encoder | Arm | E1 | P1 | depth | cost per engaged |",
         "|---|---|---|---|---|---|"]
    for a in per:
        for k in ("a", *C.ARMS):
            L.append(f"| {a} | {k} | " + " | ".join(f3(out['levels'][a][k][m]) for m in M) + " |")
    L += ["", "## Each encoder: arm − its own comparator (a): difference, P(better) (confirmation's rule as yardstick)",
          "", "| Encoder | Arm | E1 | P1 | depth | cost per engaged | all 4 pass |", "|---|---|---|---|---|---|---|"]
    for a in per:
        for arm in C.ARMS:
            dd = out["vs_a"][a][arm]
            cell = lambda m: (f"{C._c(dd[m]['contrast'])}, P {dd[m]['prob_better']['p']:.2f}"
                              + ("" if dd[m]["passed"] else " (fail)")) if dd[m].get("contrast") else "–"
            L.append(f"| {a} | {arm} | " + " | ".join(cell(m) for m in M) +
                     f" | {'yes' if all(dd[m]['passed'] for m in M) else 'no'} |")
    L += ["", "## Other encoder − GRU (same arm, paired by fold and seed): difference [95% CI], P(better than GRU)",
          "", "| Encoder | Arm | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|---|"]
    for a, r in out["vs_gru"].items():
        for k, rr in r.items():
            cell = lambda m: (f"{C._c(rr[m]['contrast'])}, P {rr[m]['prob_better']['p']:.2f}"
                              if rr[m]["contrast"] else "–")
            L.append(f"| {a} | {k} | " + " | ".join(cell(m) for m in M) + " |")
    L += ["", "P(better) counts ties as 1/2; lower cost is better. Exploratory: no multiple-testing correction across "
              "encoders; read as a sensitivity check of the confirmation to the encoder's architecture."]
    (od / f"COMPARE_{dataset}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--arch", choices=RUNS)
    ap.add_argument("--dataset", choices=("camlds", "casinolimit"), required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu",
                    help="cuda: Stage 4's PPO update on the GPU (v3_gpu.py); results in ..._arch_<arch>_gpu")
    ap.add_argument("--gpu-slots", type=int, default=0, help="with --device cuda: processes that may use the GPU "
                                                              "(v3_gpu.py --probe gives the number)")
    g = ap.add_mutually_exclusive_group(required=True)
    for k in ("encoders", "smoke", "starts", "cells", "open", "compare", "check"):
        g.add_argument(f"--{k}", action="store_true")
    a = ap.parse_args(argv)
    import v3_confirm as C
    import v3_gpu as G
    if a.compare:
        C.configure(a.dataset)
        compare(a.dataset)
        print(f"written: results/encoder_arch/COMPARE_{a.dataset}.md")
        return 0
    if not a.arch:
        ap.error("--arch is needed")
    os.environ[G.ENV_DEVICE] = a.device
    if a.device == "cuda":
        if a.gpu_slots < 1 and (a.smoke or a.cells):
            ap.error("--device cuda needs --gpu-slots >= 1 for --smoke and --cells")
        os.environ[G.ENV_SLOTS] = str(max(a.gpu_slots, 0))
        os.environ.setdefault(*G.CUBLAS)
    if a.arch == "gru" and a.device != "cuda":
        ap.error("--arch gru is the GPU reference only (--device cuda); its CPU run is the confirmation itself")
    C.configure(a.dataset)
    apply(a.arch)
    if a.encoders:
        if a.arch == "gru":
            print("the GRU's encoders are the confirmation's own (results/encoder); nothing to train")
            return 0
        for f, sha in encoders(a.dataset).items():
            print(f"encoder {a.arch} {a.dataset} {f}: {sha[:12]}")
        return 0
    if a.check:
        C.encoders(a.dataset, train=False)
        print(f"{a.arch} {a.dataset}: every fold's encoder matches its record")
        return 0
    if a.open and a.dataset == "casinolimit" and not (V.RESULTS / "confirm_casinolimit_final" / "open" /
                                                       "OPENED.json").exists():
        print("REFUSED: the GRU's CasinoLimit opening comes first (this study may not open CasinoLimit's "
              "evaluation runs before it)")
        return 5
    flag = next(k for k in ("smoke", "starts", "cells", "open") if getattr(a, k))
    return C.main(["--dataset", a.dataset, "--tag", tag_of(a.arch), "--workers", str(a.workers), f"--{flag}"])


if __name__ == "__main__":
    sys.exit(main())
