# EEMARL v3 result verification (audit 5)

Every saved development run of `results/` checked and run again with the code on disk (full replay). No evaluation run is read. Written 2026-12-26T21:47:54.

Machine: processor Intel64 Family 6 Model 183 Stepping 1, GenuineIntel, machine AMD64, system Windows-11-10.0.26300-SP0, python 3.12.3, numpy 2.5.2.

| Run folder | Stage | Rules | Jobs | Code as written | Learners | Replay identical | Result |
|---|---|---|---|---|---|---|---|
| headroom/camlds_camlds | 1 | 47 | 20 | earlier | 3 | 940/940 | **FAIL** |
| headroom/casinolimit_all | 1 | 47 | 20 | earlier | 0 | 940/940 | **FAIL** |
| headroom/casinolimit_arrival | 1 | 47 | 20 | earlier | 0 | 940/940 | **FAIL** |
| headroom/casinolimit_none | 1 | 47 | 20 | earlier | 3 | 940/940 | **FAIL** |
| headroom/casinolimit_privesc | 1 | 47 | 20 | earlier | 0 | 940/940 | **FAIL** |
| stage2/camlds_camlds | 2 | 46 | 20 | earlier | 3 | 920/920 | **FAIL** |
| stage2/casinolimit_none | 2 | 46 | 20 | earlier | 3 | 920/920 | **FAIL** |
| stage2/casinolimit_privesc | 2 | 46 | 20 | earlier | 0 | 920/920 | **FAIL** |
| audit/camlds_camlds | audit | 146 | 20 | same | 3 | 2920/2920 | **PASS** |
| audit/casinolimit_none | audit | 146 | 20 | same | 3 | 2920/2920 | **PASS** |
| audit/casinolimit_privesc | audit | 146 | 20 | same | 0 | 2920/2920 | **PASS** |

Problems: 

- headroom/camlds_camlds: analysis recomputed from the saved jobs differs in: ['gates', 'information_value']
- headroom/casinolimit_all: analysis recomputed from the saved jobs differs in: ['gates', 'information_value']
- headroom/casinolimit_arrival: analysis recomputed from the saved jobs differs in: ['gates', 'information_value']
- headroom/casinolimit_none: analysis recomputed from the saved jobs differs in: ['gates', 'information_value']
- headroom/casinolimit_privesc: analysis recomputed from the saved jobs differs in: ['gates', 'information_value']
- stage2/camlds_camlds: analysis recomputed from the saved jobs differs in: ['gates', 'information_value']
- stage2/casinolimit_none: analysis recomputed from the saved jobs differs in: ['gates', 'information_value']
- stage2/casinolimit_privesc: analysis recomputed from the saved jobs differs in: ['gates', 'information_value']

'earlier' = the run was written before a later edit of a v3 file; the exact replay with the code on disk is what accepts it.

**Overall: FAIL** (1918s)
