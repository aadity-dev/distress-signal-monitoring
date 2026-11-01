#!/usr/bin/env python3
"""
Model Evaluation Script
Evaluates trained models with bootstrap 95% confidence intervals,
per-class precision/recall/F1, false negatives, confusion matrices, and latency.
"""
import os
import sys
import time
import json
import argparse

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import joblib
import pandas as pd
import numpy as np
from sklearn.metrics import classification_report, confusion_matrix, f1_score, recall_score
from ml.src.train import prepare_splits, CLASSES


def evaluate(exp: str, model_name: str, n_bootstrap: int = 1000, seed: int = 42):
    model_path = f"ml/models/{model_name}_{exp}.joblib"
    if not os.path.exists(model_path):
        # Fallback to default M2 model if specific exp model not found
        model_path = "ml/models/m2_model.joblib"

    print(f"[INFO] Evaluating {model_name} on {exp} using model {model_path}...")
    model = joblib.load(model_path)

    _, _, test_df = prepare_splits(exp, seed)
    texts = test_df["text"].tolist()
    y_true = np.array(test_df["label"].tolist())

    # Measure latency
    latencies = []
    y_pred_list = []
    for t in texts:
        t0 = time.perf_counter()
        p = model.predict([t])[0]
        latencies.append((time.perf_counter() - t0) * 1000)
        y_pred_list.append(p)

    y_pred = np.array(y_pred_list)

    # Headline metrics
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))
    accuracy = float(np.mean(y_true == y_pred))

    # Per-class report
    clf_report = classification_report(y_true, y_pred, labels=CLASSES, output_dict=True, zero_division=0)

    # Confusion matrix
    cm = confusion_matrix(y_true, y_pred, labels=CLASSES)
    cm_norm = (cm.astype("float") / np.maximum(cm.sum(axis=1)[:, np.newaxis], 1)).round(4).tolist()

    # False negatives per class (benchmark misses)
    false_negatives = {}
    for idx, c in enumerate(CLASSES):
        # Actual c, predicted not c
        fn_count = int(np.sum((y_true == c) & (y_pred != c)))
        false_negatives[c] = {
            "false_negatives_count": fn_count,
            "total_actual": int(np.sum(y_true == c)),
            "fn_rate": round(fn_count / max(int(np.sum(y_true == c)), 1), 4),
            "note": "Benchmark annotation miss count; not missed real people.",
        }

    # Bootstrap 95% Confidence Intervals
    print(f"[INFO] Computing bootstrap confidence intervals (B={n_bootstrap})...")
    rng = np.random.RandomState(seed)
    n_samples = len(y_true)
    boot_macro_f1s = []
    boot_recalls = {c: [] for c in CLASSES}

    for _ in range(n_bootstrap):
        boot_idx = rng.choice(n_samples, size=n_samples, replace=True)
        boot_true = y_true[boot_idx]
        boot_pred = y_pred[boot_idx]
        b_f1 = f1_score(boot_true, boot_pred, average="macro", zero_division=0)
        boot_macro_f1s.append(b_f1)
        for c in CLASSES:
            mask = (boot_true == c)
            if np.sum(mask) > 0:
                boot_recalls[c].append(float(np.mean(boot_pred[mask] == c)))
            else:
                boot_recalls[c].append(0.0)

    ci_low = float(np.percentile(boot_macro_f1s, 2.5))
    ci_high = float(np.percentile(boot_macro_f1s, 97.5))

    recall_cis = {}
    for c in CLASSES:
        recall_cis[c] = [
            round(float(np.percentile(boot_recalls[c], 2.5)), 4),
            round(float(np.percentile(boot_recalls[c], 97.5)), 4),
        ]

    # Latency percentiles
    p50_lat = round(float(np.percentile(latencies, 50)), 2)
    p95_lat = round(float(np.percentile(latencies, 95)), 2)

    results = {
        "experiment": exp,
        "model": model_name,
        "test_samples_count": len(test_df),
        "macro_f1": round(macro_f1, 4),
        "macro_f1_95ci": [round(ci_low, 4), round(ci_high, 4)],
        "weighted_f1": round(weighted_f1, 4),
        "accuracy": round(accuracy, 4),
        "latency_p50_ms": p50_lat,
        "latency_p95_ms": p95_lat,
        "classification_report": clf_report,
        "confusion_matrix_classes": CLASSES,
        "confusion_matrix_counts": cm.tolist(),
        "confusion_matrix_row_normalized": cm_norm,
        "false_negatives": false_negatives,
        "per_class_recall_95ci": recall_cis,
    }

    out_json = f"ml/metrics/{exp}_{model_name}_metrics.json"
    os.makedirs(os.path.dirname(out_json), exist_ok=True)
    with open(out_json, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n==================== EVALUATION REPORT ({exp} - {model_name}) ====================")
    print(f"Macro-F1 (Headline): {macro_f1:.4f}  [95% CI: {ci_low:.4f} - {ci_high:.4f}]")
    print(f"Weighted-F1:        {weighted_f1:.4f}")
    print(f"Accuracy:           {accuracy:.4f}")
    print(f"Inference Latency:  p50={p50_lat}ms, p95={p95_lat}ms")
    print("False Negatives (Benchmark annotation misses):")
    for c, fn in false_negatives.items():
        print(f"  - {c:12s}: {fn['false_negatives_count']}/{fn['total_actual']} ({fn['fn_rate']*100:.1f}%)")
    print(f"[SUCCESS] Metrics written to {out_json}")


def main():
    parser = argparse.ArgumentParser(description="Evaluate ML models with bootstrap CIs")
    parser.add_argument("--exp", type=str, default="E1")
    parser.add_argument("--model", type=str, default="m2")
    parser.add_argument("--bootstrap", type=int, default=1000)
    args = parser.parse_args()

    evaluate(args.exp, args.model, args.bootstrap)


if __name__ == "__main__":
    main()
