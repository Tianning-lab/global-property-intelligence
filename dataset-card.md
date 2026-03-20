# Global Property Transactions: 11 Markets, 48M+ Sales

## About this dataset

This is the largest open, cross-market residential property transaction dataset available. It covers **11 real estate markets across 4 continents** with over **48 million verified sales records**, all sourced directly from government land registries and tax authorities.

Every record has been normalized to a unified schema with consistent property types, USD-converted prices, and standardized locations. This means you can compare a flat in Singapore to a house in Dublin to a condo in Manhattan using the same column names and units.

**Who is this for?**

- Data scientists building property price models across borders
- Real estate analysts benchmarking markets for investment decisions
- ML engineers training valuation or forecasting models on diverse geographic data
- Academic researchers studying housing markets, affordability, or urban economics
- PropTech developers needing a clean, structured data layer

**Why this dataset?** Most property datasets cover a single country or city. Cross-market analysis typically requires sourcing, cleaning, and aligning data from dozens of portals in different languages and formats. This dataset eliminates that work.

## Data Sources

All data comes from official government registries. No scraped listings, no estimates.

| Market | Source | URL | Authority |
|--------|--------|-----|-----------|
| United Kingdom | Price Paid Data | https://www.gov.uk/government/collections/price-paid-data | HM Land Registry |
| France | DVF (Demandes de Valeurs Foncieres) | https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/ | DGFiP (Direction Generale des Finances Publiques) |
| Singapore | HDB Resale Flat Prices | https://data.gov.sg/collections/189/view | Housing & Development Board |
| New York City | DOF Rolling Sales | https://www.nyc.gov/site/finance/taxes/property-rolling-sales-data.page | NYC Department of Finance |
| Chicago | Property Sale History | https://datacatalog.cookcountyil.gov/ | Cook County Assessor |
| Dubai | DLD Transaction Data | https://dubailand.gov.ae/ | Dubai Land Department |
| Miami | Property Sales | https://www.miamidade.gov/pa/ | Miami-Dade Property Appraiser |
| Philadelphia | Real Estate Transfers | https://www.phila.gov/departments/records/real-estate/ | City of Philadelphia |
| Connecticut | Real Estate Sales | https://data.ct.gov/ | CT Office of Policy and Management |
| Ireland | Property Price Register | https://www.propertypriceregister.ie/ | PSRA (Property Services Regulatory Authority) |
| Taiwan | Real Price Registration | https://plvr.land.moi.gov.tw/ | MOI (Ministry of the Interior) |

## Files

### transactions_global.csv

The complete unified dataset. All 48M+ transactions across all 11 markets in a single file.

- **Size**: ~4 GB (compressed: ~800 MB)
- **Rows**: 48,000,000+
- **Columns**: 11

### transactions_{market}.csv

Individual market files for targeted analysis. One file per market:

| File | Market | Rows | Size |
|------|--------|-----:|-----:|
| `transactions_uk.csv` | United Kingdom | 31,000,000 | ~2.5 GB |
| `transactions_fr.csv` | France | 8,300,000 | ~650 MB |
| `transactions_phl.csv` | Philadelphia | 5,000,000 | ~400 MB |
| `transactions_chi.csv` | Chicago | 2,600,000 | ~210 MB |
| `transactions_dxb.csv` | Dubai | 1,300,000 | ~105 MB |
| `transactions_ct.csv` | Connecticut | 1,100,000 | ~90 MB |
| `transactions_sg.csv` | Singapore | 954,000 | ~75 MB |
| `transactions_mia.csv` | Miami | 940,000 | ~75 MB |
| `transactions_ie.csv` | Ireland | 800,000 | ~60 MB |
| `transactions_tw.csv` | Taiwan | 668,000 | ~55 MB |
| `transactions_nyc.csv` | New York City | 558,000 | ~45 MB |

### markets_summary.csv

Aggregate statistics per market: median price, transaction count, date range, YoY change, price-per-sqm where available.

## Schema

All CSV files share this schema:

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `market` | string | Market identifier | `uk`, `fr`, `sg`, `nyc`, `chi`, `dxb`, `mia`, `phl`, `ct`, `ie`, `tw` |
| `date` | string (YYYY-MM-DD) | Transaction date | `2024-06-15` |
| `price_local` | float | Sale price in local currency | `350000.00` |
| `currency` | string | ISO 4217 currency code | `GBP`, `EUR`, `SGD`, `USD`, `AED`, `TWD` |
| `price_usd` | float | Sale price in USD at transaction-date FX rate | `442200.00` |
| `property_type` | string | Normalized property type | `apartment`, `house`, `land`, `commercial`, `other` |
| `location` | string | Finest available geography | `SW1A 1AA`, `75001`, `760001`, `10001` |
| `area_sqm` | float | Floor area in square meters | `85.0` (null if unavailable) |
| `price_per_sqm_usd` | float | Derived: price_usd / area_sqm | `5202.35` (null if area unavailable) |
| `source_id` | string | Original ID from government source | `{GUID}`, `2024P12345` |
| `source` | string | Government data source name | `hm_land_registry`, `dvf_dgfip` |

