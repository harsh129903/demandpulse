from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


def generate_sales_dataset(
    output_path: str = "data/sales_data.csv",
    start_date: str = "2025-01-01",
    end_date: str = "2026-12-13",
    seed: int = 42,
) -> pd.DataFrame:
    """Generate realistic multi-region, multi-category daily sales records."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start=start_date, end=end_date, freq="D")

    regions = ["North", "South", "East", "West"]
    region_mult = {"North": 1.15, "South": 1.25, "East": 0.85, "West": 1.10}

    categories = {
        "Electronics": {"base_units": 42, "price": 4800.0, "margin": 0.24},
        "Apparel": {"base_units": 95, "price": 1250.0, "margin": 0.42},
        "Home & Kitchen": {"base_units": 65, "price": 1950.0, "margin": 0.34},
        "FMCG": {"base_units": 160, "price": 420.0, "margin": 0.28},
    }
    channels = ["Online", "Retail Store", "B2B Wholesale"]
    channel_mult = {"Online": 1.20, "Retail Store": 1.00, "B2B Wholesale": 0.90}

    rows = []
    total_days = len(dates)

    for day_idx, dt in enumerate(dates):
        # Secular growth + weekly seasonality + Q4 festive surge (Oct-Nov)
        trend = 1.0 + 0.18 * (day_idx / total_days)
        weekend_boost = 1.18 if dt.weekday() in (5, 6) else 1.0
        festive_boost = 1.35 if dt.month in (10, 11) else (1.12 if dt.month == 12 else 1.0)

        for region in regions:
            for cat, meta in categories.items():
                channel = rng.choice(channels, p=[0.48, 0.34, 0.18])
                promo_flag = int(rng.random() < (0.28 if dt.month in (10, 11, 12) else 0.14))
                discount_pct = round(float(rng.uniform(0.08, 0.22)), 2) if promo_flag else round(float(rng.choice([0.0, 0.05], p=[0.8, 0.2])), 2)
                promo_lift = 1.28 if promo_flag else 1.0

                expected_units = (
                    meta["base_units"]
                    * region_mult[region]
                    * channel_mult[channel]
                    * trend
                    * weekend_boost
                    * festive_boost
                    * promo_lift
                )
                units_sold = max(5, int(rng.normal(expected_units, expected_units * 0.12)))
                effective_price = round(meta["price"] * (1.0 - discount_pct), 2)
                revenue = round(units_sold * effective_price, 2)
                unit_cost = meta["price"] * (1.0 - meta["margin"])
                profit = round(revenue - (units_sold * unit_cost), 2)

                rows.append(
                    {
                        "date": dt.strftime("%Y-%m-%d"),
                        "region": region,
                        "category": cat,
                        "channel": channel,
                        "units_sold": units_sold,
                        "unit_price": effective_price,
                        "discount_pct": discount_pct,
                        "promo_flag": promo_flag,
                        "revenue": revenue,
                        "profit": profit,
                    }
                )

    df = pd.DataFrame(rows)

    # Inject minor realistic anomalies (missing values & duplicates) for ETL cleaning demo
    null_indices = rng.choice(df.index, size=35, replace=False)
    df.loc[null_indices[:20], "discount_pct"] = np.nan
    df.loc[null_indices[20:], "channel"] = np.nan
    dupes = df.sample(n=25, random_state=seed)
    df = pd.concat([df, dupes], ignore_index=True)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"Generated {len(df):,} rows -> {out.resolve()}")
    return df


if __name__ == "__main__":
    generate_sales_dataset()
