"""
Cross-Market Property Intelligence — Configuration
11 markets, unified schema, FX conversion, DB paths
"""
from dataclasses import dataclass, field
from typing import Optional

# ── FX rates to USD (approximate, updated periodically) ──────────────────────
FX_TO_USD = {
    "GBP": 1.27,    # UK
    "EUR": 1.08,    # France, Ireland
    "SGD": 0.74,    # Singapore
    "USD": 1.00,    # NYC, Chicago, Miami, Philly, Connecticut
    "AED": 0.27,    # Dubai
    "TWD": 0.031,   # Taiwan
}

# ── Area conversion ──────────────────────────────────────────────────────────
SQFT_TO_SQM = 0.092903
SQM_TO_SQFT = 10.7639
PING_TO_SQM = 3.3058


@dataclass
class MarketConfig:
    key: str
    name: str
    country: str
    currency: str
    area_unit: str  # sqft, sqm, ping, none
    db_name: str
    table: str
    # Column mappings → unified schema
    col_date: str
    col_price: str
    col_location: str  # primary geographic column
    col_location2: str = ""  # secondary (district, borough, etc.)
    col_type: str = "property_type"
    col_area: str = ""  # sqft/sqm column (empty = not available)
    col_lat: str = "latitude"
    col_lon: str = "longitude"
    col_address: str = "address"
    # DB paths
    local_dir: str = ""
    server_dir: str = ""
    # Market metadata
    property_types: list = field(default_factory=list)
    residential_filter: str = ""  # SQL WHERE clause to filter residential only
    min_price: int = 0  # minimum valid price
    port: int = 0