### Notes on data quality

- **area_sqm**: Available for France, Singapore, NYC, Chicago, Dubai, Miami, Philadelphia, Taiwan. Not consistently available for UK, Ireland, Connecticut.
- **property_type**: Normalized from source-specific categories. Mapping tables available in the repository.
- **price_usd**: Converted using ECB and Fed daily exchange rates. For markets with USD as local currency (NYC, Chicago, Miami, Philadelphia, Connecticut), `price_usd` equals `price_local`.
- **Nulls**: Represented as empty fields in CSV. No sentinel values.

## Update Schedule

| Market | Frequency | Typical Delay | Next Expected Update |
|--------|-----------|---------------|---------------------|
| UK | Monthly | 6 weeks after month-end | Monthly |
| France | Semi-annual | 6 months | ~April (H2 data) |
| Singapore | Monthly | Minimal | Monthly |
| NYC | Monthly | Rolling 12-month window | Monthly |
| Chicago | Continuous | Minimal | Weekly |
| Dubai | Manual | Variable | Quarterly |
| Miami | Continuous | Minimal | Weekly |
| Philadelphia | Continuous | Minimal | Weekly |
| Connecticut | Historical | Dataset closed at 2024 | N/A |
| Ireland | Monthly | 2-3 months | Monthly |
| Taiwan | Quarterly | 1-2 months | Quarterly |

## Use Cases

**Cross-market price modeling**: Train a model on all 11 markets to predict price movements. The unified schema means feature engineering works identically across markets.

**Hedonic price indices**: Build quality-adjusted price indices using property type, area, and location. Compare index trajectories across countries.

**Seasonality analysis**: Decompose monthly volume and price patterns. Some markets (UK, France) show strong seasonality; others (Singapore, Dubai) do not.

**Affordability research**: Combine with OECD household income data to compute price-to-income ratios across countries and track divergence over time.

**Currency-adjusted returns**: Use the USD-converted prices to measure real estate returns net of currency movements. Useful for cross-border investors.

**Anomaly detection**: Flag unusual transactions (statistical outliers by price, area, or price-per-sqm) for fraud detection or data quality research.

**Urban economics**: Study how transaction volumes respond to policy changes (stamp duty holidays, cooling measures, interest rate shifts) across different regulatory environments.

**Forecasting**: Time series forecasting (ARIMA, Prophet, LSTM) on price indices with cross-market features as exogenous variables.

## License

All data is sourced from government open data portals. Per-source licensing:

| Source | License | Commercial Use |
|--------|---------|----------------|
| HM Land Registry (UK) | Open Government Licence v3.0 | Yes |
| DVF / DGFiP (France) | Licence Ouverte / Open Licence 2.0 | Yes |
| data.gov.sg (Singapore) | Singapore Open Data Licence 1.0 | Yes |
| NYC Open Data (NYC) | NYC Open Data Terms of Use | Yes |
| Cook County Open Data (Chicago) | Public domain | Yes |
| Dubai Land Department (Dubai) | Public disclosure | Check DLD terms |
| Miami-Dade County (Miami) | Public records | Yes |
| City of Philadelphia (Philadelphia) | Public records | Yes |
| CT Open Data (Connecticut) | Public domain | Yes |
| PSRA (Ireland) | Creative Commons Attribution 4.0 | Yes |
| MOI (Taiwan) | Government Open Data License v1.0 | Yes |

The dataset compilation and unified schema are released under the **MIT License**.

## Citation

If you use this dataset in research or publication, please cite:

```
@dataset{global_property_transactions_2026,
  title={Global Property Transactions: 11 Markets, 48M+ Sales},
  author={New Way Capital Advisory},
  year={2026},
  url={https://www.kaggle.com/datasets/nwcadvisory/global-property-transactions},
  note={Government-sourced residential property transactions across 11 global markets}
}
```

## Acknowledgments

This dataset would not exist without the transparency of government land registries and open data initiatives worldwide:

- HM Land Registry (England and Wales)
- Direction Generale des Finances Publiques (France)
- Housing and Development Board (Singapore)
- NYC Department of Finance
- Cook County Assessor's Office (Illinois)
- Dubai Land Department
- Miami-Dade County Property Appraiser
- City of Philadelphia Department of Records
- Connecticut Office of Policy and Management
- Property Services Regulatory Authority (Ireland)
- Ministry of the Interior (Taiwan)

Built and maintained by [New Way Capital Advisory](https://nwc-advisory.com).
