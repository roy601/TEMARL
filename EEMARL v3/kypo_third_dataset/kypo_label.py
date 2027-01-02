# -*- coding: utf-8 -*-
"""Rule labeller for KYPO shell commands (EEMARL v3, Step 3). FROZEN with LABELING_PROTOCOL.md (2027-01-02).

CasinoLimit ships its own reviewed ATT&CK labels (the dataset's output/system_labels/); KYPO ships none. So KYPO's
labels are made here, and every labelling decision is a rule written down in LABELING_PROTOCOL.md and checked against
a human double-labelling of 400 commands (kypo_sample.py, target Cohen's kappa >= 0.7). Nothing here reads a model, a
score or an outcome.

Label space: CasinoLimit's 66 parent techniques (casinolimit_real/out/vocab.json), so the frozen CL-D1.0 world and
encoder (NT = 66) read KYPO unchanged and the two corpora share one taxonomy. A command that needs a technique outside
the 66 is deliberately left UNLABELLED here (returned as the empty set) and is counted by the audit; it never invents
a 67th technique.

The rules mirror CasinoLimit's measured head -> technique conventions (dataset_survey/casinolimit_steps.py produced
them from the authors' labels; the modal mapping per command head is reproduced below). Matching is on the command's
first token (its head), with a few argument refinements. Every rule is first-token plus an explicit pattern, so a human
can check it. A command matches at most one head rule; refinements ADD techniques to that rule's set.

    label(cmd, cmd_type, machine) -> frozenset of technique ids (possibly empty)

`machine` and `cmd_type` are passed so the protocol can make a head mean different techniques on a target shell vs. the
attacker shell, or inside Metasploit; today only the msf rules use cmd_type.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
VOCAB_PATH = REPO / "casinolimit_real" / "out" / "vocab.json"
VERSION = "kypo labeller 1.1 (frozen 2027-01-02)"


def vocab() -> list:
    """CasinoLimit's 66 parent techniques, sorted (the label space)."""
    return json.loads(VOCAB_PATH.read_text(encoding="utf-8"))["parent_techniques"]


def _head(cmd: str) -> str:
    """The command's first token, lower-cased, path and 'sudo'/'./' stripped; '' for an empty command."""
    toks = re.split(r"\s+", (cmd or "").strip())
    if not toks or not toks[0]:
        return ""
    h = toks[0]
    if h in ("sudo", "doas") and len(toks) > 1 and not toks[1].startswith("-"):
        h = toks[1]
    h = h.split("/")[-1].lstrip(".").lower()
    h = re.sub(r"\.(py|sh|rb|pl|exe|bin)$", "", h)           # a tool invoked as a script: ssh2john.py -> ssh2john
    return h


