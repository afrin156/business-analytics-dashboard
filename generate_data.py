"""Create a SYNTHETIC sales dataset with deliberate errors and anomalies."""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N = 1200
PRICES = {"Electronics": 15000, "Furniture": 8000, "Clothing": 1500, "Grocery": 400}

category = rng.choice(list(PRICES), N)
price = np.array([PRICES[c] for c in category]) * rng.uniform(0.9, 1.1, N)
df = pd.DataFrame({
    "order_id": [f"ORD{i:05d}" for i in range(1, N + 1)],
    "order_date": pd.Timestamp("2025-10-01") + pd.to_timedelta(rng.integers(0, 365, N), unit="D"),
    "region": rng.choice(["North", "South", "East", "West"], N),
    "category": category,
    "units": rng.integers(1, 21, N),
    "unit_price": price.round(2),
    "unit_cost": (price * rng.uniform(0.6, 0.8, N)).round(2),
    "discount_pct": rng.choice([0, 5, 10, 15], N),
})

# Inject problems for the analysis to find
idx = rng.choice(N, 80, replace=False)
df.loc[idx[:15], "units"] = rng.integers(80, 150, 15)     # unusually large orders
df.loc[idx[15:30], "discount_pct"] = 60                   # loss-making discounts
df.loc[idx[30:45], "region"] = None                       # missing values
df.loc[idx[45:60], "region"] = df.loc[idx[45:60], "region"].str.lower()
df.loc[idx[60:70], "unit_cost"] = np.nan
df.loc[idx[70:80], "units"] = -1                          # invalid quantity
df = pd.concat([df, df.sample(12, random_state=1)], ignore_index=True)  # duplicates

df.to_csv("data/sales_raw.csv", index=False, date_format="%Y-%m-%d")
print(f"Generated {len(df)} rows -> data/sales_raw.csv")
