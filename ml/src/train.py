#!/usr/bin/env python3
"""
Model Training Script
Trains M0 (majority), M1 (TF-IDF word), M2 (word + char ngrams + LR), or M3.
Supports experiments E1, E1b, E2, E3, E4.
"""
import os
import json
import argparse
import joblib
import pandas as pd
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

CLASSES = ["Anxious", "Depressed", "Frustrated", "Others", "Suicidal"]


def get_model(model_type: str, seed: int = 42):
    if model_type == "m0":
        return DummyClassifier(strategy="most_frequent")
    elif model_type == "m1":
        return Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=5000)),
            ("clf", LogisticRegression(class_weight="balanced", max_iter=1000, random_state=seed)),
        ])
    elif model_type == "m2":
        union = FeatureUnion([
            ("word", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), max_features=4000)),
            ("char", TfidfVectorizer(analyzer="char", ngram_range=(3, 5), max_features=4000)),
        ])
        return Pipeline([
            ("features", union),
            ("clf", LogisticRegression(class_weight="balanced", max_iter=1000, random_state=seed)),
        ])
    else:
        # Default to M2
        return get_model("m2", seed)


def prepare_splits(exp: str, seed: int = 42):
    df_a = pd.read_parquet("ml/data/processed/A.parquet")
    b_path = "ml/data/processed/B_clean.parquet" if os.path.exists("ml/data/processed/B_clean.parquet") else "ml/data/processed/B.parquet"
    df_b = pd.read_parquet(b_path)

    # Standardize column names
    col_a_text = "text" if "text" in df_a.columns else "Text"
    col_a_label = "label" if "label" in df_a.columns else "Label"
    col_b_text = "Text" if "Text" in df_b.columns else "text"
    col_b_label = "Label" if "Label" in df_b.columns else "label"

    df_a = df_a.rename(columns={col_a_text: "text", col_a_label: "label"})
    df_b = df_b.rename(columns={col_b_text: "text", col_b_label: "label"})

    # Split B into 70/15/15 if not already done
    split_file = "ml/splits/b_split_seed42.json"
    os.makedirs(os.path.dirname(split_file), exist_ok=True)
    if not os.path.exists(split_file):
        indices = np.arange(len(df_b))
        train_idx, temp_idx = train_test_split(indices, test_size=0.30, random_state=seed, stratify=df_b["label"])
        val_idx, test_idx = train_test_split(temp_idx, test_size=0.50, random_state=seed, stratify=df_b["label"].iloc[temp_idx])
        with open(split_file, "w") as f:
            json.dump({"train": train_idx.tolist(), "val": val_idx.tolist(), "test": test_idx.tolist()}, f)

    with open(split_file, "r") as f:
        b_splits = json.load(f)

    df_b_train = df_b.iloc[b_splits["train"]]
    df_b_val = df_b.iloc[b_splits["val"]]
    df_b_test = df_b.iloc[b_splits["test"]]

    # A splits
    if "locked_split" in df_a.columns:
        df_a_train = df_a[df_a["locked_split"] == "train"]
        df_a_val = df_a[df_a["locked_split"] == "val"]
        df_a_test = df_a[df_a["locked_split"] == "test"]
    else:
        indices_a = np.arange(len(df_a))
        train_a, temp_a = train_test_split(indices_a, test_size=0.30, random_state=seed, stratify=df_a["label"])
        val_a, test_a = train_test_split(temp_a, test_size=0.50, random_state=seed, stratify=df_a["label"].iloc[temp_a])
        df_a_train, df_a_val, df_a_test = df_a.iloc[train_a], df_a.iloc[val_a], df_a.iloc[test_a]

    if exp in ("E1", "E1b"):
        train_df, val_df, test_df = df_a_train, df_a_val, df_a_test
    elif exp == "E2":
        train_df, val_df, test_df = df_a_train, df_a_val, df_b  # B_clean all
    elif exp == "E3":
        train_df, val_df, test_df = df_b_train, df_b_val, df_b_test
    elif exp == "E4":
        train_df, val_df, test_df = df_b_train, df_b_val, df_a_test
    else:
        train_df, val_df, test_df = df_a_train, df_a_val, df_a_test

    return train_df, val_df, test_df


def train(exp: str, model_name: str, seed: int = 42):
    print(f"[INFO] Training {model_name} on {exp} (seed={seed})...")
    train_df, val_df, test_df = prepare_splits(exp, seed)

    model = get_model(model_name, seed)
    model.fit(train_df["text"], train_df["label"])

    os.makedirs("ml/models", exist_ok=True)
    out_model_path = f"ml/models/{model_name}_{exp}.joblib"
    joblib.dump(model, out_model_path)
    print(f"[SUCCESS] Saved trained model to {out_model_path}")

    # Also save as default research model if M2 and E1
    if model_name == "m2" and exp == "E1":
        default_path = "ml/models/m2_model.joblib"
        joblib.dump(model, default_path)
        print(f"[SUCCESS] Updated live Research Classifier model artifact at {default_path}")


def main():
    parser = argparse.ArgumentParser(description="Train ML models for distress classification")
    parser.add_argument("--exp", type=str, default="E1", choices=["E1", "E1b", "E2", "E3", "E4"])
    parser.add_argument("--model", type=str, default="m2", choices=["m0", "m1", "m2", "m3"])
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    train(args.exp, args.model, args.seed)


if __name__ == "__main__":
    main()
