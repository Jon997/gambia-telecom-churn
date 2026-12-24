"""Train the app's model and save it as model.json.

Run this from the main project folder, after notebook 1 has created customers.csv:
    python app/make_model.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

folder = Path(__file__).parent
df = pd.read_csv(folder.parent / "customers.csv")
df["topup_change"] = np.log((df["topups_last_30d"] + 1) / (df["topups_prev_30d"] + 1))

numeric = [c for c in df.columns if c not in ("customer_id", "region", "churned")]
regions = sorted(df["region"].unique())

# Same preparation as notebook 2: scaled numbers, and yes/no columns for region
mean, std = df[numeric].mean(), df[numeric].std(ddof=0)
X = np.hstack([(df[numeric] - mean) / std,
               np.column_stack([df["region"] == r for r in regions]).astype(float)])
model = LogisticRegression(max_iter=1000).fit(X, df["churned"])
weights = model.coef_[0]

# A logistic regression is only a list of numbers, so a small text file can hold it
json.dump({
    "intercept": float(model.intercept_[0]),
    "average_risk": float(df["churned"].mean()),
    "numeric": {c: {"weight": float(w), "mean": float(mean[c]), "std": float(std[c])}
                for c, w in zip(numeric, weights)},
    "region": {r: float(w) for r, w in zip(regions, weights[len(numeric):])},
    "region_share": {r: float((df["region"] == r).mean()) for r in regions},
}, open(folder / "model.json", "w"), indent=2)
print(f"Saved model.json, trained on {len(df):,} synthetic customers")
