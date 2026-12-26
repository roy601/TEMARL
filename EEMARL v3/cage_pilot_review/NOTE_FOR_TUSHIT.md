# cage_pilot (57ca9f74b): matched rule check আর পরের ধাপ

Tushit, তোমার reply পড়েছি। এখানে আছে আমি কোন সংশোধনগুলো মেনে নিচ্ছি, matched check-এর ফল, আর আমার প্রস্তাব।
সব সংখ্যা **development data**-র: MF1/MF4-এর select attack, নতুন draw। কোনো held-out attack নেই।
`cage_pilot/` folder-এ আমি কিছু বদলাইনি। এই note আর script-গুলো আলাদা folder `EEMARL v3/cage_pilot_review/`-এ।

## 1. যেগুলো মেনে নিচ্ছি

- **Pilot-টা ব্যবহারযোগ্য।** এটাকে failed exploratory pilot হিসেবে রিপোর্ট করা যায়। "Thesis-এ ব্যবহার করা যাবে না" বলাটা বেশি কড়া ছিল। তবে algorithm, credit বা message নিয়ে কোনো দাবি করা যাবে না।
- **P1 "noise" নয়, তবে পার্থক্যটা আলাদা করা যায় না।** উদাহরণ MF4 s10 MAPPO: প্রায় 360টা eligible stream-এর মধ্যে update 0-তে 3টা বনাম শেষ update-এ 1টা protected (Fisher p = 0.62)।
- **Update 0 control হিসেবে রাখা ঠিক আছে।** সমস্যা হলো এটা selected result-এর সাথে মিশে গেছে, অথচ কোথাও বলা নেই।
- **Message নিয়ে বলা যায় শুধু এটুকু:** selected policy-গুলোতে মাপা কোনো উপকার পাওয়া যায়নি। এর বেশিরভাগ policy training-ছাড়া। শুধু message cost বাড়ানো সমাধান নয়।
- **P1 অসম্ভব নয়, floor-এ আটকে আছে।** পরীক্ষিত সব deployable policy প্রায় 0 পায়, privileged reference পায় 0.08–0.23।
- **লম্বা training-এর আগে diagnostic দরকার।**
- **তোমার ধরা ভুলটা ঠিক।** `rule_audit.py` শুধু seed 10-এর bundle-এ চলে (`CFG['seeds'][0]`)। আমার আগের তুলনাতেও তাই seed মেলেনি।

## 2. Matched check: প্রতিটা learner seed-এর নিজের bundle-এ rule

- **Bundle:** `evaluation_bundles(fold, seed, 120)`। Learning curve-এর প্রতিটা বিন্দু এই bundle-গুলোতেই মাপা হয়েছিল (`learning.train_cell`)।
- **Encoder ছাড়া চালানো যায়:** Rule-গুলো local observation-এর encoder অংশ পড়ে না, আর simulator-ও এর উপর নির্ভর করে না। তাই history-র জায়গায় শূন্য দিলেও একই row আসে।
- **Reproduction check:** Seed 10-এর fixed_low, local আর messages তোমার `RULE_AUDIT.json`-এর সাথে হুবহু মেলে।
- **বাড়তি reference:**
  - `ordinary`
  - `local_no_lure`: local rule, তবে lure-এর জায়গায় low_network।
  - `joint_local`: একজন coordinator, শূন্য delay, একই local তথ্য।
  - `joint_privileged`: চলতি command দেখে। এটা deployable নয়, আর bound-ও নয়।

E1 (learner = শেষ update, update 128; একই bundle):

| Fold | Seed | fixed_low | local | local_no_lure | messages | joint_local | joint_privileged | MAPPO | MAPPO_CF | IPPO | IPPO_CF |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MF1 | 10 | 3.23 | 3.50 | 3.92 | 3.51 | 4.23 | 7.65 | 2.37 | 2.18 | 3.07 | 2.40 |
| MF1 | 11 | 3.26 | 3.64 | 4.46 | 4.12 | 4.60 | 7.89 | 2.23 | 2.04 | 2.17 | 2.85 |
| MF1 | 12 | 3.46 | 3.76 | 4.53 | 4.12 | 4.80 | 8.12 | 2.80 | 1.87 | 3.23 | 3.14 |
| MF4 | 10 | 4.06 | 4.90 | 6.10 | 5.43 | 6.18 | 10.58 | 4.58 | 3.93 | 3.90 | 3.57 |
| MF4 | 11 | 3.79 | 4.88 | 5.83 | 5.23 | 5.87 | 9.05 | 3.83 | 2.82 | 2.95 | 3.48 |
| MF4 | 12 | 3.81 | 4.89 | 5.81 | 5.34 | 5.98 | 9.60 | 3.05 | 2.62 | 2.99 | 3.22 |

