"""
Export all local SQLite property databases to clean, normalized CSVs for Kaggle.

Outputs (in export/ subdirectory):
  - transactions_{market}.csv   per-market normalized CSVs
  - transactions_global.csv     combined (sampled 100K per market max)
  - markets_summary.csv         one row per market with stats

Unified columns:
  market, date, price_local, currency, price_usd, property_type,
  location, location2, area_sqm, price_per_sqm_usd, latitude, longitude
"""

import csv
import os
import sqlite3
import statistics
import sys

# ── Import config from sibling module ────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import MARKETS, FX_TO_USD, SQFT_TO_SQM

EXPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "export")
GLOBAL_SAMPLE_PER_MARKET = 100_000

UNIFIED_COLUMNS = [
    "market", "date", "price_local", "currency", "price_usd",
    "property_type", "location", "location2",
    "area_sqm", "price_per_sqm_usd", "latitude", "longitude",
]


def find_db(mc):
    """Find a local DB file: check local_dir/data/db_name, then local_dir/db_name."""
    candidates = [
        os.path.join(mc.local_dir, "data", mc.db_name),
        os.path.join(mc.local_dir, mc.db_name),
    ]
    for p in candidates:
        if os.path.exists(p) and os.path.getsize(p) > 0:
            return p
    return None


def get_available_columns(conn, table):
    """Return set of column names in the table."""
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {r[1] for r in rows}


def build_query(mc, available_cols):
    """Build a SELECT query mapping DB columns to unified schema."""
    cols = []
    # date
    cols.append(f"{mc.col_date} AS date")
    # price
    cols.append(f"{mc.col_price} AS price_local")
    # property type
    cols.append(f"{mc.col_type} AS property_type")
    # location
    cols.append(f"{mc.col_location} AS location")
    # location2
    loc2 = mc.col_location2 if mc.col_location2 and mc.col_location2 in available_cols else f"'{mc.key}'"
    cols.append(f"{loc2} AS location2")
    # area
    if mc.col_area and mc.col_area in available_cols:
        cols.append(f"{mc.col_area} AS area_raw")
    else:
        cols.append("NULL AS area_raw")
    # lat/lon
    if mc.col_lat in available_cols:
        cols.append(f"{mc.col_lat} AS latitude")
    else:
        cols.append("NULL AS latitude")
    if mc.col_lon in available_cols:
        cols.append(f"{mc.col_lon} AS longitude")
    else:
        cols.append("NULL AS longitude")

    where_parts = []
    # residential filter
    if mc.residential_filter and mc.residential_filter != "1=1":
        where_parts.append(f"({mc.residential_filter})")
    # min price
    if mc.min_price > 0:
        where_parts.append(f"{mc.col_price} >= {mc.min_price}")
    # null price
    where_parts.append(f"{mc.col_price} IS NOT NULL")
    # null date
    where_parts.append(f"{mc.col_date} IS NOT NULL")

    where_clause = " AND ".join(where_parts) if where_parts else "1=1"

    sql = f"SELECT {', '.join(cols)} FROM {mc.table} WHERE {where_clause}"
    return sql


def convert_area(raw_area, area_unit):
    """Convert area to sqm."""
    if raw_area is None or raw_area == "" or raw_area == 0:
        return None
    try:
        val = float(raw_area)
    except (ValueError, TypeError):
        return None
    if val <= 0:
        return None
    if area_unit == "sqm":
        return round(val, 2)
    elif area_unit == "sqft":
        return round(val * SQFT_TO_SQM, 2)
    elif area_unit == "ping":
        return round(val * 3.3058, 2)
    return None


def export_market(mc):
    """Export a single market to CSV. Returns (path, row_count, prices_local, prices_usd, dates) or None."""
    db_path = find_db(mc)
    if not db_path:
        print(f"  [{mc.key.upper()}] No local DB found -- skipping")
        return None

    size_gb = os.path.getsize(db_path) / (1024 ** 3)
    print(f"  [{mc.key.upper()}] Found DB: {db_path} ({size_gb:.2f} GB)")

    try:
        conn = sqlite3.connect(db_path)
        available_cols = get_available_columns(conn, mc.table)
    except Exception as e:
        print(f"  [{mc.key.upper()}] DB error: {e} -- skipping")
        return None
    sql = build_query(mc, available_cols)

    fx_rate = FX_TO_USD.get(mc.currency, 1.0)
    out_path = os.path.join(EXPORT_DIR, f"transactions_{mc.key}.csv")

    row_count = 0
    prices_local = []
    prices_usd = []
    dates = []

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(UNIFIED_COLUMNS)

        cursor = conn.execute(sql)
        while True:
            rows = cursor.fetchmany(50_000)
            if not rows:
                break
            for row in rows:
                date_val = row[0]
                price_local = row[1]
                prop_type = row[2]
                location = row[3]
                location2 = row[4]
                area_raw = row[5]
                lat = row[6]
                lon = row[7]

                # Convert price
                try:
                    price_local_f = float(price_local)
                except (TypeError, ValueError):
                    continue
                price_usd = round(price_local_f * fx_rate, 2)

                # Convert area
                area_sqm = convert_area(area_raw, mc.area_unit)

                # Price per sqm USD
                price_per_sqm_usd = None
                if area_sqm and area_sqm > 0:
                    price_per_sqm_usd = round(price_usd / area_sqm, 2)

                # Clean lat/lon
                try:
                    lat_f = float(lat) if lat is not None else None
                except (ValueError, TypeError):
                    lat_f = None
                try:
                    lon_f = float(lon) if lon is not None else None
                except (ValueError, TypeError):
                    lon_f = None

                writer.writerow([
                    mc.key,
                    date_val,
                    round(price_local_f, 2),
                    mc.currency,
                    price_usd,
                    prop_type,
                    location,
                    location2,
                    area_sqm if area_sqm else "",
                    price_per_sqm_usd if price_per_sqm_usd else "",
                    lat_f if lat_f else "",
                    lon_f if lon_f else "",
                ])
                row_count += 1
                prices_local.append(price_local_f)
                prices_usd.append(price_usd)
                if date_val:
                    dates.append(str(date_val))

    conn.close()
    print(f"  [{mc.key.upper()}] Exported {row_count:,} rows -> {out_path}")
    return out_path, row_count, prices_local, prices_usd, dates


