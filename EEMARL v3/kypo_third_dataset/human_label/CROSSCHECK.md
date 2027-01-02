# KYPO rule-labeller cross-check (AI independent scheme) — exploratory, NOT human inter-rater

Written for: the thesis committee and the supervisor.

## What this is, and what it is not

The frozen protocol (`LABELING_PROTOCOL.md` §7) asks for two **independent human** labellers (Apurba Roy, Tushit Roy)
to label 400 commands so their Cohen's κ validates the thesis-made rule labels. **By decision on 2027‑01‑02 that human
double-labelling was waived** (revision 2 in the protocol's §9). In its place, this is a **second labelling scheme
written independently from ATT&CK semantics** (`kypo_crosscheck.py`, `kypo independent cross-check scheme 1.0`), and the
number below is its agreement with the frozen rule.

This is **weaker** than independent human raters and is reported as such:

* both schemes were written by the same author, so **shared conceptual bias cannot be detected** by this check;
* both are deterministic, so the "agreement" measures only where the two designs were *chosen* to differ;
* the frozen rule was then **revised to 1.1 partly in response to this check** (§9 revision 3), so the post‑1.1 numbers
  here are **no longer fully independent** of the rule.

It is therefore an **AI self-consistency / code-review cross-check**, not the human inter-rater κ the protocol's
headline validation calls for. It must **not** be reported as "human κ". Its genuine value was to make me re-check the
rule against CasinoLimit's own author labels (below) and to locate the few command classes still worth flagging.

## Result (400-command sample, seed 30110202)

| Metric | vs rule 1.0 | vs rule 1.1 (current) | Target |
|---|---:|---:|---:|
| exact-set agreement | 0.738 | **0.787** | — |
| Cohen's κ (set-as-category) | 0.669 | **0.726** | — |
| mean per-technique κ | 0.582 | **0.594** | ≥ 0.70 |
| mean Jaccard | 0.773 | **0.823** | — |
| disagreements | 105 / 400 | **85 / 400** | — |

**The mean per-technique κ (0.594) does not meet the 0.70 target**, and as an AI check it could not count as headline
evidence even if it did. The gap is concentrated in a few conventions, not spread across the taxonomy.

## What the first cross-check changed, and what it did NOT

The first run (vs 1.0) flagged 105 disagreements. Checking each against **CasinoLimit's own author-provided labels**
sorted them into three kinds:

1. **The rule was right; the cross-check was wrong (kept the rule).** The biggest driver — adding **Active Scanning
   T1595** to `nmap`/`ping` — is *faithful to CasinoLimit*: CasinoLimit `nmap` → T1046 (499) / T1595 (506), `ping` →
   T1018 (140) / T1595 (141). Dropping T1595 (as the cross-check scheme does) would label KYPO by a different
   convention than CasinoLimit and break the cross-corpus comparison. Likewise bash `python CVE…` launchers: CasinoLimit
   labels `python`/`sh` mostly T1059/T1518, not T1210, so the rule's T1059 was kept, not changed to the cross-check's
   T1210.
2. **The rule was wrong with no CasinoLimit anchor (fixed in 1.1).** Metasploit *browsing* — `search`/`show`/`info`/
   `check` — was mapped to T1046+T1595. CasinoLimit has no Metasploit, so there is no convention to mirror, and browsing
   the module database is not network scanning. **1.1 maps it to none** (and `use …auth_bypass/libssh/webmin/cve` →
   T1210, `db_nmap` → T1046+T1595). This removed ~20 disagreements and dropped coverage 65.9 % → 61.3 %.
3. **Genuinely contested, left as-is.** Editing `nano <file>` (rule T1083 vs scheme none; CasinoLimit uses T1587 —
   neither matches), and Credential-Access naming for reading a private key / hash (T1003 vs T1552 vs T1087). These are
   arguable in ATT&CK; the rule keeps its head-based choice and declares them here.

## Remaining disagreements vs 1.1 (85 of 400), by pattern

| # | frozen rule | cross-check | example | who is right |
|---:|---|---|---|---|
| 21 | T1046 + T1595 | T1046 | `nmap -p 22 -sV … 172.18.1.5` | **rule** (mirrors CasinoLimit) |
| 8 | T1083 | *(none)* | `nano wordlist.txt` | contested (CasinoLimit uses T1587) |
| 7 | T1046 + T1595 | *(none)* | `nmap --help` | rule labels by head even on `--help`; minor |
| 6 | T1059 | T1210 | `python CVE_2019_15107.py http://…` | **rule** (CasinoLimit `python` ≈ T1059/T1518) |
| 4 | T1046 + T1595 | T1018 | `nmap -sL 172.18.1.5` | rule (mirrors CasinoLimit) |
| 4 | T1059 | *(none)* | `msfdb`, `service postgresql start` | contested |
| 3 | T1003 + T1021 | T1021 | `ssh -F ~/.ssh/…-config …` | contested (path-triggered T1003) |
| 3 | T1059 | T1110 | `python ssh2john.py` | contested |
| 3 | T1083 | T1552 | `cat hash` | contested (credential naming) |
| 2 | T1570 | *(none)* | `root@attacker:~# scp admin@…:…` | **rule** (cross-check head parser missed it) |

(Full machine-readable list — all 33 patterns — in `CROSSCHECK.json`.)

## Honest conclusion

This AI cross-check does **not** clear the 0.70 bar and, being non-human, could not serve as headline validation
regardless. Its real payoff was forcing a check against CasinoLimit's author labels, which showed the frozen rule's
main conventions (T1595 on scanning, T1059 on bash exploit launchers) are **faithful to CasinoLimit**, and exposed one
genuine defect (Metasploit browsing) now fixed in 1.1. After 1.1 the labels are stable under independent re-derivation
(0.787 exact-set, 0.823 Jaccard) with disagreements confined to documented, mostly-contested classes. **No headline
KYPO claim rests on label quality; KYPO is verification-only** (protocol §6, §7, §9).
