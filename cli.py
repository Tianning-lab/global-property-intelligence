"""
Cross-Market Property Intelligence — CLI
Usage:
    python cli.py dashboard                  # Quick overview of all markets
    python cli.py health                     # Market health scorecard
    python cli.py momentum                   # Price momentum rankings
    python cli.py cycles                     # Market cycle phases
    python cli.py report                     # Full 18-section Markdown report
    python cli.py compare uk fr sg           # Compare specific markets
    python cli.py hotspots uk nyc            # Top locations in specific markets
    python cli.py correlation                # Cross-market correlation matrix
    python cli.py volatility                 # Volatility ranking
    python cli.py arbitrage                  # Arbitrage signals (price vs momentum)
    python cli.py yoy uk fr                  # Year-over-year growth
    python cli.py seasonality uk fr          # Seasonality patterns
    python cli.py size                       # Market size ranking
    python cli.py dispersion                 # Price inequality analysis
    python cli.py psm                        # Price per sqm comparison
    python cli.py convergence                # Are markets converging or diverging?
    python cli.py fx                         # Currency sensitivity analysis
    python cli.py index                      # Price index (base 100)

Options:
    --start YYYY-MM-DD     Start date for analysis (default: 2020-01-01)
    --markets uk,fr,sg     Comma-separated market list (default: all)
    --verbose              Show loading progress
"""
import sys
import json
from datetime import datetime
from engine import CrossMarketEngine
from report import generate_report
from config import MARKETS, ALL_MARKET_KEYS


def parse_args():
    args = sys.argv[1:]
    command = args[0] if args else "dashboard"
    markets = None
    start_date = "2020-01-01"
    verbose = False
    extra = []

    i = 1
    while i < len(args):
        if args[i] == "--start" and i + 1 < len(args):
            start_date = args[i + 1]
            i += 2
        elif args[i] == "--markets" and i + 1 < len(args):
            markets = args[i + 1].split(",")
            i += 2
        elif args[i] == "--verbose" or args[i] == "-v":
            verbose = True
            i += 1
        elif not args[i].startswith("--"):
            extra.append(args[i])
            i += 1
        else:
            i += 1

    return command, markets, start_date, verbose, extra


def fmt_usd(v):
    if v >= 1_000_000_000:
        return f"${v/1_000_000_000:.1f}B"
    if v >= 1_000_000:
        return f"${v/1_000_000:.1f}M"
    return f"${v:,}"


def print_table(headers, rows, widths=None):
    """Simple table printer."""
    if not rows:
        print("  No data available.")
        return
    if not widths:
        widths = [max(len(str(h)), max(len(str(r[i])) for r in rows))
                  for i, h in enumerate(headers)]
    # Header
    hdr = " | ".join(str(h).ljust(w) for h, w in zip(headers, widths))
    print(f"  {hdr}")
    print(f"  {'-+-'.join('-' * w for w in widths)}")
    for row in rows:
        line = " | ".join(str(v).ljust(w) for v, w in zip(row, widths))
        print(f"  {line}")


