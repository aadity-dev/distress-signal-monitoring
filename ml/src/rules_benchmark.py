#!/usr/bin/env python3
"""
Offline Rule-Engine Benchmark Script (Section 8.10)
Evaluates deterministic safety rules across benchmark dataset texts without database writes.
Reports firing frequencies per dataset label and compares with classifier predictions.
"""
import os
import sys
import json
import argparse

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pandas as pd
from collections import defaultdict
from backend.app.rules.rule_engine import rule_engine
from ml.src.train import prepare_splits, CLASSES


def run_benchmark(data_dir: str, out_path: str):
    print("[INFO] Running offline rule-engine benchmark on benchmark test sets...")
    _, _, test_df = prepare_splits("E1")

    texts = test_df["text"].tolist()
    labels = test_df["label"].tolist()

    category_counts = defaultdict(lambda: defaultdict(int))
    fired_counts = defaultdict(int)

    for text, label in zip(texts, labels):
        res = rule_engine.evaluate(text)
        signals = res.get("signals", [])
        if signals:
            for s in signals:
                cat = s.get("category", "UNKNOWN")
                category_counts[label][cat] += 1
                fired_counts[label] += 1
        else:
            category_counts[label]["NO_RULE_FIRED"] += 1

    total_per_label = defaultdict(int)
    for lbl in labels:
        total_per_label[lbl] += 1

    summary = {
        "rule_set_version": rule_engine.VERSION,
        "total_test_samples": len(texts),
        "rule_firing_by_dataset_label": {},
        "notes": (
            "Benchmark characterization of deterministic safety rules on external text. "
            "Dataset labels are external annotation categories, not ground-truth for need of human review. "
            "Rules are designed for transparency and review triggers, not dataset label replication."
        ),
    }

    for lbl in sorted(total_per_label.keys()):
        tot = total_per_label[lbl]
        fired = fired_counts[lbl]
        summary["rule_firing_by_dataset_label"][lbl] = {
            "total_samples": tot,
            "fired_count": fired,
            "fired_rate": round(fired / max(tot, 1), 4),
            "categories": dict(category_counts[lbl]),
        }

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\n==================== RULE ENGINE BENCHMARK SUMMARY ====================")
    for lbl, data in summary["rule_firing_by_dataset_label"].items():
        print(f"Dataset Label '{lbl:12s}': Fired {data['fired_count']}/{data['total_samples']} ({data['fired_rate']*100:.1f}%)")
        for cat, cnt in data["categories"].items():
            print(f"    - {cat}: {cnt}")
    print(f"[SUCCESS] Benchmark written to {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Offline Rule Engine Benchmark")
    parser.add_argument("--data", type=str, default="ml/data/processed")
    parser.add_argument("--out", type=str, default="ml/metrics/rules_benchmark.json")
    args = parser.parse_args()

    run_benchmark(args.data, args.out)


if __name__ == "__main__":
    main()
