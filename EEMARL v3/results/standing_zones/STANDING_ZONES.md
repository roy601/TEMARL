# Stage 1 addendum: standing decoys by zone (development data)

EEMARL v3 stage 3b 0.1 (2026-12-28); written 2026-12-28T13:02:53. CAM-LDS, folds MF1, MF4, the learners' own score bundles. Standing low_network decoys only in the listed zones (a zone without a want whose action is ordinary answers low_network). Empty list = the base rule; all four = the base rule's '+low' (both checked equal to Stage 2 exactly). Development data, not an independent evaluation.

## Seeds 10-14

| Rule | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| `joint:predicted+low[]` | 10.586 | 0.258 | 8.196 | 0.641 |
| `joint:predicted+low[DMZ]` | 10.689 | 0.259 | 8.162 | 0.678 |
| `joint:predicted+low[LAN]` | 10.860 | 0.259 | 8.469 | 0.691 |
| `joint:predicted+low[User]` | 10.701 | 0.257 | 8.284 | 0.666 |
| `joint:predicted+low[Admin]` | 10.586 | 0.258 | 8.196 | 0.736 |
| `joint:predicted+low[DMZ,LAN]` | 10.953 | 0.260 | 8.424 | 0.727 |
| `joint:predicted+low[DMZ,User]` | 10.805 | 0.258 | 8.250 | 0.702 |
| `joint:predicted+low[DMZ,Admin]` | 10.689 | 0.259 | 8.162 | 0.773 |
| `joint:predicted+low[LAN,User]` | 10.976 | 0.259 | 8.557 | 0.714 |
| `joint:predicted+low[LAN,Admin]` | 10.860 | 0.259 | 8.469 | 0.783 |
| `joint:predicted+low[User,Admin]` | 10.701 | 0.257 | 8.284 | 0.760 |
| `joint:predicted+low[DMZ,LAN,User]` | 11.069 | 0.260 | 8.512 | 0.750 |
| `joint:predicted+low[DMZ,LAN,Admin]` | 10.953 | 0.260 | 8.424 | 0.819 |
| `joint:predicted+low[DMZ,User,Admin]` | 10.805 | 0.258 | 8.250 | 0.795 |
| `joint:predicted+low[LAN,User,Admin]` | 10.976 | 0.259 | 8.557 | 0.805 |
| `joint:predicted+low[DMZ,LAN,User,Admin]` | 11.069 | 0.260 | 8.512 | 0.841 |
| `joint:predicted_burn+low[]` | 10.289 | 0.241 | 7.937 | 0.584 |
| `joint:predicted_burn+low[DMZ]` | 10.526 | 0.249 | 8.066 | 0.614 |
| `joint:predicted_burn+low[LAN]` | 10.626 | 0.244 | 8.249 | 0.639 |
| `joint:predicted_burn+low[User]` | 10.509 | 0.247 | 8.078 | 0.617 |
| `joint:predicted_burn+low[Admin]` | 10.289 | 0.241 | 7.937 | 0.681 |
| `joint:predicted_burn+low[DMZ,LAN]` | 10.851 | 0.251 | 8.363 | 0.670 |
| `joint:predicted_burn+low[DMZ,User]` | 10.744 | 0.255 | 8.208 | 0.646 |
| `joint:predicted_burn+low[DMZ,Admin]` | 10.526 | 0.249 | 8.066 | 0.709 |
| `joint:predicted_burn+low[LAN,User]` | 10.843 | 0.250 | 8.389 | 0.671 |
| `joint:predicted_burn+low[LAN,Admin]` | 10.626 | 0.244 | 8.249 | 0.733 |
| `joint:predicted_burn+low[User,Admin]` | 10.509 | 0.247 | 8.078 | 0.712 |
| `joint:predicted_burn+low[DMZ,LAN,User]` | 11.067 | 0.258 | 8.504 | 0.701 |
| `joint:predicted_burn+low[DMZ,LAN,Admin]` | 10.851 | 0.251 | 8.363 | 0.763 |
| `joint:predicted_burn+low[DMZ,User,Admin]` | 10.744 | 0.255 | 8.208 | 0.740 |
| `joint:predicted_burn+low[LAN,User,Admin]` | 10.843 | 0.250 | 8.389 | 0.763 |
| `joint:predicted_burn+low[DMZ,LAN,User,Admin]` | 11.067 | 0.258 | 8.504 | 0.792 |

