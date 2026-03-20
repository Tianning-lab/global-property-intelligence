"""
Global Property Market Intelligence -- Kaggle Starter Notebook
==============================================================

Analyzes residential property transactions across 11 international markets:
UK, France, Singapore, NYC, Chicago, Dubai, Miami, Philadelphia,
Connecticut, Ireland, and Taiwan.

Data source: Public government records (Land Registry, DVF, HDB, DOF, etc.)
Prepared by: New Way Capital Advisory (nwc-advisory.com)

To use: upload transactions_global.csv and markets_summary.csv to Kaggle,
then run this notebook. Only requires pandas (pre-installed on Kaggle).
"""

import pandas as pd
import numpy as np
from datetime import datetime

# %% [markdown]
# # Global Property Market Intelligence
# Comparing residential real estate across 11 markets on 4 continents,
# normalized to USD and sqm for apples-to-apples analysis.

# %% Load data
print("=" * 70)
print("LOADING DATA")
print("=" * 70)

import os
_dir = os.path.dirname(os.path.abspath(__file__))
_export = os.path.join(_dir, "export")
df = pd.read_csv(os.path.join(_export, "transactions_global.csv"), low_memory=False)
df["date"] = pd.to_datetime(df["date"], errors="coerce")
summary = pd.read_csv(os.path.join(_export, "markets_summary.csv"))

print(f"\nDataset: {len(df):,} transactions across {df['market'].nunique()} markets")
print(f"Date range: {df['date'].min().strftime('%Y-%m-%d')} to {df['date'].max().strftime('%Y-%m-%d')}")
print(f"Columns: {list(df.columns)}")

# Quick overview per market
print("\n--- Rows per market ---")
counts = df.groupby("market").size().sort_values(ascending=False)
for market, n in counts.items():
    print(f"  {market:>5s}: {n:>8,}")

# %% [markdown]
# ## 1. Price Per SQM Ranking (USD)
# Which cities are most expensive per square meter?
# Only markets with area data can be compared this way.

# %%
print("\n" + "=" * 70)
print("1. PRICE PER SQM RANKING (USD)")
print("=" * 70)

# Filter rows that have valid price_per_sqm_usd
has_area = df[df["price_per_sqm_usd"].notna() & (df["price_per_sqm_usd"] > 0)].copy()
print(f"\n{len(has_area):,} of {len(df):,} rows have area data ({100*len(has_area)/len(df):.1f}%)")

if len(has_area) > 0:
    # Recent data only (last 2 years) for current pricing
    recent = has_area[has_area["date"] >= "2024-01-01"]
    if len(recent) < 1000:
        recent = has_area[has_area["date"] >= "2022-01-01"]

    ranking = recent.groupby("market")["price_per_sqm_usd"].agg(
        median="median", mean="mean", p25=lambda x: x.quantile(0.25), p75=lambda x: x.quantile(0.75), count="count"
    ).sort_values("median", ascending=False)

    print(f"\nRecent transactions (since {recent['date'].min().strftime('%Y-%m-%d')}):\n")
    print(f"{'Market':>8s} | {'Median $/sqm':>13s} | {'Mean $/sqm':>11s} | {'IQR Low':>8s} | {'IQR High':>9s} | {'Count':>7s}")
    print("-" * 70)
    for market, row in ranking.iterrows():
        print(f"{market:>8s} | ${row['median']:>11,.0f} | ${row['mean']:>9,.0f} | "
              f"${row['p25']:>6,.0f} | ${row['p75']:>7,.0f} | {int(row['count']):>7,}")

    print("\nInsight: Markets with area data show wide variation in price density.")
    print("Singapore HDB (public housing) is not directly comparable to")
    print("NYC condos -- property type matters as much as location.")

# %% [markdown]
# ## 2. Year-over-Year Price Growth (2020-2025)
# How have median prices moved since 2020 across markets?

# %%
print("\n" + "=" * 70)
print("2. YEAR-OVER-YEAR PRICE GROWTH (2020-2025)")
print("=" * 70)

df["year"] = df["date"].dt.year
yearly = df[df["year"].between(2020, 2025)].groupby(
    ["market", "year"]
)["price_usd"].median().unstack(fill_value=0)

