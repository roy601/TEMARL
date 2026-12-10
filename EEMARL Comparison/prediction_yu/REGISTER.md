# Adaptation register: adapted Yu et al. 2022 (attention seq2seq), version 1.0

**Paper.** T. Yu, Y. Xin, H. Zhu, Q. Tang, Y. Chen, "Network Penetration Intrusion Prediction Based on Attention
Seq2seq Model", *Security and Communication Networks* 2022, article 6012232, doi 10.1155/2022/6012232 (CC BY).
- Our reproduction attempt (`reproductions/yu2022_seq2seq/`) found the paper **not reproducible as published**:
  - no code was released;
  - 3,600 of the 4,400 sequences are unreleased;
  - the training settings are unstated.
- This is therefore an **adapted baseline**: the paper's prediction method, rebuilt for EEMARL's next-step task on
  CAM-LDS. It is not a reproduction of the paper's numbers.

**Code:** `prediction_yu/yu.py`. **Tests:** `tests/test_yu.py`. **Scored by:** `prediction_kuwano/kuwano_eemarl.py`
(Family Y, protocol 1.3).

## Components

| Component | Paper | Adapted Yu | Status |
|---|---|---|---|
| Model | seq2seq encoder-decoder (Sec. 3.1, Eq. 1) | same | kept |
| Unit | LSTM, GRU, simple RNN (Tables 4-5); LSTM best | all three; LSTM primary, GRU and RNN descriptive | kept |
| Hidden units | 64 (Sec. 4.1) | 64 | kept |
| Attention | score(s_{i-1}, h_j), softmax weights, context (Eq. 2); tanh(Wc [c; s]) (Eq. 3) | same equations; the score function is not given, so we use **additive** (Bahdanau), the form of the TensorFlow 2.x seq2seq tutorial whose output layer matches Eq. 3 | kept / assumed |
| Output | dense softmax (Eq. 4) | dense softmax over the 81 parent techniques | kept |
| Decoder input | start flag; output length 1 = next step (Sec. 4.1) | learned start flag; output length 1; decoder starts from the encoder state | kept |
| Input | one technique token per time step, 5-7 input steps | a step is a **set** of techniques (up to 13): its embedding is the sum of its techniques' embeddings; the window is EEMARL's 16 past steps, left-padded and masked | changed (EEMARL's task) |
| Training target | one technique (categorical cross-entropy) | cross-entropy against the uniform distribution over the step's technique set | changed (multi-label) |
| Decoding | arg-max (accuracy per step) | the arg-max technique **plus** every technique with probability at or above a threshold. The threshold is chosen on validation micro-F1 from (0.02, 0.05, 0.1, 0.2, 0.3, 0.5), ties to the smallest; 0.5 means arg-max only | changed (multi-label), declared |
| Embedding size | not reported | 64 (= hidden units) | assumed |
| Dropout | "adjusted", value not reported | 0.1 on the step embeddings (EEMARL's DROPOUT) | from EEMARL |
| Optimiser, learning rate, batch, epochs | not reported | AdamW 5e-4, weight decay 0.01, batch 32 (ordinary sampler), gradient clip 1.0 | from EEMARL (protocol 1.2) |
| Stopping | "adjust epoch ... to avoid overfitting" | validation cross-entropy every 64 updates; keep the lowest; stop after 16 checks without an improvement > 1e-4; cap 18,304 updates (the recurrent cap) | from EEMARL (protocol 1.2) |
| Data split | random 0.8 / 0.2 by window | EEMARL's 32 frozen folds; training and validation runs exactly as EEMARL's encoders | from EEMARL |
| Seeds | not reported | 0-9 per fold and unit | from EEMARL |

## Information boundary

- The model sees the previous 16 steps of the run, which is the same input as EEMARL's encoders.
- Test targets are never loaded: `fold_data` returns test inputs only.
- The test probabilities are written once to `sealed_test_probs.npy`, with their SHA-256 in `record.json`. They are
  read only by protocol 1.3's one-time opening.

## Saved per cell (`results/yu2022/<unit>/<fold>/s<seed>/`)

- `record.json` holds:
  - the identity (code SHA, fold data and seed);
  - the validation curve, best update and stop;
  - the threshold and validation metrics;
  - the sealed SHA and the checkpoint SHA.
- `sealed_test_probs.npy` is committed.
- `model.pt` stays local (`.gitignore`). Before sealing, it is reloaded and must reproduce its validation loss.

## Pilot (fold `1_autostart_localaccount`, seed 0, one CPU thread; validation only)

| Unit | Seconds | Updates (best) | Threshold | Validation micro-F1 |
|---|---|---|---|---|
| LSTM | 85 | 11,840 (10,816) | 0.05 | 0.903 |
| GRU | 43 | 6,464 (5,440) | 0.05 | 0.903 |
| RNN | 27 | 6,208 (5,184) | 0.05 | 0.894 |

- These are validation numbers on one validation run, with the threshold chosen on the same windows. They are a
  pipeline check, not a result.
- Rerunning a cell gives byte-identical sealed outputs (tested).