MARKETS: dict[str, MarketConfig] = {
    "uk": MarketConfig(
        key="uk", name="United Kingdom", country="GB", currency="GBP",
        area_unit="none", db_name="property_comps.db", table="transactions",
        col_date="date", col_price="price", col_location="postcode",
        col_location2="district", col_type="property_type", col_area="",
        col_address="street",
        local_dir="C:/Users/Admin/Documents/property-comps-api",
        server_dir="/opt/property-comps-api/data",
        property_types=["Detached", "Semi-Detached", "Terraced", "Flat", "Other"],
        residential_filter="property_type IN ('Detached','Semi-Detached','Terraced','Flat')",
        min_price=10000, port=8060,
    ),
    "fr": MarketConfig(
        key="fr", name="France", country="FR", currency="EUR",
        area_unit="sqm", db_name="dvf_comps.db", table="transactions",
        col_date="date", col_price="price", col_location="code_postal",
        col_location2="departement", col_type="property_type", col_area="surface_bati",
        col_address="voie",
        local_dir="C:/Users/Admin/Documents/property-comps-france",
        server_dir="/opt/property-comps-france/data",
        property_types=["Maison", "Appartement"],
        residential_filter="property_type IN ('Maison','Appartement')",
        min_price=5000, port=8061,
    ),
    "sg": MarketConfig(
        key="sg", name="Singapore", country="SG", currency="SGD",
        area_unit="sqm", db_name="sg_comps.db", table="transactions",
        col_date="date", col_price="resale_price", col_location="town",
        col_location2="town", col_type="flat_type", col_area="floor_area_sqm",
        col_address="street_name",
        local_dir="C:/Users/Admin/Documents/property-comps-singapore",
        server_dir="/opt/property-comps-singapore/data",
        property_types=["1 ROOM", "2 ROOM", "3 ROOM", "4 ROOM", "5 ROOM", "EXECUTIVE", "MULTI-GENERATION"],
        residential_filter="1=1",
        min_price=50000, port=8062,
    ),
    "nyc": MarketConfig(
        key="nyc", name="New York City", country="US", currency="USD",
        area_unit="sqft", db_name="nyc_comps.db", table="transactions",
        col_date="sale_date", col_price="sale_price", col_location="zip_code",
        col_location2="borough_name", col_type="property_type", col_area="gross_sqft",
        col_address="address",
        local_dir="C:/Users/Admin/Documents/property-comps-nyc",
        server_dir="/opt/property-comps-nyc/data",
        property_types=["1-Family", "2-Family", "Condo", "Co-op", "Walk-up", "Elevator Apt"],
        residential_filter="property_type IN ('1-Family','2-Family','Condo','Co-op','Walk-up','Elevator Apt')",
        min_price=10000, port=8063,
    ),
    "chi": MarketConfig(
        key="chi", name="Chicago", country="US", currency="USD",
        area_unit="sqft", db_name="chi_comps.db", table="transactions",
        col_date="sale_date", col_price="sale_price", col_location="zip_code",
        col_location2="township_name", col_type="property_type", col_area="bldg_sf",
        col_address="address",
        local_dir="C:/Users/Admin/Documents/property-comps-chicago",
        server_dir="/opt/property-comps-chi/data",
        property_types=["Single Family", "2-Family", "Multi-Family", "Condo", "Townhouse"],
        residential_filter="property_type IN ('Single Family','2-Family','Multi-Family','Condo','Townhouse')",
        min_price=5000, port=8065,
    ),
    "dxb": MarketConfig(
        key="dxb", name="Dubai", country="AE", currency="AED",
        area_unit="sqm", db_name="dubai_comps.db", table="transactions",
        col_date="instance_date", col_price="actual_worth", col_location="area_name",
        col_location2="area_name", col_type="property_sub_type", col_area="actual_area",
        col_address="project_name",
        local_dir="C:/Users/Admin/Documents/property-comps-dubai",
        server_dir="/opt/property-comps-dubai/data",
        property_types=["Flat", "Villa", "Townhouse", "Penthouse", "Duplex"],
        residential_filter="property_usage='Residential' AND property_sub_type IN ('Flat','Villa','Townhouse','Penthouse','Duplex')",
        min_price=50000, port=8064,
    ),
    "mia": MarketConfig(
        key="mia", name="Miami", country="US", currency="USD",
        area_unit="sqft", db_name="miami_comps.db", table="transactions",
        col_date="sale_date", col_price="sale_price", col_location="zip_code",
        col_location2="city", col_type="property_type", col_area="bldg_sf",
        col_address="address",
        local_dir="C:/Users/Admin/Documents/property-comps-miami",
        server_dir="/opt/property-comps-miami/data",
        property_types=["Single Family", "Condo", "Multi-Family", "Townhouse"],
        residential_filter="property_type IN ('Single Family','Condo','Multi-Family','Townhouse')",
        min_price=10000, port=8066,
    ),
    "phl": MarketConfig(
        key="phl", name="Philadelphia", country="US", currency="USD",
        area_unit="sqft", db_name="philly_comps.db", table="transactions",
        col_date="sale_date", col_price="sale_price", col_location="zip_code",
        col_location2="zip_code", col_type="property_type", col_area="bldg_sf",
        col_address="address",
        local_dir="C:/Users/Admin/Documents/property-comps-philly",
        server_dir="/opt/property-comps-philly/data",
        property_types=["Single Family", "Multi-Family", "Condo", "Townhouse"],
        residential_filter="property_type IN ('Single Family','Multi-Family','Condo','Townhouse')",
        min_price=5000, port=8067,
    ),
    "ct": MarketConfig(
        key="ct", name="Connecticut", country="US", currency="USD",
        area_unit="none", db_name="ct_comps.db", table="transactions",
        col_date="sale_date", col_price="sale_price", col_location="town",
        col_location2="county", col_type="property_type", col_area="",
        col_address="address",
        local_dir="C:/Users/Admin/Documents/property-comps-connecticut",
        server_dir="/opt/property-comps-ct/data",
        property_types=["Single Family", "Condo", "Two-Family", "Three-Family"],
        residential_filter="property_type IN ('Single Family','Condo','Two-Family','Three-Family','Residential')",
        min_price=2000, port=8070,
    ),
    "ie": MarketConfig(
        key="ie", name="Ireland", country="IE", currency="EUR",
        area_unit="none", db_name="ireland_comps.db", table="transactions",
        col_date="sale_date", col_price="sale_price", col_location="county",
        col_location2="province", col_type="property_type", col_area="",
        col_address="address",
        local_dir="C:/Users/Admin/Documents/property-comps-ireland",
        server_dir="/opt/property-comps-ireland/data",
        property_types=["New", "Second-Hand"],
        residential_filter="1=1",
        min_price=10000, port=8068,
    ),
    "tw": MarketConfig(
        key="tw", name="Taiwan", country="TW", currency="TWD",
        area_unit="sqm", db_name="taiwan_comps.db", table="transactions",
        col_date="sale_date", col_price="sale_price", col_location="city_en",
        col_location2="district", col_type="building_type_en", col_area="total_area_sqm",
        col_address="address",
        local_dir="C:/Users/Admin/Documents/property-comps-taiwan",
        server_dir="/opt/property-comps-taiwan/data",
        property_types=["Residential Tower", "Mansion", "Walk-up", "Townhouse", "Studio"],
        residential_filter="building_type_en IN ('Residential Tower','Mansion','Walk-up','Townhouse','Studio')",
        min_price=500000, port=8070,
    ),
}

ALL_MARKET_KEYS = list(MARKETS.keys())

# ── Regions for grouping ─────────────────────────────────────────────────────
REGIONS = {
    "europe": ["uk", "fr", "ie"],
    "us": ["nyc", "chi", "mia", "phl", "ct"],
    "asia": ["sg", "tw"],
    "middle_east": ["dxb"],
}


def fx_to_usd(amount: float, currency: str) -> float:
    return amount * FX_TO_USD.get(currency, 1.0)


def area_to_sqm(value: float, unit: str) -> Optional[float]:
    if not value or value <= 0:
        return None
    if unit == "sqm":
        return value
    if unit == "sqft":
        return value * SQFT_TO_SQM
    if unit == "ping":
        return value * PING_TO_SQM
    return None
