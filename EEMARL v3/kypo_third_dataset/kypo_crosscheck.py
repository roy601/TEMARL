# -*- coding: utf-8 -*-
"""Independent cross-check of the frozen KYPO rule labeller (EEMARL v3, Step 3) — NOT FROZEN, exploratory.

WHAT THIS IS. The frozen protocol (LABELING_PROTOCOL.md) calls for two independent *humans* (Apurba + Tushit) to
label 400 commands, to validate the rule labeller by Cohen's kappa. By user decision (2027-01-02) that human
double-labelling is waived; instead this module provides a *second, independently written labelling scheme* and
measures its agreement with the frozen rule. It is a weaker check than independent human raters:

  * it is written by the same author as the frozen rule, so it cannot catch conceptual bias shared by both schemes;
  * it is deterministic, so its "agreement" reflects only the design choices where the two schemes differ.

It is therefore reported as an AI self-consistency / code-review cross-check, explicitly NOT as human inter-rater
kappa, and it does NOT replace the human validation in any headline claim. Its value is to surface the command
classes where the frozen rule is coarse or arguable, so a reviewer knows where to look.

This scheme is written fresh from ATT&CK semantics (label space = CasinoLimit's 66 parent techniques). Where I judge
the frozen rule over- or under-labels, this scheme deliberately differs; those differences are the signal. Known
deliberate differences from the frozen rule:

  1. Active Scanning T1595: the frozen rule adds T1595 to every nmap/ping; here nmap/ping inside the range is internal
     discovery (T1046 service scan, T1018 host sweep), not pre-access reconnaissance, so T1595 is NOT added.
  2. Metasploit search/show/info/check: the frozen rule maps these to T1046+T1595; here browsing the module database
     carries no ATT&CK technique (none).
  3. nmap host-discovery (-sn/-sP/-sL): frozen rule -> T1046(+T1595); here -> T1018 (Remote System Discovery).
  4. cat /etc/passwd: here -> T1087 (Account Discovery), not file discovery.
  5. bash remote-service exploit (python CVE_*.py against webmin, sh exploit.sh, ruby <id>): the frozen rule leaves
     these unlabelled (it reserves T1203, which is not in the 66); here they are T1210 (Exploitation of Remote
     Services), which IS in the 66, because the target is a remote service.
  6. cat of a private key / hash / .bash_history / .gnupg: here -> T1552 (Unsecured Credentials).
  7. ssh-keygen: here -> none (key management), not T1098.

Reads only. Writes nothing except the report file you pass on the command line.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kypo_audit as A  # noqa: E402  (trusted local module; kappa maths reused)
import kypo_label as L  # noqa: E402  (the frozen rule, for the VOCAB only)

VOCAB = set(L.vocab())
VERSION = "kypo independent cross-check scheme 1.0 (2027-01-02)"

_NONE_HEADS = {
    "cd", "pwd", "clear", "exit", "quit", "history", "man", "help", "echo", "nano", "vim",
    "touch", "cp", "mv", "mkdir", "rm", "cksum", "openssl", "searchsploit", "service",
    "msfdb", "back", "connect", "sessions", "options", "set", "setg", "unset", "show",
    "info", "search", "check", "ll",
}


def _head(cmd: str) -> str:
    s = cmd.strip()
    if not s:
        return ""
    tok = s.split()
    h = tok[0]
    if h == "sudo" and len(tok) > 1:
        h = tok[1]
    h = h.rsplit("/", 1)[-1]
    if h.startswith("./"):
        h = h[2:]
    for ext in (".py", ".sh", ".rb", ".pl", ".exe", ".bin"):
        if h.endswith(ext):
            h = h[: -len(ext)]
    return h.lower()


def _looks_fragment(cmd: str) -> bool:
    """A pasted key / base64 / output fragment logged as a pseudo-command, not a real command."""
    s = cmd.strip()
    if not s:
        return True
    # long unbroken base64-ish blob
    if len(s) >= 24 and re.fullmatch(r"[A-Za-z0-9+/=]+", s.replace(" ", "")):
        return True
    if s.startswith("-----") or s.startswith("Proc-Type") or s.startswith("DEK-Info"):
        return True
    if re.match(r"^\d+/(tcp|udp)\b", s):            # "22/tcp open nfs"  (scan output line)
        return True
    if s.startswith("-") and not s.startswith("--"):  # bare flag fragment "-r desktop"
        return True
    return False


def xlabel(cmd: str, cmd_type: str = "bash-command", machine: str = "") -> frozenset:
    """My independent technique set for one command. Constrained to the 66."""
    s = cmd.strip()
    if _looks_fragment(cmd):
        # one exception: an echo that reconstructs a private key is credential handling
        if "BEGIN RSA PRIVATE KEY" in cmd or "PRIVATE KEY" in cmd:
            return frozenset({"T1552"})
        return frozenset()
    h = _head(cmd)
    out: set[str] = set()

    if cmd_type == "msf-command":
        # selecting/using an exploit or auth-bypass module, or firing it, is remote-service exploitation
        if h == "use":
            if re.search(r"exploit|backdoor|webmin|libssh|auth_bypass|webapp|\bhttp\b|cve", s, re.I):
                out.add("T1210")
            # "use 0", "use auxiliary", bare "use" -> selection/config only
        elif h in ("exploit", "run"):
            out.add("T1210")
        elif h == "shell":
            out.add("T1059")
        # search/show/info/check/set/back/connect/sessions/options/ls/cd/history -> none
        return frozenset(t for t in out if t in VOCAB)

    # ---- bash-command ----
    if h in _NONE_HEADS:
        # a couple of content-aware refinements on otherwise-neutral heads
        if h == "echo" and "PRIVATE KEY" in cmd:
            out.add("T1552")
        if h in ("nano", "vim") and re.search(r"authorized_keys", s):
            out.add("T1098")
        return frozenset(t for t in out if t in VOCAB)

    # discovery
    if h in ("ls", "find", "locate", "dir"):
        out.add("T1083")
    elif h == "cat":
        if re.search(r"/etc/passwd", s):
            out.add("T1087")
        elif re.search(r"/etc/shadow", s):
            out.add("T1003")
        elif re.search(r"id_rsa|\.ssh|\bhash\b|\.bash_history|\.gnupg|key", s, re.I):
            out.add("T1552")
        else:
            out.add("T1083")
    elif h in ("ifconfig", "ip", "ipconfig"):
        out.add("T1016")
    elif h in ("ss", "netstat"):
        out.add("T1049")
    elif h in ("systemctl",):
        out.add("T1007")
    elif h in ("who", "whoami", "id", "groups"):
        out.add("T1033")
    elif h == "ping":
        out.add("T1018")
    elif h == "nmap":
        if re.search(r"--help|-h(\s|$)", s) or s.strip() in ("nmap", "nmap--help"):
            pass  # help / bare invocation
        elif re.search(r"-s[nPL]\b|-sn\b|-sP\b|-sL\b", s):
            out.add("T1018")           # host discovery
        elif re.search(r"\d+\.\d+\.\d+\.\d+", s) or re.search(r"-s\w|-p|-A|-O|-v\b", s):
            out.add("T1046")           # service/port scan
    elif h in ("nikto", "wpscan", "wfuzz"):
        out.add("T1046")
    # credential access / brute force
    elif h in ("john", "fcrackzip", "hashcat", "hydra"):
        out.add("T1110")
    elif h == "ssh2john":
        out.add("T1110")
    elif h in ("chmod", "chown", "chgrp"):
        out.add("T1222")
    elif h == "passwd" or (h == "sudo" and "passwd" in s):
        out.add("T1098")
    elif h in ("su",):
        out.add("T1548")
    # remote services / lateral / transfer / execution
    elif h == "ssh":
        out.add("T1021")
        if re.search(r"cat\s+.*id_rsa|\.ssh/id_rsa", s):
            out.add("T1552")
    elif h == "scp":
        out.add("T1570")
    elif h in ("wget", "curl", "git"):
        out.add("T1105")
    elif h == "nc" or h == "netcat":
        out.add("T1059")
    elif h in ("msfconsole", "msf6", "mfsconsole", "msfvenom"):
        out.add("T1587" if h == "msfvenom" else "T1059")
    elif h == "sqlmap":
        out.add("T1210")
    elif h in ("python", "python3", "sh", "bash", "ruby", "perl"):
        # a remote-service exploit launcher -> T1210; ssh2john invoked via python -> T1110
        if "ssh2john" in s:
            out.add("T1110")
        elif re.search(r"cve|webmin|exploit|backdoor|\d{4}_\d{5}|\b4\d{4}\b", s, re.I) \
                or re.search(r"https?:|:\d{3,5}\b|\d+\.\d+\.\d+\.\d+", s):
            out.add("T1210")
        # editing handled above; a bare interpreter -> none
    elif h == "sha512sum" or h == "md5sum" or h == "sha256sum":
        out.add("T1083")
    # gibberish / non-commands (negativeacl, vague, cdclear, metasploit, webmin, module.info,
    # ruby without an exploit id, etc.) fall through to empty.
    if h == "ruby" and re.search(r"\b\d{4,5}\b", s):   # ruby <exploit-db id>
        out.add("T1210")

    return frozenset(t for t in out if t in VOCAB)


def report(sheet_path: str) -> dict:
    """Agreement of the frozen rule vs this independent scheme, reusing the frozen kappa maths.

    Builds a throwaway sheet whose labeller_A = rule_label and labeller_B = this scheme's label, then calls
    kypo_audit.kappa on it, so the statistics are computed by exactly the same code the human check would use."""
    import tempfile
    rows = list(csv.DictReader(open(sheet_path, encoding="utf-8"), delimiter="\t"))
    disagree = []
    tmp = Path(tempfile.mkdtemp(prefix="kypo_xcheck_")) / "pairs.tsv"
    with tmp.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["sample_id", "cmd", "rule_label", "labeller_A", "labeller_B"])
        for r in rows:
            rule = A._parse_set(r["rule_label"])
            mine = xlabel(r["cmd"], r["cmd_type"], r["machine"])
            w.writerow([r.get("sample_id", ""), r["cmd"].replace("\t", " "),
                        r["rule_label"], " ".join(sorted(rule)) or "-", " ".join(sorted(mine)) or "-"])
            if rule != mine:
                disagree.append((r["cmd_type"], r["machine"], r["cmd"], sorted(rule), sorted(mine)))
    stats = A.kappa(tmp)
    try:
        tmp.unlink()
        tmp.parent.rmdir()
    except OSError:
        pass
    return {"n": len(rows), "stats": stats, "disagreements": disagree}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python -I kypo_crosscheck.py SHEET.tsv", file=sys.stderr)
        raise SystemExit(2)
    rep = report(sys.argv[1])
    s = rep["stats"]
    es = s["exact_set"]
    print(f"rows {rep['n']}  (rule vs independent scheme; NOT human inter-rater)")
    print(f"exact-set agreement {es['observed_agreement']:.3f}  Cohen kappa {es['kappa']:.3f}")
    print(f"mean per-technique kappa {s['mean_per_technique_kappa']}  mean Jaccard {s['mean_jaccard']}")
    print(f"disagreements {len(rep['disagreements'])} of {rep['n']}")
    import collections as _c
    heads = _c.Counter()
    for ct, m, cmd, rule, mine in rep["disagreements"]:
        heads[_head(cmd) if ct != "msf-command" else "msf:" + _head(cmd)] += 1
    print("top disagreement heads:", heads.most_common(12))