# ── head -> technique set (the backbone; CasinoLimit's modal mapping, extended to KYPO-only tools in the same taxonomy)
# Each technique is one of the 66; verify() checks that. Comments name the ATT&CK technique, not how to run it.
HEAD = {
    # Discovery
    "ls": {"T1083"}, "ll": {"T1083"}, "la": {"T1083"}, "dir": {"T1083"}, "find": {"T1083"}, "locate": {"T1083"},
    "du": {"T1083"}, "tree": {"T1083"}, "cd": set(),                       # navigation alone carries no technique
    "id": {"T1033"}, "whoami": {"T1033"}, "w": {"T1033"}, "who": {"T1033"}, "groups": {"T1069"}, "lastlog": {"T1033"},
    "ps": {"T1057"}, "pstree": {"T1057"}, "top": {"T1057"}, "htop": {"T1057"},
    "uname": {"T1082"}, "lsb_release": {"T1082"}, "hostnamectl": {"T1082"}, "arch": {"T1082"},
    "hostname": {"T1592"}, "dnsdomainname": {"T1592"},
    "ss": {"T1049"}, "netstat": {"T1049"}, "lsof": {"T1049"},
    "ip": {"T1016"}, "ifconfig": {"T1016"}, "ipconfig": {"T1016"}, "route": {"T1016"}, "arp": {"T1016"},
    "iwconfig": {"T1016"},
    "systemctl": {"T1007"}, "service": {"T1007"}, "chkconfig": {"T1007"},
    "sudo": {"T1069"},                                                      # bare 'sudo -l' / 'sudo -L'
    "docker": {"T1613"}, "runc": {"T1613"}, "kubectl": {"T1613"}, "podman": {"T1613"},
    "dpkg": {"T1518"}, "rpm": {"T1518"}, "snap": {"T1518"}, "apt-cache": {"T1518"}, "yum": {"T1518"},
    "mount": {"T1083"}, "df": {"T1083"},
    # Active scanning / network service discovery
    "nmap": {"T1046", "T1595"}, "namp": {"T1046", "T1595"}, "masscan": {"T1046", "T1595"}, "zenmap": {"T1046", "T1595"},
    "arp-scan": {"T1046", "T1595"}, "netdiscover": {"T1046", "T1595"}, "nikto": {"T1046", "T1595"},
    "wpscan": {"T1046", "T1595"}, "golismero": {"T1046", "T1595"}, "ike-scan": {"T1046", "T1595"},
    "ping": {"T1018", "T1595"}, "traceroute": {"T1018", "T1595"}, "fping": {"T1018", "T1595"},
    "host": {"T1016"}, "dig": {"T1590"}, "nslookup": {"T1590"}, "whois": {"T1590"},
    "telnet": {"T1046"}, "nc": {"T1046"}, "ncat": {"T1046"}, "socat": {"T1046"},
    # Remote services / lateral movement
    "ssh": {"T1021"}, "sshpass": {"T1021"}, "rdesktop": {"T1021"}, "xfreerdp": {"T1021"}, "rsh": {"T1021"},
    "scp": {"T1570"}, "rsync": {"T1570"}, "sftp": {"T1570"},
    # Ingress tool transfer / download
    "wget": {"T1105"}, "curl": {"T1105"}, "git": {"T1105"}, "apt": {"T1105"}, "apt-get": {"T1105"},
    "pip": {"T1105"}, "pip3": {"T1105"},
    # Credential access
    "fcrackzip": {"T1110"}, "frackzip": {"T1110"}, "fcrack": {"T1110"}, "john": {"T1110"}, "hashcat": {"T1110"},
    "hydra": {"T1110"}, "medusa": {"T1110"}, "ssb": {"T1110"}, "crunch": {"T1110"},
    "ssh2john": {"T1110"}, "zip2john": {"T1110"}, "john2ssh": {"T1110"}, "unshadow": {"T1110"},
    "tcpdump": {"T1040"}, "tshark": {"T1040"}, "wireshark": {"T1040"}, "dsniff": {"T1040"},
    # Privilege escalation / elevation
    "su": {"T1548"}, "sudo su": {"T1548"}, "pkexec": {"T1548"},
    "searchsploit": {"T1595"},                                             # searching for an exploit: recon of services
    # Defence evasion / cleanup
    "rm": {"T1070"}, "shred": {"T1070"}, "unset": {"T1070"},
    "chmod": {"T1222"}, "chown": {"T1222"}, "chattr": {"T1222"},
    "base64": {"T1132"}, "xxd": {"T1132"}, "openssl": {"T1132"},
    # Collection (files of interest, mail)
    "mutt": {"T1114"}, "s-nail": {"T1114"}, "mail": {"T1114"}, "mailx": {"T1114"},
    "tar": {"T1560"}, "zip": {"T1560"}, "gzip": {"T1560"}, "gunzip": set(), "unzip": set(),
    # Account manipulation / persistence
    "passwd": {"T1098"}, "usermod": {"T1098"}, "useradd": {"T1136"}, "adduser": {"T1136"}, "crontab": {"T1053"},
    "ssh-keygen": {"T1098"}, "ssh-add": {"T1098"}, "ssh-copy-id": {"T1098"},
    # Execution framework (Metasploit bash side)
    "msfconsole": {"T1059"}, "mfsconsole": {"T1059"}, "msfcli": {"T1059"}, "msf": {"T1059"}, "msf5": {"T1059"},
    "msf6": {"T1059"}, "metasploit": {"T1059"}, "msfdb": {"T1059"}, "msfvenom": {"T1059"}, "armitage": {"T1059"},
    # Scripting / exploitation launchers (technique refined by argument below)
    "python": {"T1059"}, "python2": {"T1059"}, "python3": {"T1059"}, "ruby": {"T1059"}, "perl": {"T1059"},
    "bash": {"T1059"}, "sh": {"T1059"}, "gcc": {"T1059"}, "make": {"T1059"},
    "sqlmap": {"T1210"},        # exploiting a remote service; CasinoLimit's 66 has no T1190 (Exploit Public-Facing App)
}

# editors / pagers / shell noise that carry no technique on their own (CasinoLimit labels their CONTENT, not the editor)
_NO_TECHNIQUE = {"clear", "exit", "history", "man", "help", "pwd", "echo", "export", "alias", "which", "whatis",
                 "nano", "vim", "vi", "emacs", "gedit", "cat", "less", "more", "head", "tail", "touch", "mkdir",
                 "rmdir", "cp", "mv", "ln", "grep", "egrep", "sort", "uniq", "wc", "sed", "awk", "tee", "diff",
                 "chsh", "reset", "source", "set", "unalias", "type", "env", "printf", "date", "sleep", "kill"}