## Seeds 15-19

| Rule | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| `joint:predicted+low[]` | 10.746 | 0.256 | 8.214 | 0.631 |
| `joint:predicted+low[DMZ]` | 10.847 | 0.256 | 8.189 | 0.668 |
| `joint:predicted+low[LAN]` | 11.007 | 0.258 | 8.487 | 0.680 |
| `joint:predicted+low[User]` | 10.783 | 0.252 | 8.284 | 0.659 |
| `joint:predicted+low[Admin]` | 10.746 | 0.256 | 8.214 | 0.724 |
| `joint:predicted+low[DMZ,LAN]` | 11.098 | 0.258 | 8.452 | 0.717 |
| `joint:predicted+low[DMZ,User]` | 10.884 | 0.252 | 8.259 | 0.696 |
| `joint:predicted+low[DMZ,Admin]` | 10.847 | 0.256 | 8.189 | 0.761 |
| `joint:predicted+low[LAN,User]` | 11.044 | 0.254 | 8.558 | 0.708 |
| `joint:predicted+low[LAN,Admin]` | 11.007 | 0.258 | 8.487 | 0.772 |
| `joint:predicted+low[User,Admin]` | 10.783 | 0.252 | 8.284 | 0.752 |
| `joint:predicted+low[DMZ,LAN,User]` | 11.136 | 0.254 | 8.523 | 0.744 |
| `joint:predicted+low[DMZ,LAN,Admin]` | 11.098 | 0.258 | 8.452 | 0.808 |
| `joint:predicted+low[DMZ,User,Admin]` | 10.884 | 0.252 | 8.259 | 0.788 |
| `joint:predicted+low[LAN,User,Admin]` | 11.044 | 0.254 | 8.558 | 0.799 |
| `joint:predicted+low[DMZ,LAN,User,Admin]` | 11.136 | 0.254 | 8.523 | 0.834 |
| `joint:predicted_burn+low[]` | 10.477 | 0.237 | 7.975 | 0.580 |
| `joint:predicted_burn+low[DMZ]` | 10.682 | 0.243 | 8.090 | 0.613 |
| `joint:predicted_burn+low[LAN]` | 10.805 | 0.240 | 8.287 | 0.635 |
| `joint:predicted_burn+low[User]` | 10.624 | 0.244 | 8.105 | 0.613 |
| `joint:predicted_burn+low[Admin]` | 10.477 | 0.237 | 7.975 | 0.676 |
| `joint:predicted_burn+low[DMZ,LAN]` | 10.998 | 0.246 | 8.390 | 0.668 |
| `joint:predicted_burn+low[DMZ,User]` | 10.831 | 0.250 | 8.221 | 0.645 |
| `joint:predicted_burn+low[DMZ,Admin]` | 10.682 | 0.243 | 8.090 | 0.707 |
| `joint:predicted_burn+low[LAN,User]` | 10.949 | 0.247 | 8.415 | 0.666 |
| `joint:predicted_burn+low[LAN,Admin]` | 10.805 | 0.240 | 8.287 | 0.727 |
| `joint:predicted_burn+low[User,Admin]` | 10.624 | 0.244 | 8.105 | 0.707 |
| `joint:predicted_burn+low[DMZ,LAN,User]` | 11.143 | 0.252 | 8.518 | 0.698 |
| `joint:predicted_burn+low[DMZ,LAN,Admin]` | 10.998 | 0.246 | 8.390 | 0.759 |
| `joint:predicted_burn+low[DMZ,User,Admin]` | 10.831 | 0.250 | 8.221 | 0.738 |
| `joint:predicted_burn+low[LAN,User,Admin]` | 10.949 | 0.247 | 8.415 | 0.757 |
| `joint:predicted_burn+low[DMZ,LAN,User,Admin]` | 11.143 | 0.252 | 8.518 | 0.788 |