(IPPO = independent_IPPO, IPPO_CF = independent_IPPO_CF)

- **Local rule-এর সাথে:**
  - শেষ policy 24টা cell-এর **24টাতেই** নিচে (−0.31 থেকে −2.26 E1)।
  - 9টা checkpoint-এর সেরাটা নিলেও (optimistic) 24টাতেই নিচে।
- **fixed_low-এর সাথে:** শেষ policy 22টা cell-এ নিচে। ব্যতিক্রম শুধু MF4-এর s10 আর s11-এ MAPPO (+0.53, +0.03)।
- **Ladder (প্রতিটা seed-এ):**
  - local_no_lure − local হলো +0.4 থেকে +1.2, মানে এই world-এ lure ক্ষতি করে।
  - messages সবসময় local_no_lure-এর নিচে।
  - **Local তথ্য দিয়ে coordination-এর মূল্য** (joint_local − local_no_lure): মাত্র **+0.05 থেকে +0.30**।
  - **তথ্যের ঘাটতি** (joint_privileged − joint_local): **+3.2 থেকে +4.4**।
- **P1:**
  - deployable rule-এ 0–0.008।
  - joint_privileged-এ 0.08–0.23।

## 3. প্রস্তাব (তোমার পরিকল্পনার সাথে একমত, সাথে কয়েকটা যোগ)

1. **SUMMARY-তে প্রতিটা cell-এর তিনটা row দাও:** initial (update 0), final (update 128), আর declared rule-এ selected। সাথে লেখো কোন update বাছাই হয়েছে (24টার মধ্যে 19টা cell-এ update 0)। পুরোনো ফল বদলাবে না।
2. **প্রতিটা seed-এর bundle-এ rule চালাও।** হয় `rule_audit.py`-কে সব seed-এ loop করাও, নয় এখানকার `cage_matched.py` দিয়ে মিলিয়ে নাও।
3. **নতুন selection rule আলাদা development experiment হিসেবে চালাও।** যেমন: E1 আগে। P1 তখনই বাছাইয়ে ঢুকবে, যখন পার্থক্য সম্ভাবনার বাইরে (ধরো binomial বা Fisher p < 0.05, অথবা ন্যূনতম কয়েকটা ঘটনা)।
4. **অল্প training দিয়ে diagnostic চালাও।** Training চলাকালে action usage দেখো:
   - prepare কতবার হয়;
   - ready থাকলে high দেয় কিনা;
   - ready linked partner থাকলে lure করে কিনা;
   - কয়টা handoff reserve হয়।

   এগুলো joint_local-এর usage-এর পাশে রাখো, আর reward-কে ভাগ ভাগ করে দেখো।
5. **Go/no-go:**
   - আগে learned policy-কে অন্তত local_no_lure-এ পৌঁছাতে হবে। এটাই সবচেয়ে ভালো single-agent local rule।
   - এর উপরে coordination-এর জায়গা মাত্র +0.05–0.30 E1। তাই এই world-এ MAPPO বনাম IPPO-র পার্থক্য দেখানোর জায়গা খুব কম।
   - Coordination-এর result চাইলে world-টা এমন হতে হবে যাতে joint_local − local_no_lure বড় হয়। এটা training-এর আগেই ladder দিয়ে মেপে নিতে হবে।

## 4. ফাইল

| ফাইল | কী |
|---|---|
| `cage_audit_local.py` | তোমার rule audit-এর reproduction, সাথে reference rule (`ordinary`, `local_no_lure`, `joint_local`, `joint_privileged`) |
| `cage_matched.py` | একটা (fold, seed)-এর select bundle-এ সব rule চালায় |
| `matched/<fold>_s<seed>.json` | উপরের টেবিলের rule-এর সংখ্যা (`learning.aggregate`-এর format) |

চালানোর নিয়ম (এই folder থেকে, output folder আগে থেকে থাকতে হবে, CPU-তে প্রতিটায় ~7 s):

```
python cage_matched.py ../cage_pilot matched MF1 10
```

Learner-এর সংখ্যাগুলো এসেছে `cage_pilot/results/summary.json`-এর `curve` থেকে (প্রথম বিন্দু = update 0, শেষ বিন্দু = update 128)।
