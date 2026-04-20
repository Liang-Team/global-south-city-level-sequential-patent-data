"""
@Author  : Yuqi Liang 梁彧祺
@File    : 02_annual_3y_5y_for_each_domain.py
@Time    : 15/02/2026 10:02
@Desc    :
Build annual, 3-year, and 5-year panel data for each technology domain.

For each domain (computing, environmental_technology, medicine), this script:
  Step 1. Reads wide-format annual patent trajectories by city.
  Step 2. Builds annual panel data (one row per city-year).
  Step 3. Builds 3-year panel data (sum inside each 3-year window).
  Step 4. Builds 5-year panel data (sum inside each 5-year window).
  Step 5. Saves outputs under panel/patent_count/domain/<domain>/.

Expected input filename (per domain):
  annual_<domain>_patent_trajectories_by_city_cpc_plus_ipc.csv
"""

import pandas as pd
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE))
from scripts.path_config import CONSTRUCTION_ROOT, patent_panel_dir

# ----------------------------------------------------------------------------
# Paths
# ----------------------------------------------------------------------------
DATA = CONSTRUCTION_ROOT / "sequence"

# Domain configs with one strict input file per domain.
DOMAIN_CONFIGS = [
    {
        "domain": "computing",
        "input_filename": "annual_computing_patent_trajectories_by_city_cpc_plus_ipc.csv",
    },
    {
        "domain": "environmental_technology",
        "input_filename": "annual_environmental_technology_patent_trajectories_by_city_cpc_plus_ipc.csv",
    },
    {
        "domain": "medicine",
        "input_filename": "annual_medicine_patent_trajectories_by_city_cpc_plus_ipc.csv",
    },
]

# Entity columns in the wide-format data (no year dimension)
ENTITY_COLS = ["city", "country_code", "country_name", "continent"]

START_YEAR = 1980
END_YEAR = 2014


def get_year_columns(df: pd.DataFrame) -> list[str]:
    """Return sorted list of year columns (numeric string column names)."""
    year_cols = [
        c for c in df.columns
        if c not in ENTITY_COLS and str(c).isdigit()
    ]
    return sorted(year_cols, key=int)


def wide_to_annual_panel(df_wide: pd.DataFrame) -> pd.DataFrame:
    """
    Convert wide format to long format: one row per (city, year).

    Uses melt; then adds city_id and sorts by city and year.
    """
    year_cols = get_year_columns(df_wide)
    df = pd.melt(
        df_wide,
        id_vars=ENTITY_COLS,
        value_vars=year_cols,
        var_name="year",
        value_name="patent_count",
    )
    df["year"] = df["year"].astype(int)
    df["city_id"] = df["city"].astype(str) + "_" + df["country_code"].astype(str)
    cols = ["city_id", "city", "country_code", "country_name", "continent", "year", "patent_count"]
    df = df[cols].sort_values(["city_id", "year"]).reset_index(drop=True)
    return df


def build_periods(interval: int) -> list[tuple[list[str], str]]:
    """
    Build (list of year strings, period label) for each window.

    interval: 3 or 5.
    Example: interval=3 -> [ (['1980','1981','1982'], '1980-1982'), ... ].
    """
    periods = []
    for start in range(START_YEAR, END_YEAR + 1, interval):
        years = [str(y) for y in range(start, min(start + interval, END_YEAR + 1))]
        if years:
            periods.append((years, f"{years[0]}-{years[-1]}"))
    return periods


def wide_to_aggregated_panel(
    df_wide: pd.DataFrame,
    periods: list[tuple[list[str], str]],
) -> pd.DataFrame:
    """
    Convert wide format to panel with one row per (city, period).

    patent_count = sum of annual counts over years in that period.
    """
    year_cols = get_year_columns(df_wide)
    rows = []
    for _, row in df_wide.iterrows():
        entity = {c: row[c] for c in ENTITY_COLS}
        city_id = f"{row['city']}_{row['country_code']}"
        for years_in_period, period_label in periods:
            available = [y for y in years_in_period if y in year_cols]
            patent_sum = row[available].sum() if available else 0.0
            rows.append({
                "city_id": city_id,
                **entity,
                "period": period_label,
                "patent_count": patent_sum,
            })
    df = pd.DataFrame(rows)
    cols = ["city_id", "city", "country_code", "country_name", "continent", "period", "patent_count"]
    return df[cols]


def process_domain(domain: str, input_filename: str) -> None:
    """
    Load one domain's wide data, build annual/3y/5y panels, and save to subfolder.
    """
    # Step 1: use one explicit input path (no legacy fallback).
    input_path = DATA / domain / input_filename
    if not input_path.exists():
        print(f"  Skip {domain}: required input file not found: {input_path.name}")
        return

    print(f"  Input file: {input_path.name}")

    # Step 2: load the wide-format annual trajectories.
    df_wide = pd.read_csv(input_path, encoding="utf-8")
    year_cols = get_year_columns(df_wide)
    out_dir = patent_panel_dir(domain)
    out_dir.mkdir(parents=True, exist_ok=True)

    wide_total = df_wide[year_cols].sum().sum()

    # Step 3: annual panel (city-year level).
    df_annual = wide_to_annual_panel(df_wide)
    annual_file = out_dir / f"{domain}_annual_panel_data.csv"
    df_annual.to_csv(annual_file, index=False, encoding="utf-8")
    assert abs(df_annual["patent_count"].sum() - wide_total) < 1e-6
    print(f"    Annual: {df_annual.shape[0]:,} rows -> {annual_file.name}")

    # Step 4: 3-year panel.
    periods_3y = build_periods(3)
    df_3y = wide_to_aggregated_panel(df_wide, periods_3y)
    file_3y = out_dir / f"{domain}_3y_panel_data.csv"
    df_3y.to_csv(file_3y, index=False, encoding="utf-8")
    assert abs(df_3y["patent_count"].sum() - wide_total) < 1e-6
    print(f"    3y:     {df_3y.shape[0]:,} rows -> {file_3y.name}")

    # Step 5: 5-year panel.
    periods_5y = build_periods(5)
    df_5y = wide_to_aggregated_panel(df_wide, periods_5y)
    file_5y = out_dir / f"{domain}_5y_panel_data.csv"
    df_5y.to_csv(file_5y, index=False, encoding="utf-8")
    assert abs(df_5y["patent_count"].sum() - wide_total) < 1e-6
    print(f"    5y:     {df_5y.shape[0]:,} rows -> {file_5y.name}")


def main() -> None:
    print("Domain panel data: annual, 3-year, and 5-year (CPC+IPC)\n")
    for config in DOMAIN_CONFIGS:
        domain = config["domain"]
        input_filename = config["input_filename"]
        print(f"[{domain}]")
        process_domain(domain, input_filename)
        print()
    print("Done. Outputs under:", patent_panel_dir("general").parent)


if __name__ == "__main__":
    main()