def build_global_csv(market_files):
    """Merge per-market CSVs into one global file, sampling 100K per market."""
    out_path = os.path.join(EXPORT_DIR, "transactions_global.csv")
    total = 0

    with open(out_path, "w", newline="", encoding="utf-8") as fout:
        writer = csv.writer(fout)
        writer.writerow(UNIFIED_COLUMNS)

        for market_key, csv_path in market_files:
            count = 0
            # Count lines first (minus header)
            with open(csv_path, "r", encoding="utf-8") as fin:
                line_count = sum(1 for _ in fin) - 1

            # Determine sampling: if more than limit, take every Nth row
            sample_every = max(1, line_count // GLOBAL_SAMPLE_PER_MARKET) if line_count > GLOBAL_SAMPLE_PER_MARKET else 1

            with open(csv_path, "r", encoding="utf-8") as fin:
                reader = csv.reader(fin)
                next(reader)  # skip header
                for i, row in enumerate(reader):
                    if i % sample_every == 0 and count < GLOBAL_SAMPLE_PER_MARKET:
                        writer.writerow(row)
                        count += 1

            total += count
            print(f"  [{market_key.upper()}] {count:,} rows sampled into global CSV")

    print(f"  Total global rows: {total:,} -> {out_path}")
    return out_path


def build_summary_csv(market_stats):
    """One row per market with key statistics."""
    out_path = os.path.join(EXPORT_DIR, "markets_summary.csv")
    headers = [
        "market", "name", "currency", "count", "date_min", "date_max",
        "median_price_local", "median_price_usd",
        "mean_price_local", "mean_price_usd",
    ]

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for s in market_stats:
            writer.writerow([
                s["market"],
                s["name"],
                s["currency"],
                s["count"],
                s["date_min"],
                s["date_max"],
                s["median_price_local"],
                s["median_price_usd"],
                s["mean_price_local"],
                s["mean_price_usd"],
            ])

    print(f"\n  Summary -> {out_path}")
    return out_path


def main():
    os.makedirs(EXPORT_DIR, exist_ok=True)
    print("=" * 70)
    print("Property Comps Kaggle Export")
    print("=" * 70)

    market_files = []
    market_stats = []

    for key, mc in MARKETS.items():
        print(f"\n--- {mc.name} ({mc.key}) ---")
        result = export_market(mc)
        if result is None:
            continue

        csv_path, row_count, prices_local, prices_usd, dates = result
        market_files.append((key, csv_path))

        sorted_dates = sorted(d for d in dates if d)
        sorted_local = sorted(prices_local)
        sorted_usd = sorted(prices_usd)

        market_stats.append({
            "market": key,
            "name": mc.name,
            "currency": mc.currency,
            "count": row_count,
            "date_min": sorted_dates[0] if sorted_dates else "",
            "date_max": sorted_dates[-1] if sorted_dates else "",
            "median_price_local": round(statistics.median(sorted_local), 2) if sorted_local else 0,
            "median_price_usd": round(statistics.median(sorted_usd), 2) if sorted_usd else 0,
            "mean_price_local": round(statistics.mean(prices_local), 2) if prices_local else 0,
            "mean_price_usd": round(statistics.mean(prices_usd), 2) if prices_usd else 0,
        })

    if not market_files:
        print("\nNo markets with local DBs found. Nothing to export.")
        return

    # Global merged CSV
    print(f"\n--- Building global CSV (max {GLOBAL_SAMPLE_PER_MARKET:,} per market) ---")
    build_global_csv(market_files)

    # Summary CSV
    print("\n--- Building summary CSV ---")
    build_summary_csv(market_stats)

    # Final summary
    print("\n" + "=" * 70)
    print("EXPORT COMPLETE")
    print("=" * 70)
    total_rows = sum(s["count"] for s in market_stats)
    print(f"  Markets exported: {len(market_files)}")
    print(f"  Total rows: {total_rows:,}")
    print(f"  Output directory: {EXPORT_DIR}")
    print(f"\nFiles:")
    for key, path in market_files:
        print(f"  - {os.path.basename(path)}")
    print(f"  - transactions_global.csv")
    print(f"  - markets_summary.csv")


if __name__ == "__main__":
    main()
