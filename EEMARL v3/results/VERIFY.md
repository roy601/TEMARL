# EEMARL v3 result verification (audit 5)

Every saved development run of `results/` checked and run again with the code on disk (full replay). No evaluation run is read. Written 2026-12-27T00:00:03.

Machine: processor Intel64 Family 6 Model 183 Stepping 1, GenuineIntel, machine AMD64, system Windows-11-10.0.26300-SP0, python 3.12.3, numpy 2.5.2, scipy 1.18.1.

| Run folder | Stage | Rules | Jobs | Code as written | Learners | Analysis recomputed | Replay identical | Result |
|---|---|---|---|---|---|---|---|---|
| headroom/camlds_camlds | 1 | 47 | 20 | earlier | 3 | last bit (relative 4.4e-15) | 940/940 | **PASS** |
| headroom/casinolimit_all | 1 | 47 | 20 | earlier | 0 | last bit (relative 4.8e-15) | 940/940 | **PASS** |
| headroom/casinolimit_arrival | 1 | 47 | 20 | earlier | 0 | last bit (relative 5.0e-15) | 940/940 | **PASS** |
| headroom/casinolimit_none | 1 | 47 | 20 | earlier | 3 | last bit (relative 5.1e-15) | 940/940 | **PASS** |
| headroom/casinolimit_privesc | 1 | 47 | 20 | earlier | 0 | last bit (relative 4.9e-15) | 940/940 | **PASS** |
| stage2/camlds_camlds | 2 | 46 | 20 | earlier | 3 | last bit (relative 4.3e-15) | 920/920 | **PASS** |
| stage2/casinolimit_none | 2 | 46 | 20 | earlier | 3 | last bit (relative 4.9e-15) | 920/920 | **PASS** |
| stage2/casinolimit_privesc | 2 | 46 | 20 | earlier | 0 | last bit (relative 5.1e-15) | 920/920 | **PASS** |
| audit/camlds_camlds | audit | 146 | 20 | same | 3 | identical | 2920/2920 | **PASS** |
| audit/casinolimit_none | audit | 146 | 20 | same | 3 | identical | 2920/2920 | **PASS** |
| audit/casinolimit_privesc | audit | 146 | 20 | same | 0 | identical | 2920/2920 | **PASS** |

Problems: none.


'earlier' = the run was written before a later edit of a v3 file; the exact replay with the code on disk is what accepts it. 'last bit' = the recomputed analysis equals the saved one up to floating point (relative 1e-12): its t-interval bounds and p values differ in the last bit between numpy/scipy builds; means and simulated numbers are compared exactly.

**Overall: PASS** (4410s)
