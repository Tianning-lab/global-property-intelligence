"""
Cross-Market Property Intelligence — Report Generator
Produces branded Markdown reports from engine analytics.
"""
import os
from datetime import datetime
from config import MARKETS


def generate_report(data: dict, output_dir: str = "reports") -> str:
    """Generate a comprehensive Markdown report from full_report() data."""
    os.makedirs(output_dir, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    filename = f"cross_market_intelligence_{today}.md"
    filepath = os.path.join(output_dir, filename)

    lines = []
    L = lines.append

    # ── Cover ────────────────────────────────────────────────────────────────

    L(f"# Cross-Market Property Intelligence Report")
    L(f"**Date:** {today}  ")
    L(f"**Produced by:** New Way Capital Advisory  ")
    L(f"**Markets:** {data['dashboard']['markets_online']}  ")
    L(f"**Total Transactions Analyzed:** {data['dashboard']['total_transactions']:,}")
    L("")

    # ── Table of Contents ────────────────────────────────────────────────────

    L("## Table of Contents")
    sections = [
        "1. Global Dashboard",
        "2. Market Health Scorecard",
        "3. Price Momentum Rankings",
        "4. Market Cycle Phases",
        "5. Volume Velocity",
        "6. Price Dispersion & Inequality",
        "7. Volatility Analysis",
        "8. Market Size Rankings",
        "9. Price per SQM Comparison",
        "10. Year-over-Year Growth",
        "11. Cross-Market Correlation",
        "12. Market Convergence/Divergence",
        "13. Regional Aggregation",
        "14. Property Type Premiums",
        "15. Seasonality Patterns",
        "16. Arbitrage Signals",
        "17. Currency Sensitivity",
        "18. Price Index (Base 100)",
    ]
    for s in sections:
        L(f"- {s}")
    L("")

    # ── 1. Global Dashboard ──────────────────────────────────────────────────

    L("---")
    L("## 1. Global Dashboard")
    L("")
    L("| Market | Currency | Median (Local) | Median (USD) | Transactions | Date Range |")
    L("|--------|----------|---------------:|-------------:|-------------:|------------|")
    for row in data["dashboard"]["price_table"]:
        L(f"| **{row['name']}** | {row['currency']} | "
          f"{row['median_local']:,.0f} | ${row['median_usd']:,} | "
          f"{row['transactions']:,} | {row['date_range']} |")
    L("")

    # ── 2. Market Health ─────────────────────────────────────────────────────

    L("---")
    L("## 2. Market Health Scorecard")
    L("")
    L("Composite score (0-100) based on price trend, volume, stability, and liquidity.")
    L("")
    L("| Market | Score | Grade | Price Trend | Volume | Stability | Liquidity |")
    L("|--------|------:|:-----:|------------:|-------:|----------:|----------:|")
    for row in data.get("market_health", []):
        L(f"| **{row['name']}** | {row['health_score']} | **{row['grade']}** | "
          f"{row['price_trend']} | {row['volume_trend']} | "
          f"{row['stability']} | {row['liquidity']} |")
    L("")

    # ── 3. Momentum ──────────────────────────────────────────────────────────

    L("---")
    L("## 3. Price Momentum Rankings")
    L("")
    L("| Market | Current Median (USD) | 3M | 6M | 12M | Monthly Vol |")
    L("|--------|---------------------:|---:|---:|----:|------------:|")
    for row in data.get("momentum", []):
        m3 = f"{row['momentum_3m']:+.1f}%" if row['momentum_3m'] is not None else "N/A"
        m6 = f"{row['momentum_6m']:+.1f}%" if row['momentum_6m'] is not None else "N/A"
        m12 = f"{row['momentum_12m']:+.1f}%" if row['momentum_12m'] is not None else "N/A"
        L(f"| **{row['name']}** | ${row['current_median_usd']:,} | "
          f"{m3} | {m6} | {m12} | {row['volume_latest']:,} |")
    L("")

    # ── 4. Market Cycles ─────────────────────────────────────────────────────

    L("---")
    L("## 4. Market Cycle Phases")
    L("")
    L("| Market | Phase | Price Change (6m) | Volume Change (6m) | Avg Price (USD) |")
    L("|--------|:-----:|------------------:|-------------------:|----------------:|")
    for row in data.get("market_cycles", []):
        emoji = {"BOOM": "UP", "SLOWDOWN": "SLOW", "CORRECTION": "DOWN", "RECOVERY": "REC"}
        L(f"| **{row['name']}** | **{row['phase']}** | "
          f"{row['price_change_pct']:+.1f}% | {row['volume_change_pct']:+.1f}% | "
          f"${row['avg_price_usd_6m']:,} |")
    L("")

    # ── 5. Volume Velocity ───────────────────────────────────────────────────

    L("---")
    L("## 5. Volume Velocity")
    L("")
    L("| Market | Avg Monthly | Recent 6M Avg | vs Historical | Acceleration | Annualized |")
    L("|--------|------------:|--------------:|--------------:|:------------:|-----------:|")
    for row in data.get("volume_velocity", []):
        L(f"| **{row['name']}** | {row['avg_monthly_vol']:,} | "
          f"{row['recent_6m_avg']:,} | {row['vs_historical_pct']:+.1f}% | "
          f"**{row['acceleration']}** | {row['annualized_vol']:,} |")
    L("")

    # ── 6. Price Dispersion ──────────────────────────────────────────────────

    L("---")
    L("## 6. Price Dispersion & Inequality")
    L("")
    L("| Market | P10 (USD) | P25 | P50 (Median) | P75 | P90 | Spread Ratio |")
    L("|--------|----------:|----:|-------------:|----:|----:|-------------:|")
    for row in data.get("price_dispersion", []):
        sr = f"{row['spread_ratio']:.1f}x" if row.get("spread_ratio") else "N/A"
        L(f"| **{row['name']}** | ${row['p10_usd']:,} | ${row['p25_usd']:,} | "
          f"${row['p50_usd']:,} | ${row['p75_usd']:,} | ${row['p90_usd']:,} | {sr} |")
    L("")

    # ── 7. Volatility ───────────────────────────────────────────────────────

    L("---")
    L("## 7. Volatility Analysis")
    L("")
    L("Monthly price volatility (lower = more stable). Sharpe-like = return/risk ratio.")
    L("")
    L("| Market | Monthly Volatility | Avg Monthly Change | Sharpe-like | Months |")
    L("|--------|-------------------:|-------------------:|------------:|-------:|")
    for row in data.get("volatility", []):
        L(f"| **{row['name']}** | {row['monthly_volatility_pct']:.2f}% | "
          f"{row['avg_monthly_change_pct']:+.2f}% | "
          f"{row['sharpe_like']:.3f} | {row['months_analyzed']} |")
    L("")

    # ── 8. Market Size ───────────────────────────────────────────────────────

    L("---")
    L("## 8. Market Size Rankings (Last 12 Months)")
    L("")
    L("| Market | Total Value (USD) | Transactions | Avg Transaction (USD) |")
    L("|--------|------------------:|-------------:|----------------------:|")
    for row in data.get("market_size", []):
        tv = row['total_value_usd_12m']
        if tv > 1_000_000_000:
            tv_str = f"${tv/1_000_000_000:.1f}B"
        elif tv > 1_000_000:
            tv_str = f"${tv/1_000_000:.1f}M"
        else:
            tv_str = f"${tv:,}"
        L(f"| **{row['name']}** | {tv_str} | "
          f"{row['total_volume_12m']:,} | ${row['avg_txn_usd']:,} |")
    L("")

    # ── 9. Price per SQM ─────────────────────────────────────────────────────

    L("---")
    L("## 9. Price per SQM Comparison")
    L("")
    psm = data.get("price_per_sqm", [])
    if psm:
        L("Markets with area data — the true cost of living space.")
        L("")
        L("| Market | USD/sqm | USD/sqft | Months with Data |")
        L("|--------|--------:|---------:|-----------------:|")
        for row in psm:
            L(f"| **{row['name']}** | ${row['avg_usd_per_sqm']:,} | "
              f"${row['avg_usd_per_sqft']:,} | {row['months_with_data']} |")
    else:
        L("*No markets with area data available.*")
    L("")

    # ── 10. YoY Growth ───────────────────────────────────────────────────────

    L("---")
    L("## 10. Year-over-Year Growth")
    L("")
    yoy = data.get("yoy_growth", {})
    for key, years in yoy.items():
        if not years:
            continue
        name = MARKETS[key].name if key in MARKETS else key
        L(f"### {name}")
        L("")
        L("| Year | Volume | Avg Price | YoY Change |")
        L("|------|-------:|----------:|-----------:|")
        for y in years:
            yoy_str = f"{y['yoy_pct']:+.1f}%" if y["yoy_pct"] is not None else "---"
            L(f"| {y['year']} | {y['volume']:,} | {y['avg_price']:,} | {yoy_str} |")
        L("")

    # ── 11. Correlation ──────────────────────────────────────────────────────

    L("---")
    L("## 11. Cross-Market Correlation Matrix")
    L("")
    corr = data.get("correlation", {})
    matrix = corr.get("matrix", {})
    if matrix:
        keys = list(matrix.keys())
        header = "| | " + " | ".join(k.upper() for k in keys) + " |"
        sep = "|---|" + "|".join("---:" for _ in keys) + "|"
        L(header)
        L(sep)
        for k1 in keys:
            vals = []
            for k2 in keys:
                v = matrix[k1].get(k2)
                if v is None:
                    vals.append("---")
                elif k1 == k2:
                    vals.append("1.000")
                else:
                    vals.append(f"{v:.3f}")
            L(f"| **{k1.upper()}** | " + " | ".join(vals) + " |")
        L("")
        L(f"*Based on {corr.get('months_used', 0)} months of data.*")
    L("")

    # ── 12. Convergence ──────────────────────────────────────────────────────

    L("---")
    L("## 12. Market Convergence/Divergence")
    L("")
    conv = data.get("convergence", {})
    trend = conv.get("trend", "N/A")
    L(f"**Global Trend:** {trend}")
    L("")
    series = conv.get("series", [])
    if series:
        L("| Month | Coefficient of Variation | Markets Reporting | Avg Median (USD) |")
        L("|-------|-------------------------:|------------------:|-----------------:|")
        # Show last 12 entries
        for r in series[-12:]:
            L(f"| {r['month']} | {r['cv']:.4f} | "
              f"{r['markets_reporting']} | ${r['avg_median_usd']:,} |")
    L("")

    # ── 13. Regional ─────────────────────────────────────────────────────────

    L("---")
    L("## 13. Regional Aggregation")
    L("")
    L("| Region | Markets | Count | Total Transactions | Avg Median (USD) |")
    L("|--------|---------|------:|-------------------:|-----------------:|")
    for row in data.get("regional", []):
        mkts = ", ".join(k.upper() for k in row["markets"])
        L(f"| **{row['region'].title()}** | {mkts} | {row['market_count']} | "
          f"{row['total_transactions']:,} | ${row['avg_median_usd']:,} |")
    L("")

    # ── 14. Type Premium ─────────────────────────────────────────────────────

    L("---")
    L("## 14. Property Type Premiums")
    L("")
    tp = data.get("type_premium", {})
    for key, types in tp.items():
        if not types:
            continue
        name = MARKETS[key].name if key in MARKETS else key
        L(f"### {name}")
        L("")
        L("| Type | Volume | Share | Avg Price (Local) | Avg Price (USD) |")
        L("|------|-------:|------:|------------------:|----------------:|")
        for t in types[:8]:
            L(f"| {t['type']} | {t['volume']:,} | {t['pct']}% | "
              f"{t['avg_price_local']:,} | ${t['avg_price_usd']:,} |")
        L("")

    # ── 15. Seasonality ──────────────────────────────────────────────────────

    L("---")
    L("## 15. Seasonality Patterns")
    L("")
    seas = data.get("seasonality", {})
    for key, months in seas.items():
        if not months:
            continue
        name = MARKETS[key].name if key in MARKETS else key
        L(f"### {name}")
        L("")
        L("| Month | Volume | Volume Index | Avg Price |")
        L("|-------|-------:|------------:|----------:|")
        for m in months:
            bar = "+" * max(1, int(m["volume_index"] / 10))
            L(f"| {m['month']} | {m['volume']:,} | {m['volume_index']} | "
              f"{m['avg_price']:,} |")
        L("")

    # ── 16. Arbitrage ────────────────────────────────────────────────────────

    L("---")
    L("## 16. Arbitrage Signals")
    L("")
    arb = data.get("arbitrage", [])
    if arb:
        L("High momentum + low price/sqm = potential opportunity.")
        L("")
        L("| Market | USD/sqm | 12M Momentum | Score | Signal |")
        L("|--------|--------:|-------------:|------:|:------:|")
        for row in arb:
            L(f"| **{row['name']}** | ${row['usd_per_sqm']:,} | "
              f"{row['momentum_12m']:+.1f}% | {row['arbitrage_score']} | "
              f"**{row['signal']}** |")
    L("")

    # ── 17. Currency ─────────────────────────────────────────────────────────

    L("---")
    L("## 17. Currency Sensitivity")
    L("")
    L("Impact of a hypothetical 10% USD strengthening on property values.")
    L("")
    L("| Market | Currency | Median (USD) | If +10% USD | Impact |")
    L("|--------|----------|-------------:|------------:|-------:|")
    for row in data.get("currency_sensitivity", []):
        L(f"| **{row['name']}** | {row['currency']} | "
          f"${row['median_usd_current']:,} | "
          f"${row['median_usd_if_strong_dollar']:,} | "
          f"{row['usd_impact_pct']:+.1f}% |")
    L("")

    # ── 18. Price Index ──────────────────────────────────────────────────────

    L("---")
    L("## 18. Price Index (Base 100 = Jan 2020)")
    L("")
    idx = data.get("price_index", {})
    if idx:
        # Show last 12 months for all markets in one table
        all_months = set()
        for series in idx.values():
            for s in series[-12:]:
                all_months.add(s["month"])
        months_sorted = sorted(all_months)[-12:]
        keys = list(idx.keys())

        header = "| Month | " + " | ".join(k.upper() for k in keys) + " |"
        sep = "|-------|" + "|".join("---:" for _ in keys) + "|"
        L(header)
        L(sep)

        for month in months_sorted:
            vals = []
            for k in keys:
                lookup = {s["month"]: s["index"] for s in idx[k]}
                v = lookup.get(month)
                vals.append(f"{v:.1f}" if v is not None else "---")
            L(f"| {month} | " + " | ".join(vals) + " |")
    L("")

    # ── Footer ───────────────────────────────────────────────────────────────

    L("---")
    L("")
    L("*This report was generated automatically by the NWCA Cross-Market Property Intelligence Engine.*  ")
    L(f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Data as of latest available per market.*  ")
    L("*All USD conversions use approximate spot rates. Not investment advice.*")

    # Write file
    content = "\n".join(lines)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

    return filepath