print(f"\nMedian sale price (USD) by year:\n")
header = f"{'Market':>8s}"
for y in sorted(yearly.columns):
    header += f" | {int(y):>10d}"
header += f" | {'Growth':>8s}"
# Compute total growth 2020 -> latest
print(header)
print("-" * len(header))

for market in yearly.index:
    row_str = f"{market:>8s}"
    first_val = None
    last_val = None
    for y in sorted(yearly.columns):
        val = yearly.loc[market, y]
        if val > 0:
            row_str += f" | ${val:>9,.0f}"
            if first_val is None:
                first_val = val
            last_val = val
        else:
            row_str += f" | {'N/A':>10s}"
    # Growth
    if first_val and last_val and first_val > 0:
        growth = (last_val / first_val - 1) * 100
        row_str += f" | {growth:>+7.1f}%"
    else:
        row_str += f" | {'N/A':>8s}"
    print(row_str)

print("\nInsight: Post-COVID price surges varied dramatically by market.")
print("Dubai and Singapore saw sustained growth; US markets had mixed")
print("trajectories depending on local supply/demand dynamics.")

# %% [markdown]
# ## 3. Market Cycle Classification
# Classify each market by recent momentum: booming, stable, cooling, or correcting.

# %%
print("\n" + "=" * 70)
print("3. MARKET CYCLE CLASSIFICATION")
print("=" * 70)

# Compare last 12 months vs prior 12 months
df["month"] = df["date"].dt.to_period("M")
latest_date = df["date"].max()
cutoff_recent = latest_date - pd.DateOffset(months=12)
cutoff_prior = cutoff_recent - pd.DateOffset(months=12)

recent_med = df[df["date"] >= cutoff_recent].groupby("market")["price_usd"].median()
prior_med = df[(df["date"] >= cutoff_prior) & (df["date"] < cutoff_recent)].groupby("market")["price_usd"].median()

momentum = ((recent_med - prior_med) / prior_med * 100).dropna().sort_values(ascending=False)

def classify_cycle(pct):
    if pct > 10:
        return "BOOMING"
    elif pct > 2:
        return "GROWING"
    elif pct > -2:
        return "STABLE"
    elif pct > -10:
        return "COOLING"
    else:
        return "CORRECTING"

print(f"\n12-month price momentum (median USD, YoY):\n")
print(f"{'Market':>8s} | {'YoY Change':>11s} | {'Cycle':>12s} | {'Recent Median':>14s} | {'Prior Median':>13s}")
print("-" * 70)
for market, pct in momentum.items():
    cycle = classify_cycle(pct)
    r = recent_med.get(market, 0)
    p = prior_med.get(market, 0)
    print(f"{market:>8s} | {pct:>+10.1f}% | {cycle:>12s} | ${r:>13,.0f} | ${p:>12,.0f}")

print("\nInsight: Cycle classification helps identify relative value.")
print("Markets in COOLING phase may present entry opportunities,")
print("while BOOMING markets may be nearing peak pricing.")

# %% [markdown]
# ## 4. Cross-Market Correlation (Simplified)
# Do markets move together? Using annual median price changes.

# %%
print("\n" + "=" * 70)
print("4. CROSS-MARKET CORRELATION (ANNUAL MEDIANS)")
print("=" * 70)

# Build annual median price matrix and compute YoY changes
annual = df[df["year"].between(2018, 2025)].groupby(
    ["market", "year"]
)["price_usd"].median().unstack()

# YoY percentage change
annual_pct = annual.pct_change(axis=1) * 100

# Only markets with at least 3 years of data
valid_markets = annual_pct.dropna(thresh=3).index.tolist()
changes = annual_pct.loc[valid_markets].T.dropna(how="all")