def main():
    command, markets_filter, start_date, verbose, extra = parse_args()

    # For commands that take market args inline
    if extra and not markets_filter:
        # Check if extra args are market keys
        valid = [e for e in extra if e in ALL_MARKET_KEYS]
        if valid:
            markets_filter = valid

    print()
    print("=" * 70)
    print("  NWCA Cross-Market Property Intelligence Engine")
    print("=" * 70)
    print()

    engine = CrossMarketEngine(
        markets=markets_filter,
        start_date=start_date,
    )

    print(f"  Loading {len(engine.adapters)} markets...")
    engine.load(verbose=verbose)
    active = engine.active_markets
    print(f"  {len(active)} markets online: {', '.join(k.upper() for k in active)}")
    print()

    if not active:
        print("  ERROR: No markets loaded. Check database paths.")
        return

    # ── Route commands ───────────────────────────────────────────────────

    if command == "dashboard":
        d = engine.global_dashboard()
        print(f"  Total transactions: {d['total_transactions']:,}")
        print()
        headers = ["Market", "Currency", "Median (Local)", "Median (USD)", "Transactions"]
        rows = [
            (r["name"], r["currency"], f"{r['median_local']:,.0f}",
             fmt_usd(r["median_usd"]), f"{r['transactions']:,}")
            for r in d["price_table"]
        ]
        print_table(headers, rows)

    elif command == "health":
        health = engine.market_health()
        print("  Market Health Scorecard (0-100)")
        print()
        headers = ["Market", "Score", "Grade", "Price", "Volume", "Stability", "Liquidity"]
        rows = [
            (r["name"], r["health_score"], r["grade"],
             r["price_trend"], r["volume_trend"], r["stability"], r["liquidity"])
            for r in health
        ]
        print_table(headers, rows)

    elif command == "momentum":
        mom = engine.momentum()
        print("  Price Momentum Rankings")
        print()
        headers = ["Market", "Median (USD)", "3M", "6M", "12M"]
        rows = [
            (r["name"], fmt_usd(r["current_median_usd"]),
             f"{r['momentum_3m']:+.1f}%" if r['momentum_3m'] is not None else "N/A",
             f"{r['momentum_6m']:+.1f}%" if r['momentum_6m'] is not None else "N/A",
             f"{r['momentum_12m']:+.1f}%" if r['momentum_12m'] is not None else "N/A")
            for r in mom
        ]
        print_table(headers, rows)

    elif command == "cycles":
        cycles = engine.market_cycles()
        print("  Market Cycle Phases")
        print()
        headers = ["Market", "Phase", "Price Chg", "Vol Chg", "Avg Price (USD)"]
        rows = [
            (r["name"], r["phase"],
             f"{r['price_change_pct']:+.1f}%", f"{r['volume_change_pct']:+.1f}%",
             fmt_usd(r["avg_price_usd_6m"]))
            for r in cycles
        ]
        print_table(headers, rows)

    elif command == "volatility":
        vol = engine.volatility_ranking()
        print("  Volatility Ranking (lowest = most stable)")
        print()
        headers = ["Market", "Monthly Vol%", "Avg Chg%", "Sharpe-like", "Months"]
        rows = [
            (r["name"], f"{r['monthly_volatility_pct']:.2f}%",
             f"{r['avg_monthly_change_pct']:+.2f}%",
             f"{r['sharpe_like']:.3f}", r["months_analyzed"])
            for r in vol
        ]
        print_table(headers, rows)

    elif command == "size":
        size = engine.market_size()
        print("  Market Size (Last 12 Months)")
        print()
        headers = ["Market", "Total Value", "Transactions", "Avg Txn"]
        rows = [
            (r["name"], fmt_usd(r["total_value_usd_12m"]),
             f"{r['total_volume_12m']:,}", fmt_usd(r["avg_txn_usd"]))
            for r in size
        ]
        print_table(headers, rows)

    elif command == "correlation":
        corr = engine.correlation_matrix()
        matrix = corr.get("matrix", {})
        if matrix:
            keys = list(matrix.keys())
            print(f"  Correlation Matrix ({corr.get('months_used', 0)} months)")
            print()
            # Header
            hdr = "        " + "  ".join(f"{k.upper():>6}" for k in keys)
            print(f"  {hdr}")
            for k1 in keys:
                vals = []
                for k2 in keys:
                    v = matrix[k1].get(k2)
                    if k1 == k2:
                        vals.append(" 1.000")
                    elif v is None:
                        vals.append("   ---")
                    else:
                        vals.append(f"{v:6.3f}")
                print(f"  {k1.upper():>6}  {'  '.join(vals)}")

    elif command == "dispersion":
        disp = engine.price_dispersion()
        print("  Price Dispersion (higher spread = more inequality)")
        print()
        headers = ["Market", "P10 (USD)", "P50 (USD)", "P90 (USD)", "Spread"]
        rows = [
            (r["name"], fmt_usd(r["p10_usd"]), fmt_usd(r["p50_usd"]),
             fmt_usd(r["p90_usd"]),
             f"{r['spread_ratio']:.1f}x" if r.get("spread_ratio") else "N/A")
            for r in disp
        ]
        print_table(headers, rows)

    elif command == "psm":
        psm = engine.price_per_sqm_ranking()
        print("  Price per Square Meter (USD)")
        print()
        headers = ["Market", "USD/sqm", "USD/sqft", "Data Months"]
        rows = [
            (r["name"], f"${r['avg_usd_per_sqm']:,}",
             f"${r['avg_usd_per_sqft']:,}", r["months_with_data"])
            for r in psm
        ]
        print_table(headers, rows)

    elif command == "convergence":
        conv = engine.convergence()
        print(f"  Global Trend: {conv['trend']}")
        print()
        series = conv.get("series", [])[-12:]
        headers = ["Month", "CV", "Markets", "Avg Median (USD)"]
        rows = [
            (r["month"], f"{r['cv']:.4f}", r["markets_reporting"],
             fmt_usd(r["avg_median_usd"]))
            for r in series
        ]
        print_table(headers, rows)

    elif command == "arbitrage":
        arb = engine.arbitrage_opportunities()
        print("  Arbitrage Signals (momentum vs price/sqm)")
        print()
        headers = ["Market", "USD/sqm", "12M Momentum", "Score", "Signal"]
        rows = [
            (r["name"], f"${r['usd_per_sqm']:,}",
             f"{r['momentum_12m']:+.1f}%", r["arbitrage_score"], r["signal"])
            for r in arb
        ]
        print_table(headers, rows)

    elif command == "fx":
        fx = engine.currency_sensitivity()
        print("  Currency Sensitivity (10% USD strengthening)")
        print()
        headers = ["Market", "Currency", "Current (USD)", "Strong USD", "Impact"]
        rows = [
            (r["name"], r["currency"], fmt_usd(r["median_usd_current"]),
             fmt_usd(r["median_usd_if_strong_dollar"]),
             f"{r['usd_impact_pct']:+.1f}%")
            for r in fx
        ]
        print_table(headers, rows)

    elif command == "index":
        idx = engine.price_index()
        print("  Price Index (Base 100 = Jan 2020)")
        print()
        # Show last 6 months
        keys = list(idx.keys())
        if keys:
            months = sorted(set(s["month"] for series in idx.values() for s in series))[-6:]
            hdr = "  Month    " + "  ".join(f"{k.upper():>8}" for k in keys)
            print(hdr)
            for month in months:
                vals = []
                for k in keys:
                    lookup = {s["month"]: s["index"] for s in idx[k]}
                    v = lookup.get(month)
                    vals.append(f"{v:8.1f}" if v is not None else "     ---")
                print(f"  {month}  {'  '.join(vals)}")

    elif command == "yoy":
        yoy = engine.yoy_comparison()
        target = extra if extra else list(yoy.keys())
        for key in target:
            years = yoy.get(key, [])
            if not years:
                continue
            name = MARKETS[key].name if key in MARKETS else key
            print(f"  {name} — Year-over-Year Growth")
            print()
            headers = ["Year", "Volume", "Avg Price", "YoY"]
            rows = [
                (y["year"], f"{y['volume']:,}", f"{y['avg_price']:,}",
                 f"{y['yoy_pct']:+.1f}%" if y["yoy_pct"] is not None else "---")
                for y in years
            ]
            print_table(headers, rows)
            print()

    elif command == "seasonality":
        seas = engine.seasonality_comparison()
        target = extra if extra else list(seas.keys())
        for key in target:
            months = seas.get(key, [])
            if not months:
                continue
            name = MARKETS[key].name if key in MARKETS else key
            print(f"  {name} — Seasonality (3-year avg)")
            print()
            headers = ["Month", "Volume", "Index", "Avg Price"]
            rows = [
                (m["month"], f"{m['volume']:,}", f"{m['volume_index']:.0f}",
                 f"{m['avg_price']:,}")
                for m in months
            ]
            print_table(headers, rows)
            print()

    elif command == "hotspots":
        hot = engine.hotspots(n=10)
        target = extra if extra else list(hot.keys())
        for key in target:
            data = hot.get(key, {})
            if not data:
                continue
            name = MARKETS[key].name if key in MARKETS else key
            print(f"  {name} — Top 10 by Volume (since 2023)")
            print()
            headers = ["Location", "Volume", "Avg Price (USD)"]
            rows = [
                (r["location"], f"{r['volume']:,}", fmt_usd(r["avg_price_usd"]))
                for r in data.get("by_volume", [])
            ]
            print_table(headers, rows)
            print()
            print(f"  {name} — Top 10 by Price (since 2023)")
            print()
            rows = [
                (r["location"], f"{r['volume']:,}", fmt_usd(r["avg_price_usd"]))
                for r in data.get("by_price", [])
            ]
            print_table(headers, rows)
            print()

    elif command == "report":
        print("  Generating full 18-section report...")
        data = engine.full_report()
        filepath = generate_report(data, output_dir="reports")
        print(f"  Report saved to: {filepath}")

    elif command == "compare":
        if not extra:
            print("  Usage: python cli.py compare uk fr sg")
            return
        # Run key analytics for specified markets only
        print(f"  Comparing: {', '.join(k.upper() for k in extra)}")
        print()

        # Dashboard
        d = engine.global_dashboard()
        selected = [r for r in d["price_table"] if r["key"] in extra]
        headers = ["Market", "Median (USD)", "Transactions"]
        rows = [(r["name"], fmt_usd(r["median_usd"]), f"{r['transactions']:,}")
                for r in selected]
        print_table(headers, rows)
        print()

        # Momentum
        mom = engine.momentum()
        selected = [r for r in mom if r["market"] in extra]
        print("  Momentum:")
        headers = ["Market", "3M", "6M", "12M"]
        rows = [
            (r["name"],
             f"{r['momentum_3m']:+.1f}%" if r['momentum_3m'] is not None else "N/A",
             f"{r['momentum_6m']:+.1f}%" if r['momentum_6m'] is not None else "N/A",
             f"{r['momentum_12m']:+.1f}%" if r['momentum_12m'] is not None else "N/A")
            for r in selected
        ]
        print_table(headers, rows)
        print()

        # Cycles
        cyc = engine.market_cycles()
        selected = [r for r in cyc if r["market"] in extra]
        print("  Market Phase:")
        headers = ["Market", "Phase", "Price Chg", "Vol Chg"]
        rows = [(r["name"], r["phase"],
                 f"{r['price_change_pct']:+.1f}%", f"{r['volume_change_pct']:+.1f}%")
                for r in selected]
        print_table(headers, rows)

    else:
        print(f"  Unknown command: {command}")
        print()
        print("  Available commands:")
        print("    dashboard, health, momentum, cycles, volatility, size,")
        print("    correlation, dispersion, psm, convergence, arbitrage,")
        print("    fx, index, yoy, seasonality, hotspots, compare, report")

    print()
    engine.close()


if __name__ == "__main__":
    main()
