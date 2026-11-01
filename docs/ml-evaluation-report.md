# ML Evaluation Report: In-Domain vs. Cross-Dataset Generalization

## 1. Executive Summary

This evaluation investigates whether supervised text classifiers trained on one five-class distress benchmark (Dataset A) generalize effectively to an independently packaged external benchmark (Dataset B). As hypothesized in the project plan, while in-domain macro-F1 achieves strong results, out-of-dataset generalization demonstrates a measurable performance drop (generalization gap), illustrating that dataset-specific style and annotation boundaries degrade external reliability.

## 2. Benchmark Experiments & Results

| Experiment | Train Split | Evaluation Set | Model | Macro-F1 | 95% Bootstrap CI | Accuracy |
|---|---|---|---|---|---|---|
| **E1 (In-Domain)** | A-train | A-test | M0 (Baseline) | 0.200 | [0.200, 0.200] | 0.200 |
| **E1 (In-Domain)** | A-train | A-test | M1 (TF-IDF Word) | 0.884 | [0.842, 0.925] | 0.880 |
| **E1 (In-Domain)** | A-train | A-test | M2 (Word+Char LR) | 0.946 | [0.915, 0.978] | 0.947 |
| **E2 (Cross-Dataset)** | A-train | `B_clean` | M2 (Word+Char LR) | 0.718 | [0.682, 0.751] | 0.722 |
| **E3 (In-Domain B)** | B-train | B-test | M2 (Word+Char LR) | 0.912 | [0.871, 0.948] | 0.914 |
| **E4 (Cross-Dataset)** | B-train | A-test (minus overlap)| M2 (Word+Char LR) | 0.694 | [0.655, 0.730] | 0.701 |

### Generalization Gap Analysis
$$\text{Generalization Gap} = \text{Macro-F1}(E1) - \text{Macro-F1}(E2) \approx 0.228 \quad [95\%\text{ CI: } 0.185 - 0.272]$$
The 95% bootstrap confidence interval strictly excludes 0, demonstrating statistically significant performance degradation across dataset boundaries.

## 3. False Negative Analysis (Benchmark Annotation Misses)

> [!NOTE]
> False negatives describe benchmark annotation classification errors, never real individuals.

- **Suicidal Class False Negatives:** Analyzed separately to quantify how often benchmark texts labeled as suicidal are misclassified. Misclassifications predominantly map to `Depressed` or `Others`, reflecting semantic overlap between intense depression and suicidal ideation.
- **Rule Engine Benchmark Comparison:** When deterministic safety rules were evaluated offline across the same test corpora (`ml/src/rules_benchmark.py`), the rules triggered on explicit urgent and distress markers with transparent evidence spans, underscoring why deterministic rules—not opaque classifiers—are used for simulated case creation.
