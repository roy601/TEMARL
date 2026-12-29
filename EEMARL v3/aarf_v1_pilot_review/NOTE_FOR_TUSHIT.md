# aarf_v1_pilot v0.2 (2478273ab): review আর v0.3-এর (BC warm start) শর্ত

Tushit, তোমার role-network v0.2-র ফল পড়েছি আর saved file থেকে যাচাই করেছি। এই note-এ আছে:
- কী কী মিলেছে;
- reward নিয়ে একটা নতুন হিসাব;
- তিনটা জায়গা, যেগুলো আরও নির্দিষ্ট করা দরকার;
- পরের ধাপের (protocol থেকে BC warm start) শর্ত।

**সংক্ষেপে:** Reward ঠিক আছে, সমস্যাটা খোঁজায় (exploration)। পরের সঠিক পরীক্ষা হলো protocol থেকে BC warm start, পাঁচটা শর্তসহ (section 4)।

- সব সংখ্যা **development data**-র: S2/S3, আগে ব্যবহার হওয়া validation attack, নতুন report draw। কোনো held-out attack নেই।
- `aarf_v1_pilot/` folder-এ আমি কিছু বদলাইনি। এই note আর script আলাদা folder `EEMARL v3/aarf_v1_pilot_review/`-এ রাখা।
- সব সংখ্যা আবার বের করা যায়। লাগে শুধু standard library, সময় কয়েক সেকেন্ড:
  `cd "EEMARL v3/aarf_v1_pilot_review"; python aarf_review_numbers.py --out review_numbers.json`
  - আমার চালানো output: [review_numbers.txt](review_numbers.txt)।
  - Cell ধরে ধরে সব সংখ্যা: [review_numbers.json](review_numbers.json)।

## 1. যা যাচাই করে ঠিক পেয়েছি

