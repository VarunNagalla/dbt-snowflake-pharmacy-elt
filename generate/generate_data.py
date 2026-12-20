"""Generate synthetic pharmacy-benefit data: members, pharmacies and prescription fills for 2025.

NDC codes and drugs come from seeds/drug_reference.csv (fictional NDC-style codes). Seeded and repeatable.

    python generate/generate_data.py --seed 21
"""
import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def generate(seed: int = 21, n_members: int = 3000, out: str = "data/raw") -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    out_dir = ROOT / out
    out_dir.mkdir(parents=True, exist_ok=True)
    drugs = pd.read_csv(ROOT / "seeds/drug_reference.csv", dtype={"ndc_code": str})

    members = pd.DataFrame({
        "member_id": [f"PM{70000 + i}" for i in range(n_members)],
        "plan_code": rng.choice(["COMM-PPO", "COMM-HMO", "MEDICARE-D", "MEDICAID"], n_members, p=[.4, .25, .25, .1]),
        "birth_year": rng.integers(1940, 2008, n_members),
        "state": rng.choice(["IL", "WI", "IN", "MI"], n_members),
        "effective_date": "2025-01-01",
    })
    pharmacies = pd.DataFrame({
        "pharmacy_id": [f"RX{300 + i}" for i in range(40)],
        "pharmacy_type": rng.choice(["Retail", "Mail order", "Specialty"], 40, p=[.75, .15, .1]),
        "state": rng.choice(["IL", "WI", "IN", "MI"], 40),
    })

    fills, fid = [], 0
    maint = drugs[drugs["is_maintenance"]]
    acute = drugs[~drugs["is_maintenance"]]
    for m in members.itertuples():
        # 1-3 maintenance therapies, refilled every ~30 days with realistic gaps; plus occasional acute fills
        for d in maint.sample(int(rng.integers(0, 4)), random_state=int(rng.integers(1e9))).itertuples():
            day = date(2025, 1, 1) + timedelta(days=int(rng.integers(0, 60)))
            adherent = rng.random() < 0.7
            while day <= date(2025, 12, 31):
                supply = 90 if rng.random() < 0.2 else 30
                packaged = "pen" in d.drug_name or "inhaler" in d.drug_name   # priced per pen pack / inhaler
                qty = supply // 30 if packaged else supply * int(rng.choice([1, 2]))
                cost = round(qty * d.avg_unit_cost * rng.uniform(0.9, 1.1), 2)
                fills.append((f"F{9000000 + fid}", m.member_id, d.ndc_code, rng.choice(pharmacies["pharmacy_id"]),
                              day.isoformat(), supply, qty, cost, round(2.0 if supply == 30 else 0.5, 2)))
                fid += 1
                gap = int(rng.integers(0, 6)) if adherent else int(rng.integers(5, 45))
                day += timedelta(days=supply + gap)
        for d in acute.sample(int(rng.integers(0, 3)), random_state=int(rng.integers(1e9))).itertuples():
            day = date(2025, 1, 1) + timedelta(days=int(rng.integers(0, 365)))
            qty = int(rng.choice([10, 14, 20]))
            fills.append((f"F{9000000 + fid}", m.member_id, d.ndc_code, rng.choice(pharmacies["pharmacy_id"]),
                          day.isoformat(), qty // 2, qty, round(qty * d.avg_unit_cost, 2), 2.0))
            fid += 1
    fills = pd.DataFrame(fills, columns=["fill_id", "member_id", "ndc_code", "pharmacy_id", "fill_date",
                                         "days_supply", "quantity", "ingredient_cost", "dispensing_fee"])
    copay = np.where(fills["ingredient_cost"] < 20, 5.0, np.minimum(fills["ingredient_cost"] * 0.2, 150.0)).round(2)
    fills["member_copay"] = copay
    fills["plan_paid"] = (fills["ingredient_cost"] + fills["dispensing_fee"] - copay).clip(lower=0).round(2)

    # a few raw-data problems that the staging models must handle
    fills.loc[fills.sample(15, random_state=seed).index, "member_id"] = fills["member_id"].str.lower()
    dup = fills.sample(20, random_state=seed + 1)
    fills = pd.concat([fills, dup], ignore_index=True)

    data = {"members": members, "pharmacies": pharmacies, "fills": fills}
    for name, df in data.items():
        df.to_csv(out_dir / f"{name}.csv", index=False)
    return data


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=21)
    a = ap.parse_args()
    for k, v in generate(a.seed).items():
        print(f"{k}: {len(v):,} rows")
