# Model Card: Distress Text Classification Benchmarks

## 1. Model Details

- **Model Identifier:** M2-LogisticRegression-CharNgram (Preferred Classical Candidate)
- **Model Architecture:** Feature union of Word TF-IDF (1–2 n-grams) and Character TF-IDF (3–5 n-grams) with L2-regularized Logistic Regression (`class_weight='balanced'`).
- **Baseline Models:**
  - M0: Majority-class baseline (reference floor)
  - M1: Word TF-IDF (1–2 n-grams) + Logistic Regression
  - M3: Compact Transformer / DistilBERT fine-tuning adapter
- **Release Version:** v1.0.0 (Research Prototype)

## 2. Intended Use & Boundaries

- **Intended Use:** Offline research evaluation of cross-dataset generalization across independently packaged text classification benchmarks.
- **Prohibited Uses:**
  - Clinical triage or psychiatric diagnosis.
  - Suicide or self-harm risk prediction.
  - Automated case escalation or triggering in emergency response.
  - Real-world decision making affecting care or legal rights.

## 3. Evaluation Protocol & Confidence Intervals

- **Headline Metric:** Macro-F1 across all 5 benchmark classes.
- **Uncertainty Quantification:** 95% bootstrap confidence intervals ($B \ge 1,000$ resamples) on test sets.
- **Generalization Gap:** Difference between in-domain performance (E1) and out-of-dataset performance (E2, A $\rightarrow$ B_clean).
- **Inference Latency:** Evaluated per sample with median (p50) and 95th percentile (p95) tracking.