- ২৪টা cell-এই full replay PASS (`VERIFY.json`)। S2 আর S3 দুটোতেই gate PASS (`AUDIT.md`)।
- Script saved row থেকে `SUMMARY.md`-এর ২১টা "overall" line হুবহু আবার বানায়, ৪ দশমিক পর্যন্ত। হিসাবের পদ্ধতি [run_role.py:167-179](../aarf_v1_pilot/run_role.py#L167-L179)-এর মতোই: আগে প্রতিটা cell-এর aggregate, তারপর cell-গুলোর গড়।
- প্রতি cell-এ ৩৬টা report bundle। Learner আর matched rule একই bundle-এ চলেছে, script সেটা bundle ধরে ধরে মিলিয়ে দেখে।
- Learner-দের ৮৬৪টা report bundle-এর একটাতেও handoff বা collection হয়নি। Initial, selected আর final তিনটাতেই ০/৮৬৪।

## 2. নতুন হিসাব: training reward কাকে পুরস্কার দেয়

প্রতিটা row-এর `trace_steps`-এ training-এর আসল team reward রাখা আছে, goal-loss penalty (−5) সহ। একটা bundle-এর সব tick-এর reward যোগ করলে পাওয়া যায় সেই episode-এর return। নিচের সংখ্যাগুলো report bundle-এ, ৬টা cell-এর গড়:

| Policy | Return | E1 | P1 | Cost/engaged |
|---|---:|---:|---:|---:|
| protocol | **+13.08** | 12.11 | 0.558 | 0.762 |
| v1_MAPPO_CF (selected) | +0.27 | 4.00 | 0.100 | 0.334 |
| v1_MAPPO (selected) | −0.37 | 3.84 | 0.090 | 0.295 |
| v1_IPPO (selected) | −1.19 | 3.71 | 0.072 | 0.301 |
| v1_IPPO_CF (selected) | −7.12 | 3.22 | 0.030 | 1.151 |
| idle_fixed_1 | −5.48 | 2.29 | 0.000 | 0.501 |
| idle_local_greedy | −6.36 | 5.56 | 0.079 | 1.027 |
| fixed_1 | −10.97 | 2.33 | 0.000 | 1.675 |
| no_handoffs | −13.21 | 3.24 | 0.097 | 2.210 |
| local_greedy | −13.26 | 5.46 | 0.079 | 1.635 |
| initial policy (সব arm-এর একই) | −14.19 | 3.02 | 0.088 | 2.233 |

আরও কয়েকটা সংখ্যা:
- **Final checkpoint-এর return:** MAPPO_CF +1.69, MAPPO +0.69, IPPO −0.48, IPPO_CF −7.58।
- **Cell ধরে তুলনা (একই bundle):**
  - ২৪টা cell-এর সবকটাতেই selected learner protocol-এর নিচে। সবচেয়ে কাছের cell-এও ব্যবধান −1.92।
  - MAPPO, MAPPO_CF আর IPPO ৬টা cell-এর সবকটাতেই সেই cell-এর সেরা uncoordinated rule-এর উপরে। IPPO_CF মাত্র ১টা cell-এ।
- **Audit bundle-এও (অন্য draw) ক্রম একই।** Protocol +17.45, আর সেরা uncoordinated rule `idle_fixed_1` −3.54।

এর মানে:
- **Reward নিজেই coordination-কে পুরস্কার দেয়।** Protocol +13, আর handoff ছাড়া সেরা rule −5.5। তাই সমস্যা reward-এ না।
- **Learner-রা reward ঠিকই বাড়িয়েছে**, −14 থেকে প্রায় ০-তে। এটা মূলত খরচ কমিয়ে: cost/engaged 2.23 থেকে নেমে ~0.3। সব uncoordinated rule-কে তারা হারিয়েছে, কিন্তু coordinated chain-এ পৌঁছায়নি, যেটা আরও প্রায় 13 উপরে। মানে তারা একটা সস্তা local optimum-এ আটকে আছে।
- **Training-এ chain প্রায় দেখাই যায়নি।**
  - প্রতি cell-এ ২,০৯৭,১৫২টা সিদ্ধান্তের মধ্যে handoff হয়েছে মাত্র ১৩–৫৩টা।
  - High response (2 আর 5)-এর ভাগ update 1–5-এ ছিল ১৯.৯–৩৪.৯%, শেষ ২০ update-এ নেমে ০.০০০–০.১৬০%।
  - কারণটা সহজ: high response-এর খরচ সাথে সাথে লাগে, কিন্তু লাভ আসে পরে, তাও অন্য agent সাহায্য করলে তবেই।
- তাই সবচেয়ে সম্ভাব্য বাধা **exploration collapse**। তোমার report ঠিকই বলেছে যে এটা আলাদা করে প্রমাণ হয়নি। নিচের BC পরীক্ষাটাই এটা সরাসরি যাচাই করবে।

## 3. যেগুলো আরও নির্দিষ্ট করা দরকার

1. **"Coordination উপকারী" কথাটা সব metric-এ খাটে না।**
   - E1, P1 আর depth-এ খাটে।
   - Cost/engaged-এ খাটে না: protocol (0.762) হারে `idle_fixed_1` (0.501) আর learner-দের (~0.3) কাছে।
   - Idle rule-গুলো gate reference না (`config.json`-এর `gate_reference`)। তাই gate PASS হলেও কথাটা কোথাও লেখা নেই। SUMMARY বা AUDIT-এ লিখে দিলে reviewer ধরার আগেই সেটা রেকর্ডে থাকবে।
2. **v0.2-তে MAPPO বনাম IPPO তুলনার কোনো মানে নেই।**
   - সব arm একই no-handoff optimum-এ আটকে আছে, আর seed মাত্র ৩টা।
   - S3-এ MAPPO − IPPO তিনটা seed-এই positive (E1 +0.07 থেকে +0.67)। কিন্তু handoff শূন্য, তাই এই পার্থক্য coordination থেকে আসেনি।
3. **IPPO_CF অস্বাভাবিক: এটা প্রায় সবসময় service চালু রাখে।**
   - শেষ ২০ update-এ এর proposal-এর মাত্র 13.2% response 0। বাকি তিন arm-এ এই ভাগ 69.8–81.1%।
   - IPPO_CF-এর বাকি proposal: response 1-এ 55.1%, lure-এ (3 আর 4) 31.6%।
   - এজন্যই এর খরচ ~6.6/bundle আর cost/engaged 1.15, যেটা uncoordinated fixed rule-গুলোর কাছাকাছি।
   - **প্রথম সন্দেহ:** IPPO_CF আর MAPPO_CF-এর মধ্যে পার্থক্য শুধু critic-এ। আর IPPO-ও (একই local critic, তবে GAE) এমন করে না। তাই সন্দেহটা CF signal-এর value অংশে, `γ((1−done)V(next) − (1−done_cf)V(next_cf))`, যখন V হলো local critic।
   - **দেখার উপায়:** কয়েকটা update-এ দুই arm-এর CF signal-এর দুই অংশ আলাদা করে log করা: `r − r_cf` আর value অংশ। প্রতিটা response ধরে আলাদা করে।
   - কারণ না জানা পর্যন্ত IPPO_CF-কে comparator হিসেবে ব্যবহার না করাই ভালো।

## 4. পরের ধাপ: protocol থেকে BC warm start (GO, শর্তসহ)

Learner-দের নিজেদের reward-এই protocol প্রায় 13 এগিয়ে। তাই এখন প্রশ্নটা খোঁজা নিয়ে: coordinated জায়গা থেকে শুরু করলে RL কি সেটা ধরে রাখে, আর আরও উন্নত করে? শর্তগুলো v3 Stage 4-এর অভিজ্ঞতা থেকে নেওয়া ([v3_stage4.py:67-84](../v3_stage4.py#L67-L84), docstring-এর "Warm start" আর "Selection")।

1. **আগে sufficiency আর BC gate।**
   - Protocol শুধু agent-এর নিজের row পড়ে ([audit.py:35-46](../aarf_v1_pilot/audit.py#L35-L46))। Actor-ও ঠিক সেই একই `e.local()` পায় ([learning.py:61](../aarf_v1_pilot/learning.py#L61))। তাই sufficiency code-এর গঠন থেকেই পূরণ হয়।
   - তবু একটা test রাখো: saved actor tensor থেকে আবার হিসাব করা protocol action যেন BC label-এর সমান হয়। পরে কখনো input বদলালে এই test সেটা ধরবে।
   - BC চলবে শুধু train run-এর state-এ। Selection বা report draw-এ কখনো না।
   - Gate: প্রতিটা fold/seed-এর selection bundle-এ greedy BC policy-কে protocol-এর ২%-এর মধ্যে থাকতে হবে, E1, P1, depth আর cost/engaged চারটাতেই। না পারলে training বাদ, কারণ তখন পরীক্ষাটা কিছুই মাপবে না।
2. **Warm-start scale, KL anchor আর critic warm-up।**
   - **Warm-start scale:**
     - BC-র logit প্রায় deterministic হয়। v3-এ logit margin-এর median ছিল 29। তাই PPO অন্য কোনো action sample-ই করবে না।
     - সমাধান: শেষ layer-কে একটা power of two দিয়ে গুণ করা। তাতে greedy action বদলায় না।
     - v3-এ 0.25-এ rollout-এর মাত্র 1.4% সিদ্ধান্ত rule থেকে আলাদা ছিল, আর greedy policy প্রায় নড়েনি। 0.125-এ শুরুতে 12% আলাদা ছিল। আমরা 0.125 রেখেছি।
   - **KL anchor:**
     - Start policy-র দিকে KL anchor, KL(start ‖ policy)। Coefficient 1.0 থেকে শুরু হয়ে linearly 0-তে নামে।
     - v3-এ শেখা শুরু হয়েছিল anchor 0 হওয়ার পরেই। তাই পরের version-গুলোতে আমরা anchor budget-এর ¼-এ বা তারও আগে ছেড়ে দিয়েছি।
   - **Critic warm-up:** প্রথম কয়েকটা update-এ শুধু critic শেখে, actor frozen থাকে (v3-এ 10টা update)। নাহলে নতুন critic-এর noisy advantage cloned protocol ভেঙে দেবে।
   - **Entropy আর learning rate:**
     - v1-এর constant entropy 0.01 ঠিক আছে।
     - এখানে learning rate constant 5e-4, আর v3-এ এটা linearly 0-তে নামে। যেটাই রাখো, লিখে রেখো।
3. **Start-কে selection candidate রাখো, আর protocol-কে comparator।**
   - এখন update 0 বাছাই করা যায় না: README-এর "Checkpoint selection" আর [learning.py:298](../aarf_v1_pilot/learning.py#L298)।
   - BC version-এ start (মানে BC clone) candidate হোক, v3-এর মতো guard দিয়ে:
     - P1 ≥ start-এর P1 − 0.02;
     - cost/engaged ≤ start-এর cost/engaged।
   - Initial, final আর selected আগের মতোই আলাদা রিপোর্ট হবে।
   - Learner-কে protocol-এর চেয়ে gate-এর মতোই minimum পরিমাণে ভালো হতে হবে: E1 +0.5, P1 +0.03, depth +0.5, cost/engaged −5%। না হলে contribution হাতে-লেখা rule-এর, RL-এর না।
4. **প্রত্যাশা আগে থেকে লিখে রাখো।**
   - **সবচেয়ে সম্ভাব্য লাভ খরচে।** Protocol-এর খরচ 18.4/bundle আর cost/engaged 0.76, যেখানে `idle_fixed_1`-এর cost/engaged 0.50।
   - **একই start থেকে MAPPO = IPPO হওয়ার সম্ভাবনা বেশি।** v3-এ central critic E1 আর P1-এ কিছু যোগ করেনি, শুধু খরচ একটু কমিয়েছে।
   - **তবে এই world-টা আলাদা।**
     - এখানে coordination-এর মূল্য সত্যিই বড়: protocol-এর E1 12.11, আর `no_handoffs`-এর 3.24।
     - Central critic chain-এর অবস্থাও দেখে: stage, trap কতক্ষণ বাকি, request-এর মেয়াদ ([world.py:119-140](../aarf_v1_pilot/world.py#L119-L140))।
     - তাই আমার ধারণা, MAPPO-র কোনো প্রভাব কোথাও থাকলে সেটা এখানেই থাকার কথা।
   - **PPO protocol ভেঙেও দিতে পারে।** CasinoLimit v1.1-এ PPO cloned rule-কে খারাপ করেছিল। সেটা হলে সেটাও একটা finding, রিপোর্ট করো।
5. **লেবেল ঠিক রাখো।** এটা exploratory:
   - S2/S3, ৩টা seed, আগে ব্যবহার হওয়া validation attack;
   - synthetic 29-node topology আর "full-image decoy" ধারণা;
   - IPPO এখানে parameter-shared, local critic সহ।

## 5. ছোট বাড়তি

- **E1/P1-এ protocol-এর উপরে আর কত জায়গা আছে, কেউ মাপেনি।**
  - Training-এর আগে একটা privileged protocol চালালে বোঝা যাবে। এটা পরের command বা goal দেখবে, তাই deployable না, শুধু headroom মাপার জন্য।
  - এতে জানা যাবে E1/P1-এ protocol-কে হারানো আদৌ সম্ভব কিনা। সম্ভব না হলে বাস্তব লক্ষ্য শুধু খরচ।
- **GPU:** v0.2 CUDA-তে চলেছে, আর একই PC-তে replay হুবহু মিলেছে। দুই PC-তে ফল মিলবে কিনা, সেটা পরীক্ষা হয়নি।

## Files

| File | কী আছে |
|---|---|
| `aarf_review_numbers.py` | উপরের সব সংখ্যা `aarf_v1_pilot/results_v0_2` থেকে আবার বের করে। শুধু পড়ে, কিছু লেখে না (`--out` না দিলে)। `SUMMARY.md`-এর সাথে না মিললে থেমে যায়। |
| `review_numbers.txt` | Script-এর output। |
| `review_numbers.json` | সব সংখ্যা, cell ধরে ধরে। |
