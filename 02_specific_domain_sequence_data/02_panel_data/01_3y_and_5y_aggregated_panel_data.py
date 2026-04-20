"""
@Author  : Yuqi Liang 梁彧祺
@File    : 01_3y_and_5y_aggregated_panel_data.py
@Time    : 15/02/2026 07:18
@Desc    : 
Create 3-year and 5-year aggregated panel data from annual patent trajectories.

This script takes the wide-format annual patent data by city, aggregates it into
3-year and 5-year periods (summing patent counts within each period), and outputs
panel-format CSV files suitable for panel regression analysis.

Input:  general_numeric_data_patent_trajectories_by_city.csv (wide format)
Output: general_3y_panel_data.csv, general_5y_panel_data.csv (long/panel format)

Columns in output:
  - city_id: unique identifier (city + country code)
  - city, country_code, country_name, continent: entity identifiers
  - period: time period (e.g., "1980-1982" for 3y, "1980-1984" for 5y)
  - patent_count: sum of patents in that period

Results:
    Loading wide-format patent data...
    Shape: 4,110 rows x 39 columns
    Year range: 1980 to 2014

    Building 3-year panel data (12 periods)...
    Shape: 49,320 rows x 7 columns
    Unique cities: 4,110
    Saved: data/01_intermediate/01_filtering_and_cleaning/pure_panel_data/general/general_3y_panel_data.csv

    Building 5-year panel data (7 periods)...
    Shape: 28,770 rows x 7 columns
    Unique cities: 4,110
    Saved: data/01_intermediate/01_filtering_and_cleaning/pure_panel_data/general/general_5y_panel_data.csv

    Validation:
    Total patents (wide):     2,437,630.19
    Total patents (3y panel): 2,437,630.19  Match: True
    Total patents (5y panel): 2,437,630.19  Match: True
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
INPUT_FILE = CONSTRUCTION_ROOT / "sequence" / "general" / "general_numeric_data_patent_trajectories_by_city.csv"
OUTPUT_DIR = patent_panel_dir("general")
OUTPUT_3Y = OUTPUT_DIR / "general_3y_panel_data.csv"
OUTPUT_5Y = OUTPUT_DIR / "general_5y_panel_data.csv"

# Entity columns (identifiers that do not vary by year)
ENTITY_COLS = ["city", "country_code", "country_name", "continent"]

# Year range in the input data
START_YEAR = 1980
END_YEAR = 2014


def get_year_columns(df: pd.DataFrame) -> list[str]:
    """Extract year columns (numeric) from the wide-format dataframe."""
    year_cols = [c for c in df.columns if c not in ENTITY_COLS and str(c).isdigit()]
    return sorted(year_cols, key=int)


def build_periods(interval: int) -> list[tuple[list[str], str]]:
    """
    Build (year_list, period_label) tuples for aggregation.

    interval: 3 for 3-year periods, 5 for 5-year periods.
    Returns list of (years_in_period, period_label) e.g. (['1980','1981','1982'], '1980-1982').
    """
    periods = []
    for start in range(START_YEAR, END_YEAR + 1, interval):
        years = [str(y) for y in range(start, min(start + interval, END_YEAR + 1))]
        if years:
            label = f"{years[0]}-{years[-1]}"
            periods.append((years, label))
    return periods


def wide_to_aggregated_panel(
    df_wide: pd.DataFrame,
    periods: list[tuple[list[str], str]],
) -> pd.DataFrame:
    """
    Convert wide-format data to panel format with aggregated patent counts.

    For each (entity, period), sums patent counts across years in that period.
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

    df_panel = pd.DataFrame(rows)

    # Column order
    cols = ["city_id", "city", "country_code", "country_name", "continent", "period", "patent_count"]
    return df_panel[cols]


def main() -> None:
    print("Loading wide-format patent data...")
    df_wide = pd.read_csv(INPUT_FILE, encoding="utf-8")
    print(f"  Shape: {df_wide.shape[0]:,} rows x {df_wide.shape[1]} columns")

    year_cols = get_year_columns(df_wide)
    print(f"  Year range: {year_cols[0]} to {year_cols[-1]}")

    # -------------------------------------------------------------------------
    # 3-year aggregated panel
    # -------------------------------------------------------------------------
    periods_3y = build_periods(3)
    print(f"\nBuilding 3-year panel data ({len(periods_3y)} periods)...")
    df_3y = wide_to_aggregated_panel(df_wide, periods_3y)
    print(f"  Shape: {df_3y.shape[0]:,} rows x {df_3y.shape[1]} columns")
    print(f"  Unique cities: {df_3y['city_id'].nunique():,}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df_3y.to_csv(OUTPUT_3Y, index=False, encoding="utf-8")
    print(f"  Saved: {OUTPUT_3Y}")

    # -------------------------------------------------------------------------
    # 5-year aggregated panel
    # -------------------------------------------------------------------------
    periods_5y = build_periods(5)
    print(f"\nBuilding 5-year panel data ({len(periods_5y)} periods)...")
    df_5y = wide_to_aggregated_panel(df_wide, periods_5y)
    print(f"  Shape: {df_5y.shape[0]:,} rows x {df_5y.shape[1]} columns")
    print(f"  Unique cities: {df_5y['city_id'].nunique():,}")

    df_5y.to_csv(OUTPUT_5Y, index=False, encoding="utf-8")
    print(f"  Saved: {OUTPUT_5Y}")

    # -------------------------------------------------------------------------
    # Validation
    # -------------------------------------------------------------------------
    wide_total = df_wide[year_cols].sum().sum()
    panel_3y_total = df_3y["patent_count"].sum()
    panel_5y_total = df_5y["patent_count"].sum()

    print(f"\nValidation:")
    print(f"  Total patents (wide):     {wide_total:,.2f}")
    print(f"  Total patents (3y panel): {panel_3y_total:,.2f}  Match: {abs(wide_total - panel_3y_total) < 1e-6}")
    print(f"  Total patents (5y panel): {panel_5y_total:,.2f}  Match: {abs(wide_total - panel_5y_total) < 1e-6}")


if __name__ == "__main__":
    main()
