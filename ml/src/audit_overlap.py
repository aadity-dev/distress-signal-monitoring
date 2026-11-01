#!/usr/bin/env python3
"""
Overlap and Data Leakage Audit Script
Detects exact duplicates, near-duplicates, and label conflicts between Dataset A and Dataset B.
Constructs B_clean by removing any rows overlapping with Dataset A.
"""
import os
import re
import json
import argparse
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def normalize_text(text: str) -> str:
    """Normalizes text for comparison only (lowercase, strip urls, collapse whitespace)."""
    if not isinstance(text, str):
        return ""
    t = text.lower()
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"[@#]\S+", "", t)
    t = re.sub(r"[^\w\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def audit(path_a: str, path_b: str, report_path: str, out_b_clean: str):
    print(f"[INFO] Running overlap audit between {path_a} and {path_b}...")
    df_a = pd.read_parquet(path_a)
    df_b = pd.read_parquet(path_b)

    # Standardize column names for comparison
    text_col_a = "text" if "text" in df_a.columns else "Text"
    label_col_a = "label" if "label" in df_a.columns else "Label"
    text_col_b = "Text" if "Text" in df_b.columns else "text"
    label_col_b = "Label" if "Label" in df_b.columns else "label"

    df_a["norm_text"] = df_a[text_col_a].apply(normalize_text)
    df_b["norm_text"] = df_b[text_col_b].apply(normalize_text)

    # 1. Exact duplicates within A
    dup_within_a = df_a.duplicated(subset=["norm_text"], keep=False).sum()

    # 2. Exact duplicates within B
    dup_within_b = df_b.duplicated(subset=["norm_text"], keep=False).sum()

    # 3. Exact duplicates across A and B
    a_texts = set(df_a["norm_text"])
    b_overlapping_mask = df_b["norm_text"].isin(a_texts)
    exact_cross_duplicates = int(b_overlapping_mask.sum())

    # 4. Label conflicts across A and B
    label_conflicts = 0
    a_text_to_label = dict(zip(df_a["norm_text"], df_a[label_col_a]))
    for _, row in df_b[b_overlapping_mask].iterrows():
        a_lbl = a_text_to_label.get(row["norm_text"])
        b_lbl = row[label_col_b]
        if a_lbl and str(a_lbl).lower() != str(b_lbl).lower():
            label_conflicts += 1

    # 5. Near duplicates via char 3-gram cosine similarity (threshold >= 0.90)
    print("[INFO] Computing character 3-gram near-duplicates (cosine threshold >= 0.90)...")
    vec = TfidfVectorizer(analyzer="char", ngram_range=(3, 3), max_features=1000)
    all_texts = list(df_a["norm_text"]) + list(df_b["norm_text"])
    vec.fit(all_texts)

    tfidf_a = vec.transform(df_a["norm_text"])
    tfidf_b = vec.transform(df_b["norm_text"])

    # Compute cosine similarity in batches or direct dot product
    sim_matrix = cosine_similarity(tfidf_b, tfidf_a)
    near_dup_mask = (sim_matrix.max(axis=1) >= 0.90)
    near_dup_count = int(near_dup_mask.sum())

    # Decision rule: remove both exact and near duplicates to produce B_clean
    combined_remove_mask = b_overlapping_mask | near_dup_mask
    b_clean = df_b[~combined_remove_mask].copy()

    # Drop temporary normalized column before saving
    b_clean_to_save = b_clean.drop(columns=["norm_text"], errors="ignore")
    os.makedirs(os.path.dirname(out_b_clean), exist_ok=True)
    b_clean_to_save.to_parquet(out_b_clean, index=False)

    surviving_fraction = round(len(b_clean) / max(len(df_b), 1), 4)

    report = {
        "dataset_a_total_rows": len(df_a),
        "dataset_b_total_rows": len(df_b),
        "duplicates_within_a": int(dup_within_a),
        "duplicates_within_b": int(dup_within_b),
        "exact_cross_duplicates_a_b": exact_cross_duplicates,
        "label_conflicts_a_b": label_conflicts,
        "near_duplicates_cross_a_b": near_dup_count,
        "total_rows_removed_from_b": int(combined_remove_mask.sum()),
        "b_clean_surviving_rows": len(b_clean),
        "b_clean_surviving_fraction": surviving_fraction,
        "overlap_status": "PARTIALLY_INDEPENDENT" if surviving_fraction > 0.70 else "HIGH_OVERLAP_DERIVATIVE",
    }

    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)

    print(f"[SUCCESS] Audit completed. Overlap report written to {report_path}")
    print(f"[SUCCESS] Saved B_clean ({len(b_clean)} rows, {surviving_fraction * 100:.1f}% surviving) to {out_b_clean}")


def main():
    parser = argparse.ArgumentParser(description="Audit dataset overlap and leakage")
    parser.add_argument("--a", type=str, default="ml/data/processed/A.parquet")
    parser.add_argument("--b", type=str, default="ml/data/processed/B.parquet")
    parser.add_argument("--report", type=str, default="ml/metrics/overlap_report.json")
    parser.add_argument("--out-clean", type=str, default="ml/data/processed/B_clean.parquet")
    args = parser.parse_args()

    audit(args.a, args.b, args.report, args.out_clean)


if __name__ == "__main__":
    main()
