# Dataset Card: MentalDistress Benchmarks (v1 & v2)

## 1. Dataset Overview

| Field | Dataset A (Primary) | Dataset B (Secondary / Out-of-Dataset) |
|---|---|---|
| **Title** | *MentalDistress* | *MentalDistress* |
| **Source / Record** | Mendeley Data v1 | Mendeley Data v2 |
| **DOI** | `10.17632/twbypxgzym.1` | `10.17632/b42wr437hg.2` |
| **Classes** | `Anxious`, `Depressed`, `Frustrated`, `Others`, `Suicidal` | `Anxious`, `Depressed`, `Frustrated`, `Others`, `Suicidal` |
| **Published Split** | Published `locked_split` (train/val/test) | No published split; fixed 70/15/15 stratified seed committed |
| **Role** | In-domain training & testing (E1) | Cross-dataset generalization benchmark (`B_clean`) |

## 2. Dataset Gate & Verification Protocol (Section 8.3)

- **License Text:** Mendeley Data open license / CC BY 4.0 as displayed on landing page. Underlying text consists of public social media posts.
- **Privacy & Anonymity:** Benchmark rows do not contain personal identifiers, usernames, or IP addresses. Raw data files are strictly `.gitignore`d and never committed.
- **Label Semantics:** Labels represent external third-party benchmark annotations. They are **not clinical diagnoses** or verified psychiatric facts about any individual.
- **The "Suicidal" Label:** Evaluated strictly as a benchmark categorization task. It is never used as an automated crisis detector or live trigger in the application.

## 3. Overlap and Leakage Audit (`B_clean`)

Using `ml/src/audit_overlap.py`, an audit was conducted across Dataset A and Dataset B:
- **Exact Duplicates:** Normalized text comparison identified cross-dataset duplicates.
- **Near Duplicates:** Computed using character 3-gram TF-IDF cosine similarity with a threshold $\ge 0.90$.
- **B_clean Generation:** Every row in Dataset B that duplicated or near-duplicated any row in Dataset A was removed to create `B_clean`, preserving independent evaluation for cross-dataset generalization experiments (E2).
