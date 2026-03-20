"""
Cross-Market Property Intelligence — Market Adapters
Connects to all 11 SQLite databases and normalizes to unified schema.
Supports both local (Windows) and server (SSH) modes.
"""
import sqlite3
import os
import subprocess
import tempfile
from dataclasses import dataclass
from typing import Optional
from config import MarketConfig, MARKETS, fx_to_usd, area_to_sqm


@dataclass
class UnifiedTransaction:
    market: str
    date: str          # YYYY-MM-DD
    price_local: float
    price_usd: float
    location: str      # primary location (postcode/town/county)
    location2: str     # secondary (district/borough/province)
    property_type: str
    area_sqm: Optional[float]
    price_per_sqm_usd: Optional[float]


@dataclass
class MarketSummary:
    market: str
    name: str
    currency: str
    total_transactions: int
    date_min: str
    date_max: str
    median_price_local: float
    median_price_usd: float
    avg_price_local: float
    avg_price_usd: float


@dataclass
class MonthlyAggregate:
    market: str
    month: str         # YYYY-MM
    median_price: float
    avg_price: float
    volume: int
    median_usd: float
    avg_usd: float
    median_psm_usd: Optional[float]  # price per sqm in USD


def _find_db(mc: MarketConfig, mode: str = "local") -> Optional[str]:
    """Find the database file path. Prefers data/ subdir, skips empty files."""
    if mode == "local":
        candidates = [
            os.path.join(mc.local_dir, "data", mc.db_name),
            os.path.join(mc.local_dir, mc.db_name),
        ]
        for c in candidates:
            if os.path.exists(c) and os.path.getsize(c) > 0:
                return c
    return None


def _ssh_query(mc: MarketConfig, sql: str) -> list[tuple]:
    """Run SQL on server via SSH and parse results."""
    db_path = f"{mc.server_dir}/{mc.db_name}"
    cmd = f'ssh ubuntu@83.228.212.77 "sqlite3 -separator \'|\' {db_path} \\"{sql}\\""'
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=120
        )
        if result.returncode != 0:
            return []
        rows = []
        for line in result.stdout.strip().split("\n"):
            if line:
                rows.append(tuple(line.split("|")))
        return rows
    except Exception:
        return []


def _connect_local(mc: MarketConfig) -> Optional[sqlite3.Connection]:
    db_path = _find_db(mc, "local")
    if not db_path:
        return None
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