if len(valid_markets) >= 2:
    corr = changes.corr()
    print(f"\nCorrelation matrix ({len(valid_markets)} markets with 3+ years of data):\n")

    # Print header
    header = f"{'':>8s}"
    for m in corr.columns:
        header += f" | {m:>6s}"
    print(header)
    print("-" * len(header))

    for m1 in corr.index:
        row_str = f"{m1:>8s}"
        for m2 in corr.columns:
            val = corr.loc[m1, m2]
            if pd.isna(val):
                row_str += f" | {'N/A':>6s}"
            else:
                row_str += f" | {val:>6.2f}"
        print(row_str)

    # Find most/least correlated pairs
    pairs = []
    for i, m1 in enumerate(corr.index):
        for j, m2 in enumerate(corr.columns):
            if i < j and not pd.isna(corr.loc[m1, m2]):
                pairs.append((m1, m2, corr.loc[m1, m2]))

    if pairs:
        pairs.sort(key=lambda x: x[2], reverse=True)
        print(f"\nMost correlated:  {pairs[0][0]} & {pairs[0][1]} (r={pairs[0][2]:.2f})")
        print(f"Least correlated: {pairs[-1][0]} & {pairs[-1][1]} (r={pairs[-1][2]:.2f})")

    print("\nInsight: Low correlation between markets suggests diversification")
    print("benefits. A portfolio spread across uncorrelated markets reduces")
    print("overall volatility.")

# %% [markdown]
# ## 5. Seasonality Patterns
# Which months see the most transactions? Price premiums by season?

# %%
print("\n" + "=" * 70)
print("5. SEASONALITY PATTERNS")
print("=" * 70)

df["month_num"] = df["date"].dt.month
month_names = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
               7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"}

# Volume seasonality: which months have most sales?
vol_by_month = df.groupby(["market", "month_num"]).size().unstack(fill_value=0)
# Normalize to percentage of annual volume
vol_pct = vol_by_month.div(vol_by_month.sum(axis=1), axis=0) * 100

# Price seasonality: median price by month relative to annual median
price_by_month = df.groupby(["market", "month_num"])["price_usd"].median().unstack()
annual_median = df.groupby("market")["price_usd"].median()
price_idx = price_by_month.div(annual_median, axis=0) * 100  # 100 = average

# Show top markets
top_markets = counts.head(6).index.tolist()

print(f"\nVolume seasonality (% of annual sales by month):\n")
header = f"{'Market':>8s}"
for m in range(1, 13):
    header += f" | {month_names[m]:>4s}"
print(header)
print("-" * len(header))
for market in top_markets:
    if market in vol_pct.index:
        row_str = f"{market:>8s}"
        for m in range(1, 13):
            val = vol_pct.loc[market, m] if m in vol_pct.columns else 0
            row_str += f" | {val:>3.0f}%"
        print(row_str)

print(f"\nPrice index by month (100 = annual median):\n")
print(header)
print("-" * len(header))
for market in top_markets:
    if market in price_idx.index:
        row_str = f"{market:>8s}"
        for m in range(1, 13):
            val = price_idx.loc[market, m] if m in price_idx.columns else 100
            if pd.isna(val):
                row_str += f" | {'N/A':>4s}"
            else:
                row_str += f" | {val:>3.0f}%"
        print(row_str)

# Find peak/trough months
print("\nPeak and trough months:")
for market in top_markets:
    if market in vol_pct.index:
        peak_m = vol_pct.loc[market].idxmax()
        trough_m = vol_pct.loc[market].idxmin()
        peak_pct = vol_pct.loc[market, peak_m]
        trough_pct = vol_pct.loc[market, trough_m]
        print(f"  {market:>5s}: Peak={month_names.get(peak_m, '?')} ({peak_pct:.1f}%), "
              f"Trough={month_names.get(trough_m, '?')} ({trough_pct:.1f}%)")

print("\nInsight: Most Western markets show spring/summer peaks and")
print("winter troughs. Asian markets may follow different calendars")
print("(Chinese New Year effect in Singapore/Taiwan).")

# %% [markdown]
# ## 6. Arbitrage Scoring
# Which markets offer the best value relative to their peers?
# Score based on: price level, momentum, and price density.

# %%
print("\n" + "=" * 70)
print("6. ARBITRAGE / RELATIVE VALUE SCORING")
print("=" * 70)

# Build scoring dataframe from recent data
score_data = []