## Seeds 10-19

| Rule | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| `joint:predicted+low[]` | 10.666 | 0.257 | 8.205 | 0.636 |
| `joint:predicted+low[DMZ]` | 10.768 | 0.258 | 8.175 | 0.673 |
| `joint:predicted+low[LAN]` | 10.934 | 0.259 | 8.478 | 0.685 |
| `joint:predicted+low[User]` | 10.742 | 0.255 | 8.284 | 0.662 |
| `joint:predicted+low[Admin]` | 10.666 | 0.257 | 8.205 | 0.730 |
| `joint:predicted+low[DMZ,LAN]` | 11.026 | 0.259 | 8.438 | 0.722 |
| `joint:predicted+low[DMZ,User]` | 10.845 | 0.255 | 8.255 | 0.699 |
| `joint:predicted+low[DMZ,Admin]` | 10.768 | 0.258 | 8.175 | 0.767 |
| `joint:predicted+low[LAN,User]` | 11.010 | 0.256 | 8.557 | 0.711 |
| `joint:predicted+low[LAN,Admin]` | 10.934 | 0.259 | 8.478 | 0.777 |
| `joint:predicted+low[User,Admin]` | 10.742 | 0.255 | 8.284 | 0.756 |
| `joint:predicted+low[DMZ,LAN,User]` | 11.103 | 0.257 | 8.517 | 0.747 |
| `joint:predicted+low[DMZ,LAN,Admin]` | 11.026 | 0.259 | 8.438 | 0.813 |
| `joint:predicted+low[DMZ,User,Admin]` | 10.845 | 0.255 | 8.255 | 0.792 |
| `joint:predicted+low[LAN,User,Admin]` | 11.010 | 0.256 | 8.557 | 0.802 |
| `joint:predicted+low[DMZ,LAN,User,Admin]` | 11.103 | 0.257 | 8.517 | 0.837 |
| `joint:predicted_burn+low[]` | 10.383 | 0.239 | 7.956 | 0.582 |
| `joint:predicted_burn+low[DMZ]` | 10.604 | 0.246 | 8.078 | 0.614 |
| `joint:predicted_burn+low[LAN]` | 10.716 | 0.242 | 8.268 | 0.637 |
| `joint:predicted_burn+low[User]` | 10.566 | 0.246 | 8.091 | 0.615 |
| `joint:predicted_burn+low[Admin]` | 10.383 | 0.239 | 7.956 | 0.678 |
| `joint:predicted_burn+low[DMZ,LAN]` | 10.925 | 0.248 | 8.377 | 0.669 |
| `joint:predicted_burn+low[DMZ,User]` | 10.788 | 0.253 | 8.215 | 0.646 |
| `joint:predicted_burn+low[DMZ,Admin]` | 10.604 | 0.246 | 8.078 | 0.708 |
| `joint:predicted_burn+low[LAN,User]` | 10.896 | 0.248 | 8.402 | 0.668 |
| `joint:predicted_burn+low[LAN,Admin]` | 10.716 | 0.242 | 8.268 | 0.730 |
| `joint:predicted_burn+low[User,Admin]` | 10.566 | 0.246 | 8.091 | 0.709 |
| `joint:predicted_burn+low[DMZ,LAN,User]` | 11.105 | 0.255 | 8.511 | 0.699 |
| `joint:predicted_burn+low[DMZ,LAN,Admin]` | 10.925 | 0.248 | 8.377 | 0.761 |
| `joint:predicted_burn+low[DMZ,User,Admin]` | 10.788 | 0.253 | 8.215 | 0.739 |
| `joint:predicted_burn+low[LAN,User,Admin]` | 10.896 | 0.248 | 8.402 | 0.760 |
| `joint:predicted_burn+low[DMZ,LAN,User,Admin]` | 11.105 | 0.255 | 8.511 | 0.790 |

Comparator (a), the study owner's decision of 2026-12-28: `joint:predicted_burn+low[DMZ,LAN,User]` (the highest E1 level ties joint:predicted_burn+low exactly; same P1 and depth, the lowest cost per engaged among the tied rules).

Problems: none
