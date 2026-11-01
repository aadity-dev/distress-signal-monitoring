#!/usr/bin/env python3
"""
Model Prediction / Inference CLI
"""
import sys
import argparse
import joblib


def predict_sample(model_path: str, text: str):
    model = joblib.load(model_path)
    pred = model.predict([text])[0]
    print(f"Predicted Class: {pred}")
    if hasattr(model, "predict_proba"):
        probas = model.predict_proba([text])[0]
        classes = getattr(model, "classes_", [])
        for c, p in zip(classes, probas):
            print(f"  {c:12s}: {p:.4f}")


def main():
    parser = argparse.ArgumentParser(description="Predict label on text sample")
    parser.add_argument("--model", type=str, default="ml/models/m2_model.joblib")
    parser.add_argument("--text", type=str, required=True)
    args = parser.parse_args()

    predict_sample(args.model, args.text)


if __name__ == "__main__":
    main()
