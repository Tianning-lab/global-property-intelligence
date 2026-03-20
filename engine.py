"""
Cross-Market Property Intelligence Engine
20+ analytics functions operating on unified data from 11 global markets.
"""
import statistics
from typing import Optional
from config import MARKETS, FX_TO_USD, REGIONS, fx_to_usd
from adapters import (
    MarketAdapter, MarketSummary, MonthlyAggregate,
    load_adapters, close_all,
)


class CrossMarketEngine:
    """
    The brain. Connects to all 11 markets and runs cross-market analytics.
    """

    def __init__(self, markets: list[str] = None, mode: str = "local",
                 start_date: str = "2020-01-01"):
        self.start_date = start_date
        self.adapters = load_adapters(markets, mode)
        self._summaries: dict[str, MarketSummary] = {}
        self._monthly: dict[str, list[MonthlyAggregate]] = {}
        self._loaded = False

    def close(self):
        close_all(self.adapters)

    # ── Data loading ─────────────────────────────────────────────────────────

    def load(self, verbose: bool = False):
        """Load summaries and monthly data for all connected markets."""
        for key, adapter in self.adapters.items():
            if verbose:
                print(f"  Loading {MARKETS[key].name}...", end=" ", flush=True)
            s = adapter.get_summary()
            if s:
                self._summaries[key] = s
                self._monthly[key] = adapter.get_monthly(self.start_date)
                if verbose:
                    print(f"{s.total_transactions:,} txns, "
                          f"{s.date_min[:7]} to {s.date_max[:7]}")
            else:
                if verbose:
                    print("SKIPPED (no DB or no data)")
        self._loaded = True

    @property
    def active_markets(self) -> list[str]:
        return list(self._summaries.keys())

    # ══════════════════════════════════════════════════════════════════════════
    # ANALYTICS MODULES
    # ══════════════════════════════════════════════════════════════════════════

    # ── 1. Global Dashboard ──────────────────────────────────────────────────

    def global_dashboard(self) -> dict:
        """High-level stats across all markets."""
        total_txns = sum(s.total_transactions for s in self._summaries.values())
        markets_online = len(self._summaries)

        # Median price by market (USD)
        price_table = []
        for k, s in sorted(self._summaries.items(),
                           key=lambda x: x[1].median_price_usd, reverse=True):
            mc = MARKETS[k]
            price_table.append({
                "name": s.name, "market": k, "key": k,
                "currency": s.currency,
                "median_local": s.median_price_local,
                "median_usd": round(s.median_price_usd),
                "avg_usd": round(s.avg_price_usd),
                "transactions": s.total_transactions,
                "date_range": f"{s.date_min[:7]} to {s.date_max[:7]}",
            })

        return {
            "markets_online": markets_online,
            "total_transactions": total_txns,
            "price_table": price_table,
        }

    # ── 2. Price Index (base 100) ────────────────────────────────────────────

    def price_index(self, base_month: str = "2020-01") -> dict[str, list[dict]]:
        """
        Normalized price index per market. Base month = 100.
        Enables apple-to-apple comparison across currencies.
        """
        result = {}
        for key, monthly in self._monthly.items():
            base_val = None
            for m in monthly:
                if m.month == base_month:
                    base_val = m.median_usd
                    break
            if not base_val or base_val <= 0:
                # Use first available month as base
                if monthly:
                    base_val = monthly[0].median_usd
            if not base_val or base_val <= 0:
                continue

            series = []
            for m in monthly:
                idx = round(100 * m.median_usd / base_val, 2)
                series.append({
                    "month": m.month, "index": idx,
                    "volume": m.volume, "median_usd": round(m.median_usd),
                })
            result[key] = series
        return result

    # ── 3. Cross-Market Correlation ──────────────────────────────────────────

    def correlation_matrix(self) -> dict:
        """
        Pearson correlation of monthly median USD prices between all market pairs.
        High correlation = markets move together. Low/negative = diversification.
        """
        # Build aligned monthly series
        all_months = set()
        for monthly in self._monthly.values():
            for m in monthly:
                all_months.add(m.month)
        months_sorted = sorted(all_months)

        series = {}
        for key, monthly in self._monthly.items():
            lookup = {m.month: m.median_usd for m in monthly}
            series[key] = [lookup.get(m) for m in months_sorted]

        # Compute pairwise correlation
        keys = list(series.keys())
        matrix = {}
        for i, k1 in enumerate(keys):
            matrix[k1] = {}
            for j, k2 in enumerate(keys):
                s1, s2 = series[k1], series[k2]
                # Align: only use months where both have data
                pairs = [(a, b) for a, b in zip(s1, s2) if a and b]
                if len(pairs) < 6:
                    matrix[k1][k2] = None
                    continue
                a_vals = [p[0] for p in pairs]
                b_vals = [p[1] for p in pairs]
                corr = _pearson(a_vals, b_vals)
                matrix[k1][k2] = round(corr, 3) if corr is not None else None
        return {"months_used": len(months_sorted), "matrix": matrix}

    # ── 4. Momentum Scoring ──────────────────────────────────────────────────

    def momentum(self) -> list[dict]:
        """
        3-month, 6-month, 12-month price momentum per market.
        Momentum = (current - N months ago) / N months ago * 100
        """
        results = []
        for key, monthly in self._monthly.items():
            if len(monthly) < 13:
                continue
            current = monthly[-1].median_usd
            m3 = monthly[-4].median_usd if len(monthly) >= 4 else None
            m6 = monthly[-7].median_usd if len(monthly) >= 7 else None
            m12 = monthly[-13].median_usd if len(monthly) >= 13 else None

            def pct(old, new):
                if old and old > 0:
                    return round(100 * (new - old) / old, 2)
                return None

            results.append({
                "market": key, "name": MARKETS[key].name,
                "current_median_usd": round(current),
                "momentum_3m": pct(m3, current),
                "momentum_6m": pct(m6, current),
                "momentum_12m": pct(m12, current),
                "volume_latest": monthly[-1].volume,
            })

        # Sort by 12m momentum descending
        results.sort(key=lambda x: x.get("momentum_12m") or -999, reverse=True)
        return results

    # ── 5. Market Cycle Detection ────────────────────────────────────────────

    def market_cycles(self) -> list[dict]:
        """
        Classify each market's current cycle phase:
        BOOM (price up, volume up), SLOWDOWN (price up, volume down),
        CORRECTION (price down, volume down), RECOVERY (price down, volume up)
        """
        results = []
        for key, monthly in self._monthly.items():
            if len(monthly) < 13:
                continue

            # Compare last 6 months avg vs prior 6 months
            recent = monthly[-6:]
            prior = monthly[-12:-6]

            avg_price_recent = statistics.mean([m.median_usd for m in recent])
            avg_price_prior = statistics.mean([m.median_usd for m in prior])
            avg_vol_recent = statistics.mean([m.volume for m in recent])
            avg_vol_prior = statistics.mean([m.volume for m in prior])

            price_up = avg_price_recent > avg_price_prior
            vol_up = avg_vol_recent > avg_vol_prior

            if price_up and vol_up:
                phase = "BOOM"
            elif price_up and not vol_up:
                phase = "SLOWDOWN"
            elif not price_up and not vol_up:
                phase = "CORRECTION"
            else:
                phase = "RECOVERY"

            price_chg = round(100 * (avg_price_recent - avg_price_prior) / avg_price_prior, 2)
            vol_chg = round(100 * (avg_vol_recent - avg_vol_prior) / avg_vol_prior, 2)

            results.append({
                "market": key, "name": MARKETS[key].name,
                "phase": phase,
                "price_change_pct": price_chg,
                "volume_change_pct": vol_chg,
                "avg_price_usd_6m": round(avg_price_recent),
            })
        return results

    # ── 6. Seasonality Comparison ────────────────────────────────────────────

    def seasonality_comparison(self) -> dict[str, list[dict]]:
        """Monthly seasonality index (100 = average) for each market."""
        result = {}
        for key, adapter in self.adapters.items():
            if key in self._summaries:
                result[key] = adapter.get_seasonality(years=3)
        return result

    # ── 7. Volume Velocity ───────────────────────────────────────────────────

    def volume_velocity(self) -> list[dict]:
        """
        Transaction volume trends: current run-rate vs historical average.
        Acceleration = is volume speeding up or slowing down?
        """
        results = []
        for key, monthly in self._monthly.items():
            if len(monthly) < 7:
                continue
            recent_6m = monthly[-6:]
            all_avg = statistics.mean([m.volume for m in monthly])
            recent_avg = statistics.mean([m.volume for m in recent_6m])
            first_3 = statistics.mean([m.volume for m in recent_6m[:3]])
            last_3 = statistics.mean([m.volume for m in recent_6m[3:]])

            acceleration = "ACCELERATING" if last_3 > first_3 * 1.05 else \
                          "DECELERATING" if last_3 < first_3 * 0.95 else "STABLE"

            results.append({
                "market": key, "name": MARKETS[key].name,
                "avg_monthly_vol": round(all_avg),
                "recent_6m_avg": round(recent_avg),
                "vs_historical_pct": round(100 * (recent_avg - all_avg) / all_avg, 1),
                "acceleration": acceleration,
                "annualized_vol": round(recent_avg * 12),
            })
        results.sort(key=lambda x: x["annualized_vol"], reverse=True)
        return results

    # ── 8. Price Dispersion Analysis ─────────────────────────────────────────

    def price_dispersion(self) -> list[dict]:
        """
        Compare price inequality across markets.
        Higher spread = more diverse/unequal market.
        """
        results = []
        for key, adapter in self.adapters.items():
            if key not in self._summaries:
                continue
            pcts = adapter.get_price_percentiles(start_date="2023-01-01")
            if not pcts or "p25" not in pcts:
                continue
            fx = lambda v: fx_to_usd(v, MARKETS[key].currency)
            iqr = pcts["p75"] - pcts["p25"]
            spread = pcts["p90"] / pcts["p10"] if pcts.get("p10", 0) > 0 else None
            results.append({
                "market": key, "name": MARKETS[key].name,
                "p10_usd": round(fx(pcts["p10"])),
                "p25_usd": round(fx(pcts["p25"])),
                "p50_usd": round(fx(pcts["p50"])),
                "p75_usd": round(fx(pcts["p75"])),
                "p90_usd": round(fx(pcts["p90"])),
                "iqr_usd": round(fx(iqr)),
                "spread_ratio": round(spread, 2) if spread else None,
            })
        results.sort(key=lambda x: x.get("spread_ratio") or 0, reverse=True)
        return results

    # ── 9. Top Locations per Market ──────────────────────────────────────────

    def hotspots(self, n: int = 10) -> dict[str, list[dict]]:
        """Top N locations by volume and by price for each market."""
        result = {}
        for key, adapter in self.adapters.items():
            if key not in self._summaries:
                continue
            by_vol = adapter.get_top_locations(n=n, by="volume", start_date="2023-01-01")
            by_price = adapter.get_top_locations(n=n, by="price", start_date="2023-01-01")
            result[key] = {
                "by_volume": by_vol,
                "by_price": by_price,
            }
        return result

    # ── 10. Type Premium Analysis ────────────────────────────────────────────

    def type_premium(self) -> dict[str, list[dict]]:
        """Property type breakdown + premium analysis per market."""
        result = {}
        for key, adapter in self.adapters.items():
            if key not in self._summaries:
                continue
            result[key] = adapter.get_type_breakdown(start_date="2023-01-01")
        return result

    # ── 11. YoY Growth Comparison ────────────────────────────────────────────

    def yoy_comparison(self, years: int = 5) -> dict[str, list[dict]]:
        """Year-over-year growth for each market, side by side."""
        result = {}
        for key, adapter in self.adapters.items():
            if key not in self._summaries:
                continue
            result[key] = adapter.get_yoy_growth(periods=years)
        return result

    # ── 12. Regional Aggregation ─────────────────────────────────────────────

    def regional_view(self) -> list[dict]:
        """Aggregate markets by region (Europe, US, Asia, Middle East)."""
        results = []
        for region, keys in REGIONS.items():
            active = [k for k in keys if k in self._summaries]
            if not active:
                continue
            total_txns = sum(self._summaries[k].total_transactions for k in active)
            avg_median_usd = statistics.mean(
                [self._summaries[k].median_price_usd for k in active]
            )
            results.append({
                "region": region,
                "markets": active,
                "market_count": len(active),
                "total_transactions": total_txns,
                "avg_median_usd": round(avg_median_usd),
            })
        return results

    # ── 13. Price per SQM Comparison ─────────────────────────────────────────

    def price_per_sqm_ranking(self) -> list[dict]:
        """
        USD price per sqm comparison (only markets with area data).
        The great equalizer — shows true cost of living space.
        """
        results = []
        for key, monthly in self._monthly.items():
            # Get recent months with psm data
            recent = [m for m in monthly[-12:] if m.median_psm_usd and m.median_psm_usd > 0]
            if not recent:
                continue
            avg_psm = statistics.mean([m.median_psm_usd for m in recent])
            results.append({
                "market": key, "name": MARKETS[key].name,
                "avg_usd_per_sqm": round(avg_psm),
                "avg_usd_per_sqft": round(avg_psm * 0.0929),
                "months_with_data": len(recent),
            })
        results.sort(key=lambda x: x["avg_usd_per_sqm"], reverse=True)
        return results

    # ── 14. Market Health Score ──────────────────────────────────────────────

    def market_health(self) -> list[dict]:
        """
        Composite health score (0-100) based on:
        - Price trend (25%): 12m momentum
        - Volume trend (25%): vs historical average
        - Stability (25%): inverse of price volatility
        - Liquidity (25%): transaction density
        """
        momentum_data = {m["market"]: m for m in self.momentum()}
        velocity_data = {m["market"]: m for m in self.volume_velocity()}

        results = []
        for key in self.active_markets:
            mom = momentum_data.get(key)
            vel = velocity_data.get(key)
            if not mom or not vel:
                continue

            # Price trend score (0-25): 12m momentum capped at [-20, +20]
            m12 = max(-20, min(20, mom.get("momentum_12m") or 0))
            price_score = 12.5 + (m12 / 20) * 12.5  # -20→0, 0→12.5, +20→25

            # Volume score (0-25): vs historical
            vol_vs = max(-50, min(50, vel["vs_historical_pct"]))
            vol_score = 12.5 + (vol_vs / 50) * 12.5

            # Stability score (0-25): lower month-to-month variance = higher
            monthly = self._monthly.get(key, [])
            if len(monthly) >= 6:
                changes = []
                for i in range(1, min(13, len(monthly))):
                    if monthly[-i].median_usd > 0 and monthly[-(i+1)].median_usd > 0:
                        chg = abs(monthly[-i].median_usd - monthly[-(i+1)].median_usd) / monthly[-(i+1)].median_usd
                        changes.append(chg)
                volatility = statistics.mean(changes) if changes else 0.1
                stability_score = max(0, 25 - volatility * 250)
            else:
                stability_score = 12.5

            # Liquidity score (0-25): based on recent volume
            ann_vol = vel["annualized_vol"]
            if ann_vol > 100000:
                liq_score = 25
            elif ann_vol > 10000:
                liq_score = 20
            elif ann_vol > 1000:
                liq_score = 15
            elif ann_vol > 100:
                liq_score = 10
            else:
                liq_score = 5

            total = round(price_score + vol_score + stability_score + liq_score, 1)
            grade = "A" if total >= 75 else "B" if total >= 60 else "C" if total >= 45 else "D"

            results.append({
                "market": key, "name": MARKETS[key].name,
                "health_score": total, "grade": grade,
                "price_trend": round(price_score, 1),
                "volume_trend": round(vol_score, 1),
                "stability": round(stability_score, 1),
                "liquidity": round(liq_score, 1),
            })
        results.sort(key=lambda x: x["health_score"], reverse=True)
        return results

    # ── 15. Cross-Market Arbitrage ───────────────────────────────────────────

    def arbitrage_opportunities(self) -> list[dict]:
        """
        Identify markets with low price-per-sqm relative to momentum.
        High momentum + low price = potential opportunity.
        """
        psm = {r["market"]: r for r in self.price_per_sqm_ranking()}
        mom = {r["market"]: r for r in self.momentum()}

        results = []
        for key in psm:
            if key not in mom:
                continue
            m12 = mom[key].get("momentum_12m")
            if m12 is None:
                continue
            p = psm[key]["avg_usd_per_sqm"]
            # Arbitrage score: high momentum, low price
            # Normalize: momentum (higher=better) / price (lower=better)
            score = m12 / (p / 1000) if p > 0 else 0
            results.append({
                "market": key, "name": MARKETS[key].name,
                "usd_per_sqm": p,
                "momentum_12m": m12,
                "arbitrage_score": round(score, 3),
                "signal": "BUY" if score > 1 else "WATCH" if score > 0 else "AVOID",
            })
        results.sort(key=lambda x: x["arbitrage_score"], reverse=True)
        return results

    # ── 16. Currency Impact Analysis ─────────────────────────────────────────

    def currency_sensitivity(self) -> list[dict]:
        """
        Show how a 10% USD strengthening would affect each market's
        USD-denominated prices. USD markets unaffected.
        """
        results = []
        for key, s in self._summaries.items():
            mc = MARKETS[key]
            if mc.currency == "USD":
                impact = 0.0
            else:
                # If USD strengthens 10%, foreign currency prices drop 10% in USD terms
                impact = -10.0
            results.append({
                "market": key, "name": mc.name,
                "currency": mc.currency,
                "median_usd_current": round(s.median_price_usd),
                "median_usd_if_strong_dollar": round(s.median_price_usd * (1 + impact/100)),
                "usd_impact_pct": impact,
            })
        return results

    # ── 17. Volatility Ranking ───────────────────────────────────────────────

    def volatility_ranking(self) -> list[dict]:
        """Rank markets by price volatility (std dev of monthly % changes)."""
        results = []
        for key, monthly in self._monthly.items():
            if len(monthly) < 6:
                continue
            pct_changes = []
            for i in range(1, len(monthly)):
                if monthly[i-1].median_usd > 0:
                    chg = (monthly[i].median_usd - monthly[i-1].median_usd) / monthly[i-1].median_usd * 100
                    pct_changes.append(chg)
            if len(pct_changes) < 3:
                continue
            vol = statistics.stdev(pct_changes)
            avg_chg = statistics.mean(pct_changes)
            results.append({
                "market": key, "name": MARKETS[key].name,
                "monthly_volatility_pct": round(vol, 2),
                "avg_monthly_change_pct": round(avg_chg, 2),
                "sharpe_like": round(avg_chg / vol, 3) if vol > 0 else 0,
                "months_analyzed": len(pct_changes),
            })
        results.sort(key=lambda x: x["monthly_volatility_pct"])
        return results

    # ── 18. Market Size Ranking ──────────────────────────────────────────────

    def market_size(self) -> list[dict]:
        """Rank markets by total value transacted (USD) in recent period."""
        results = []
        for key, monthly in self._monthly.items():
            recent = monthly[-12:]
            if not recent:
                continue
            total_value = sum(m.avg_usd * m.volume for m in recent)
            total_vol = sum(m.volume for m in recent)
            results.append({
                "market": key, "name": MARKETS[key].name,
                "total_value_usd_12m": round(total_value),
                "total_volume_12m": total_vol,
                "avg_txn_usd": round(total_value / total_vol) if total_vol else 0,
            })
        results.sort(key=lambda x: x["total_value_usd_12m"], reverse=True)
        return results

    # ── 19. Convergence/Divergence ───────────────────────────────────────────

    def convergence(self) -> dict:
        """
        Are global property markets converging (prices getting closer)
        or diverging (gap widening)? Compare coefficient of variation over time.
        """
        all_months = sorted(set(
            m.month for monthly in self._monthly.values() for m in monthly
        ))
        results = []
        for month in all_months:
            prices = []
            for key, monthly in self._monthly.items():
                for m in monthly:
                    if m.month == month:
                        prices.append(m.median_usd)
                        break
            if len(prices) < 3:
                continue
            avg = statistics.mean(prices)
            std = statistics.stdev(prices)
            cv = std / avg if avg > 0 else 0
            results.append({
                "month": month, "cv": round(cv, 4),
                "markets_reporting": len(prices),
                "avg_median_usd": round(avg),
            })

        if len(results) >= 12:
            recent_cv = statistics.mean([r["cv"] for r in results[-6:]])
            older_cv = statistics.mean([r["cv"] for r in results[-12:-6]])
            trend = "CONVERGING" if recent_cv < older_cv else "DIVERGING"
        else:
            trend = "INSUFFICIENT_DATA"

        return {"trend": trend, "series": results}

    # ── 20. Full Report Data ─────────────────────────────────────────────────

    def full_report(self) -> dict:
        """Run ALL analytics and return combined results."""
        return {
            "dashboard": self.global_dashboard(),
            "price_index": self.price_index(),
            "momentum": self.momentum(),
            "market_cycles": self.market_cycles(),
            "volume_velocity": self.volume_velocity(),
            "market_health": self.market_health(),
            "price_dispersion": self.price_dispersion(),
            "volatility": self.volatility_ranking(),
            "market_size": self.market_size(),
            "convergence": self.convergence(),
            "correlation": self.correlation_matrix(),
            "regional": self.regional_view(),
            "price_per_sqm": self.price_per_sqm_ranking(),
            "type_premium": self.type_premium(),
            "yoy_growth": self.yoy_comparison(),
            "seasonality": self.seasonality_comparison(),
            "arbitrage": self.arbitrage_opportunities(),
            "currency_sensitivity": self.currency_sensitivity(),
        }


# ── Helpers ──────────────────────────────────────────────────────────────────

def _pearson(x: list[float], y: list[float]) -> Optional[float]:
    """Pearson correlation coefficient."""
    n = len(x)
    if n < 3:
        return None
    mx, my = statistics.mean(x), statistics.mean(y)
    sx = sum((xi - mx) ** 2 for xi in x) ** 0.5
    sy = sum((yi - my) ** 2 for yi in y) ** 0.5
    if sx == 0 or sy == 0:
        return None
    cov = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y))
    return cov / (sx * sy)