for market in df["market"].unique():
    mdf = df[df["market"] == market]
    recent_mdf = mdf[mdf["date"] >= cutoff_recent]
    if len(recent_mdf) < 50:
        continue

    med_price = recent_mdf["price_usd"].median()
    med_psqm = recent_mdf["price_per_sqm_usd"].dropna().median() if recent_mdf["price_per_sqm_usd"].notna().any() else None

    # Momentum (YoY)
    mom = momentum.get(market, None)

    # Volume (transaction count in last 12 months)
    vol = len(recent_mdf)

    score_data.append({
        "market": market,
        "median_price_usd": med_price,
        "median_psqm_usd": med_psqm,
        "yoy_momentum_pct": mom,
        "recent_volume": vol,
    })

sdf = pd.DataFrame(score_data)

if len(sdf) > 1:
    # Normalize each metric to 0-100 percentile rank
    # Lower price = higher value score (inverted)
    sdf["price_rank"] = sdf["median_price_usd"].rank(pct=True)
    sdf["value_score"] = (1 - sdf["price_rank"]) * 40  # 40 pts max: cheaper = better

    # Momentum: moderate growth is best (0-5% ideal), extreme = risky
    def momentum_score(pct):
        if pd.isna(pct):
            return 10
        if 0 <= pct <= 5:
            return 30
        elif -5 <= pct < 0 or 5 < pct <= 10:
            return 20
        elif -10 <= pct < -5 or 10 < pct <= 15:
            return 10
        else:
            return 0

    sdf["momentum_score"] = sdf["yoy_momentum_pct"].apply(momentum_score)

    # Volume: higher liquidity = better
    sdf["vol_rank"] = sdf["recent_volume"].rank(pct=True)
    sdf["liquidity_score"] = sdf["vol_rank"] * 30  # 30 pts max

    # Total
    sdf["total_score"] = sdf["value_score"] + sdf["momentum_score"] + sdf["liquidity_score"]
    sdf = sdf.sort_values("total_score", ascending=False)

    print(f"\nRelative value scores (higher = more attractive):\n")
    print(f"{'Market':>8s} | {'Score':>6s} | {'Value':>6s} | {'Momentum':>9s} | {'Liquidity':>10s} | "
          f"{'Med Price':>10s} | {'YoY':>7s}")
    print("-" * 80)
    for _, row in sdf.iterrows():
        yoy_str = f"{row['yoy_momentum_pct']:>+6.1f}%" if pd.notna(row["yoy_momentum_pct"]) else "   N/A"
        print(f"{row['market']:>8s} | {row['total_score']:>5.1f} | {row['value_score']:>5.1f} | "
              f"{row['momentum_score']:>8.0f} | {row['liquidity_score']:>9.1f} | "
              f"${row['median_price_usd']:>9,.0f} | {yoy_str}")

    print("\nScoring methodology:")
    print("  Value (40 pts):     Lower median price = higher score")
    print("  Momentum (30 pts):  Moderate growth (0-5% YoY) = highest score")
    print("  Liquidity (30 pts): Higher transaction volume = higher score")
    print("\nInsight: This is a simplified relative-value framework.")
    print("Real arbitrage requires adjusting for property type, size,")
    print("local regulations, tax, and currency risk.")

# %% [markdown]
# ## Summary Statistics

# %%
print("\n" + "=" * 70)
print("SUMMARY")
print("=" * 70)

print("\nMarkets summary table:\n")
print(summary.to_string(index=False))

print(f"\n--- Dataset stats ---")
print(f"  Total transactions: {len(df):,}")
print(f"  Markets: {df['market'].nunique()}")
print(f"  Date range: {df['date'].min().strftime('%Y-%m-%d')} to {df['date'].max().strftime('%Y-%m-%d')}")
print(f"  Rows with area data: {df['area_sqm'].notna().sum():,} ({100*df['area_sqm'].notna().sum()/len(df):.1f}%)")
print(f"  Rows with lat/lon: {df['latitude'].notna().sum():,} ({100*df['latitude'].notna().sum()/len(df):.1f}%)")
print(f"  Property types: {df['property_type'].nunique()}")

print("\n--- Currency breakdown ---")
for curr in df["currency"].unique():
    n = len(df[df["currency"] == curr])
    print(f"  {curr}: {n:,} transactions")

# Clean up temp columns
print("\nDone. See individual sections above for detailed analysis.")
