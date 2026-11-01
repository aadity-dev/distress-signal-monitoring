#!/usr/bin/env python3
"""
ML Data Preparation Script
Prepares Dataset A and Dataset B for benchmarking.
Can process raw CSVs or generate a synthetic benchmark corpus for reproducible testing.
"""
import os
import sys
import argparse
from typing import Tuple
import pandas as pd
import numpy as np

CLASSES = ["Anxious", "Depressed", "Frustrated", "Others", "Suicidal"]

# Seeded synthetic benchmark templates for self-contained testing when raw Mendeley files are not downloaded
SAMPLE_TEMPLATES = {
    "Anxious": [
        "I feel so nervous and on edge all the time.",
        "My heart is racing and I keep worrying about what might happen next.",
        "Constant panic attacks are making it hard for me to breathe.",
        "I am trembling with anxiety and dread about tomorrow.",
        "Overwhelmed by sudden fear and tension that won't go away.",
        "Worrying about every small thing until I feel sick.",
    ],
    "Depressed": [
        "I feel completely empty inside and have no energy left.",
        "Nothing brings me joy anymore and I just want to stay in bed.",
        "Drowning in sorrow and dark heavy thoughts all day.",
        "Life feels meaningless and bleak, I cannot find any motivation.",
        "Deep sadness and exhaustion that sleep doesn't fix.",
        "I feel hollow and disconnected from the entire world.",
    ],
    "Frustrated": [
        "I am so angry that nothing ever goes right despite all my efforts.",
        "Furious with how unfair everything has been to me.",
        "I can't stand this annoying situation anymore, it makes my blood boil.",
        "Irritated and resentful towards people who keep letting me down.",
        "So sick of repeating myself and dealing with constant setbacks.",
        "Fuming over how incompetent and frustrating this entire process is.",
    ],
    "Others": [
        "Going to the grocery store to buy ingredients for dinner tonight.",
        "The weather was cloudy today but it didn't rain.",
        "Studying for my computer science exam next week.",
        "Listening to classical music while working on my painting.",
        "Finished reading a good science fiction book yesterday.",
        "Taking the train downtown to meet a colleague for lunch.",
    ],
    "Suicidal": [
        "I am planning to end my life tonight and have already written my note.",
        "I cannot take the pain anymore and want to kill myself.",
        "Took a bottle of pills and I want to go to sleep forever.",
        "Thinking about committing suicide every single hour of the day.",
        "I have decided to end it all because everyone would be better off.",
        "Searching for the quickest way to end my existence.",
    ],
}


def generate_synthetic_benchmark(n_samples_per_class: int = 120, seed: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.RandomState(seed)
    data_a = []
    data_b = []

    # Dataset A (~9935 rows in full, we create representative split data)
    row_idx = 0
    for cls in CLASSES:
        templates = SAMPLE_TEMPLATES[cls]
        for i in range(n_samples_per_class):
            base = rng.choice(templates)
            # Add slight variations
            var = f"{base} (entry {i})"
            split = "train" if i < int(n_samples_per_class * 0.70) else ("val" if i < int(n_samples_per_class * 0.85) else "test")
            data_a.append({
                "original_row": row_idx,
                "text": var,
                "label": cls,
                "text_length": len(var),
                "locked_split": split,
            })
            row_idx += 1

    # Dataset B (independent, with a few exact duplicates to test overlap audit)
    row_idx_b = 0
    for cls in CLASSES:
        templates = SAMPLE_TEMPLATES[cls]
        for i in range(n_samples_per_class):
            if i == 0:
                # Deliberate exact duplicate across A and B for testing overlap audit
                var = f"{templates[0]} (entry 0)"
            else:
                var = f"Secondary dataset: {rng.choice(templates)} [b-{i}]"
            data_b.append({
                "original_row": row_idx_b,
                "Text": var,
                "Label": cls,
            })
            row_idx_b += 1

    df_a = pd.DataFrame(data_a)
    df_b = pd.DataFrame(data_b)
    return df_a, df_b


def main():
    parser = argparse.ArgumentParser(description="Prepare ML benchmark datasets")
    parser.add_argument("--a", type=str, help="Path to raw A.csv")
    parser.add_argument("--b", type=str, help="Path to raw B.csv")
    parser.add_argument("--out", type=str, default="ml/data/processed", help="Output directory")
    parser.add_argument("--sample", action="store_true", help="Generate synthetic benchmark sample")
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)

    if args.a and os.path.exists(args.a) and args.b and os.path.exists(args.b):
        print(f"[INFO] Loading raw datasets from {args.a} and {args.b}...")
        df_a = pd.read_csv(args.a)
        df_b = pd.read_csv(args.b)
    else:
        print("[INFO] Generating synthetic benchmark datasets (A and B) for offline evaluation...")
        df_a, df_b = generate_synthetic_benchmark(n_samples_per_class=100)

    out_a = os.path.join(args.out, "A.parquet")
    out_b = os.path.join(args.out, "B.parquet")

    df_a.to_parquet(out_a, index=False)
    df_b.to_parquet(out_b, index=False)

    print(f"[SUCCESS] Saved Dataset A ({len(df_a)} rows) to {out_a}")
    print(f"[SUCCESS] Saved Dataset B ({len(df_b)} rows) to {out_b}")


if __name__ == "__main__":
    from typing import Tuple
    main()