# Argument refinements: (compiled pattern over the WHOLE command, lower-cased) -> techniques to ADD. Applied after the
# head rule, in order. These encode the content that CasinoLimit's reviewers labelled on files and exploit launchers.
_REFINE = [
    (re.compile(r"/etc/shadow|/etc/passwd|\bunshadow\b|id_rsa|\.ssh|private[_-]?key|\.pem\b|dek-info|begin .*private key"),
     {"T1003"}),                                                           # OS credential material
    (re.compile(r"\b(cat|less|more|head|tail|vim|vi|nano|strings|xxd|grep)\b.*(mail|inbox|/var/mail|\.msg|invoices?|\.eml)"),
     {"T1114"}),                                                           # reading mail / collected files
    (re.compile(r"\bcat\b|\bless\b|\bmore\b|\bstrings\b|\bvim\b|\bvi\b|\bnano\b|\bhead\b|\btail\b"),
     {"T1083"}),                                                           # reading a file of interest (discovery)
    (re.compile(r"\b(cp|scp|rsync)\b.*(\.zip|\.tar|\.gz|flag|invoices?|snapshot|\.xlsx|\.pdf|secret)"),
     {"T1570"}),                                                           # staging/transferring a collected file
    (re.compile(r"\b(wget|curl|git|scp)\b.*(exploit|cve-?\d|poc|\.sh\b|\.py\b|\.rb\b|\.c\b|payload|backdoor|msfvenom)"),
     {"T1105"}),                                                           # downloading an exploit/tool
    # exploit launch (python/ruby/sh running a CVE/webmin/reverse script) would be ATT&CK T1203 "Exploitation for
    # Client Execution", which is NOT one of the 66 -> the protocol leaves it UNLABELLED on the bash side (the audit
    # counts it; on the Metasploit side the msf branch labels exploitation as T1210). No refinement is added here.
    (re.compile(r"\b(nc|ncat|socat)\b.*(-l|-e|/bin/sh|/bin/bash|reverse|4444|lport)"),
     {"T1021"}),                                                           # bind/reverse shell over the network service
    (re.compile(r"-m\s+http\.server|simplehttp|python.*httpserver|php\s+-s"),
     {"T1105"}),                                                           # hosting files to deliver
]


def label(cmd: str, cmd_type: str = "bash-command", machine: str = "attacker") -> frozenset:
    """The technique ids of one command, as a frozenset of the 66 vocabulary labels (possibly empty). Deterministic."""
    c = (cmd or "").strip()
    low = c.lower()
    head = _head(c)
    out = set()
    if cmd_type == "msf-command":
        # inside Metasploit (labeller 1.1): using/firing an exploit or auth-bypass module is exploitation of a remote
        # service; 'db_nmap' literally runs nmap so it is a network scan; everything else -- browsing the module
        # database ('search'/'show'/'info'/'check'), listing the workspace ('hosts'/'services'), and
        # configuration/navigation ('set'/'use auxiliary'/'sessions'/'options'/'back') -- carries no ATT&CK technique.
        if re.match(r"(use\s+.*(exploit|backdoor|auth[_ ]?bypass|libssh|webmin|cve)|exploit\b|run\b|rexploit\b)", low):
            out |= {"T1210"}                                               # exploitation of a remote service
        elif re.match(r"db_nmap\b", low):
            out |= {"T1046", "T1595"}                                      # db_nmap runs nmap: a real network scan
        # search/show/info/check/hosts/services/analyze/set/... -> empty by design (1.1: was T1046+T1595)
        return frozenset(t for t in out if t in _VOCAB)
    if head == "sudo" and re.match(r"sudo\s+su\b", low):
        out |= HEAD["sudo su"]
    elif head in HEAD:
        out |= HEAD[head]
    elif head in _NO_TECHNIQUE:
        out |= set()
    # refinements add content techniques (also to no-technique heads like cat/grep)
    for pat, techs in _REFINE:
        if techs and pat.search(low):
            out |= techs
    return frozenset(t for t in out if t in _VOCAB)


_VOCAB = set(vocab())


def emittable() -> set:
    """Every technique any rule can emit (for verify / the protocol table)."""
    s = set()
    for v in HEAD.values():
        s |= v
    for _, techs in _REFINE:
        s |= techs
    s |= {"T1210", "T1046", "T1595"}                                       # the msf branch
    return {t for t in s if t}


def verify() -> dict:
    """Every technique a rule can emit is one of the 66. Raises otherwise. Returns coverage of the vocabulary."""
    bad = sorted(t for t in emittable() if t not in _VOCAB)
    if bad:
        raise RuntimeError(f"rules emit techniques outside CasinoLimit's 66: {bad}")
    used = emittable()
    return {"vocab": len(_VOCAB), "techniques_rules_can_emit": len(used),
            "vocab_never_emitted": sorted(set(_VOCAB) - used)}