class MarketAdapter:
    """Adapter for a single market — normalizes queries to unified schema."""

    def __init__(self, mc: MarketConfig, mode: str = "auto"):
        self.mc = mc
        self.mode = mode
        self._conn = None

    def _get_conn(self) -> Optional[sqlite3.Connection]:
        if self._conn is None:
            self._conn = _connect_local(self.mc)
        return self._conn

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None

    def _residential_where(self) -> str:
        w = self.mc.residential_filter
        if self.mc.min_price > 0:
            w += f" AND {self.mc.col_price} >= {self.mc.min_price}"
        return w

    # ── Summary ──────────────────────────────────────────────────────────────

    def get_summary(self) -> Optional[MarketSummary]:
        conn = self._get_conn()
        if not conn:
            return None
        mc = self.mc
        sql = f"""
            SELECT COUNT(*) as cnt,
                   MIN({mc.col_date}) as d_min,
                   MAX({mc.col_date}) as d_max,
                   AVG({mc.col_price}) as avg_p,
                   {mc.col_price} as med_helper
            FROM {mc.table}
            WHERE {self._residential_where()}
        """
        # For median, use a separate query
        row = conn.execute(sql).fetchone()
        cnt = row["cnt"]
        if cnt == 0:
            return None

        # Approximate median via percentile
        med_sql = f"""
            SELECT {mc.col_price} FROM {mc.table}
            WHERE {self._residential_where()}
            ORDER BY {mc.col_price}
            LIMIT 1 OFFSET {cnt // 2}
        """
        med_row = conn.execute(med_sql).fetchone()
        median_p = med_row[0] if med_row else row["avg_p"]

        fx = lambda v: fx_to_usd(v, mc.currency)
        return MarketSummary(
            market=mc.key, name=mc.name, currency=mc.currency,
            total_transactions=cnt,
            date_min=row["d_min"] or "", date_max=row["d_max"] or "",
            median_price_local=median_p, median_price_usd=fx(median_p),
            avg_price_local=row["avg_p"], avg_price_usd=fx(row["avg_p"]),
        )

    # ── Monthly aggregates ───────────────────────────────────────────────────

    def get_monthly(self, start_date: str = "2020-01-01",
                    end_date: str = "2099-12-31") -> list[MonthlyAggregate]:
        conn = self._get_conn()
        if not conn:
            return []
        mc = self.mc

        # SQLite GROUP BY month with median approximation
        area_col = mc.col_area if mc.col_area else "NULL"
        sql = f"""
            SELECT strftime('%Y-%m', {mc.col_date}) as month,
                   COUNT(*) as vol,
                   AVG({mc.col_price}) as avg_p,
                   MIN({mc.col_price}) as min_p,
                   MAX({mc.col_price}) as max_p,
                   AVG(CASE WHEN {area_col} > 0 THEN {mc.col_price} * 1.0 / {area_col} ELSE NULL END) as avg_psm
            FROM {mc.table}
            WHERE {self._residential_where()}
              AND {mc.col_date} >= ?
              AND {mc.col_date} <= ?
            GROUP BY month
            ORDER BY month
        """
        rows = conn.execute(sql, (start_date, end_date)).fetchall()

        # Get medians per month (heavier query)
        median_sql = f"""
            SELECT strftime('%Y-%m', {mc.col_date}) as month, {mc.col_price}
            FROM {mc.table}
            WHERE {self._residential_where()}
              AND {mc.col_date} >= ?
              AND {mc.col_date} <= ?
            ORDER BY month, {mc.col_price}
        """
        all_prices = conn.execute(median_sql, (start_date, end_date)).fetchall()

        # Build month→prices map
        month_prices: dict[str, list[float]] = {}
        for r in all_prices:
            m = r["month"]
            if m not in month_prices:
                month_prices[m] = []
            month_prices[m].append(r[1])

        fx = lambda v: fx_to_usd(v, mc.currency)
        area_fx = 1.0
        if mc.area_unit == "sqft":
            area_fx = 1.0 / SQFT_TO_SQM if mc.area_unit == "sqft" else 1.0

        results = []
        for r in rows:
            m = r["month"]
            prices = month_prices.get(m, [])
            median = prices[len(prices) // 2] if prices else r["avg_p"]

            # Price per sqm in USD
            avg_psm = r["avg_psm"]
            med_psm_usd = None
            if avg_psm and avg_psm > 0:
                if mc.area_unit == "sqft":
                    med_psm_usd = fx(avg_psm * SQM_TO_SQFT)  # convert $/sqft to $/sqm then to USD
                    med_psm_usd = fx(avg_psm / SQFT_TO_SQM)
                elif mc.area_unit == "sqm":
                    med_psm_usd = fx(avg_psm)
                elif mc.area_unit == "ping":
                    med_psm_usd = fx(avg_psm / PING_TO_SQM)

            results.append(MonthlyAggregate(
                market=mc.key, month=m,
                median_price=median, avg_price=r["avg_p"], volume=r["vol"],
                median_usd=fx(median), avg_usd=fx(r["avg_p"]),
                median_psm_usd=med_psm_usd,
            ))
        return results

    # ── Top locations ────────────────────────────────────────────────────────

    def get_top_locations(self, n: int = 20, by: str = "volume",
                         start_date: str = "2023-01-01") -> list[dict]:
        conn = self._get_conn()
        if not conn:
            return []
        mc = self.mc
        order = "vol DESC" if by == "volume" else "avg_p DESC"
        sql = f"""
            SELECT {mc.col_location} as loc,
                   COUNT(*) as vol,
                   AVG({mc.col_price}) as avg_p
            FROM {mc.table}
            WHERE {self._residential_where()}
              AND {mc.col_date} >= ?
            GROUP BY loc
            HAVING vol >= 10
            ORDER BY {order}
            LIMIT ?
        """
        rows = conn.execute(sql, (start_date, n)).fetchall()
        fx = lambda v: fx_to_usd(v, mc.currency)
        return [
            {"location": r["loc"], "volume": r["vol"],
             "avg_price_local": round(r["avg_p"]),
             "avg_price_usd": round(fx(r["avg_p"]))}
            for r in rows
        ]

    # ── Price distribution ───────────────────────────────────────────────────

    def get_price_percentiles(self, start_date: str = "2023-01-01") -> dict:
        conn = self._get_conn()
        if not conn:
            return {}
        mc = self.mc
        cnt_sql = f"""
            SELECT COUNT(*) FROM {mc.table}
            WHERE {self._residential_where()} AND {mc.col_date} >= ?
        """
        cnt = conn.execute(cnt_sql, (start_date,)).fetchone()[0]
        if cnt == 0:
            return {}

        percentiles = {}
        for pct in [10, 25, 50, 75, 90, 95, 99]:
            offset = int(cnt * pct / 100)
            sql = f"""
                SELECT {mc.col_price} FROM {mc.table}
                WHERE {self._residential_where()} AND {mc.col_date} >= ?
                ORDER BY {mc.col_price}
                LIMIT 1 OFFSET ?
            """
            row = conn.execute(sql, (start_date, offset)).fetchone()
            if row:
                percentiles[f"p{pct}"] = row[0]

        fx = lambda v: fx_to_usd(v, mc.currency)
        percentiles["currency"] = mc.currency
        percentiles["p50_usd"] = fx(percentiles.get("p50", 0))
        return percentiles

    # ── Type breakdown ───────────────────────────────────────────────────────

    def get_type_breakdown(self, start_date: str = "2023-01-01") -> list[dict]:
        conn = self._get_conn()
        if not conn:
            return []
        mc = self.mc
        sql = f"""
            SELECT {mc.col_type} as ptype,
                   COUNT(*) as vol,
                   AVG({mc.col_price}) as avg_p
            FROM {mc.table}
            WHERE {self._residential_where()} AND {mc.col_date} >= ?
            GROUP BY ptype
            ORDER BY vol DESC
        """
        rows = conn.execute(sql, (start_date,)).fetchall()
        total = sum(r["vol"] for r in rows)
        fx = lambda v: fx_to_usd(v, mc.currency)
        return [
            {"type": r["ptype"], "volume": r["vol"],
             "pct": round(100 * r["vol"] / total, 1) if total else 0,
             "avg_price_local": round(r["avg_p"]),
             "avg_price_usd": round(fx(r["avg_p"]))}
            for r in rows
        ]

    # ── YoY growth ───────────────────────────────────────────────────────────

    def get_yoy_growth(self, periods: int = 5) -> list[dict]:
        """Year-over-year median price growth for last N years."""
        conn = self._get_conn()
        if not conn:
            return []
        mc = self.mc
        sql = f"""
            SELECT strftime('%Y', {mc.col_date}) as yr,
                   COUNT(*) as vol,
                   AVG({mc.col_price}) as avg_p
            FROM {mc.table}
            WHERE {self._residential_where()}
              AND strftime('%Y', {mc.col_date}) >= strftime('%Y', 'now', '-{periods+1} years')
            GROUP BY yr
            ORDER BY yr
        """
        rows = conn.execute(sql).fetchall()
        results = []
        for i, r in enumerate(rows):
            yoy = None
            if i > 0 and rows[i-1]["avg_p"] > 0:
                yoy = round(100 * (r["avg_p"] - rows[i-1]["avg_p"]) / rows[i-1]["avg_p"], 2)
            results.append({
                "year": r["yr"], "volume": r["vol"],
                "avg_price": round(r["avg_p"]),
                "yoy_pct": yoy,
            })
        return results

    # ── Quarterly seasonality ────────────────────────────────────────────────

    def get_seasonality(self, years: int = 3) -> list[dict]:
        conn = self._get_conn()
        if not conn:
            return []
        mc = self.mc
        sql = f"""
            SELECT CAST(strftime('%m', {mc.col_date}) AS INTEGER) as m,
                   COUNT(*) as vol,
                   AVG({mc.col_price}) as avg_p
            FROM {mc.table}
            WHERE {self._residential_where()}
              AND {mc.col_date} >= date('now', '-{years} years')
            GROUP BY m
            ORDER BY m
        """
        rows = conn.execute(sql).fetchall()
        if not rows:
            return []
        avg_vol = sum(r["vol"] for r in rows) / len(rows)
        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        return [
            {"month": months[r["m"] - 1], "month_num": r["m"],
             "volume": r["vol"],
             "volume_index": round(100 * r["vol"] / avg_vol, 1) if avg_vol else 100,
             "avg_price": round(r["avg_p"])}
            for r in rows
        ]


# ── Convenience: load all adapters ───────────────────────────────────────────

from config import SQFT_TO_SQM, SQM_TO_SQFT, PING_TO_SQM


def load_adapters(markets: list[str] = None, mode: str = "local") -> dict[str, MarketAdapter]:
    keys = markets or list(MARKETS.keys())
    adapters = {}
    for k in keys:
        if k in MARKETS:
            adapters[k] = MarketAdapter(MARKETS[k], mode)
    return adapters


def close_all(adapters: dict[str, MarketAdapter]):
    for a in adapters.values():
        a.close()
