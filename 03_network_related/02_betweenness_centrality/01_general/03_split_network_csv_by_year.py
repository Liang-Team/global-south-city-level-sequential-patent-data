"""
@Author  : Yuqi Liang 梁彧祺
@File    : 03_split_network_csv_by_year.py
@Time    : 16/02/2026 09:17
@Desc    : 
Split inventor and city network CSV files by year and time windows.

This script reads the combined network files and splits them into:
1. Annual files (1-year windows)
2. 3-year non-overlapping windows (1980-1982, 1983-1985, ...)
3. 5-year non-overlapping windows (1980-1984, 1985-1989, ...)

Original files are not modified.

Output structure (betweenness, general network):
    data/02_analysis_ready/network/general/annual/betweenness/
    data/02_analysis_ready/network/general/y3/betweenness/
    data/02_analysis_ready/network/general/y5/betweenness/
"""

from pathlib import Path
import pandas as pd


def find_project_root(start: Path) -> Path:
    """Find repository root by locating required top-level folders."""
    current = start.resolve()
    for p in [current, *current.parents]:
        if (p / "data").exists() and (p / "03_network_related").exists():
            return p
    raise FileNotFoundError(f"Could not locate project root from: {start}")


def split_csv_by_year(input_file: Path, output_dir: Path, file_prefix: str):
    """
    Split a CSV file by year column (annual windows).
    
    Args:
        input_file: Path to input CSV file (must have 'year' column)
        output_dir: Directory to save split files
        file_prefix: Prefix for output filenames (e.g., 'inventor_network_nodes')
    """
    print(f"\nProcessing {input_file.name} (annual)...")
    
    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Read CSV file
    print(f"  Loading {input_file.name}...")
    df = pd.read_csv(input_file, encoding="utf-8", low_memory=False)
    
    if 'year' not in df.columns:
        print(f"  WARNING: 'year' column not found in {input_file.name}, skipping...")
        return
    
    # Get unique years
    years = sorted(df['year'].unique())
    print(f"  Found {len(years)} years: {years[0]} to {years[-1]}")
    
    # Split by year
    for i, year in enumerate(years, 1):
        year_data = df[df['year'] == year].copy()
        
        # Output filename
        output_file = output_dir / f"{file_prefix}_{year}.csv"
        
        # Save to CSV
        year_data.to_csv(output_file, index=False, encoding="utf-8")
        
        if i % 5 == 0 or i == len(years):
            print(f"    Progress: {i}/{len(years)} years processed")
    
    print(f"  ✓ Saved {len(years)} files to {output_dir}")


def aggregate_by_window(df: pd.DataFrame, window_size: int, start_year: int, end_year: int) -> pd.DataFrame:
    """
    Aggregate data by non-overlapping time windows.
    
    For nodes: Keep all unique nodes that appear in the window (deduplicate).
    For edges: Sum weights for edges that appear multiple times across years in the window.
    
    Examples:
        window_size=3: 1980-1982, 1983-1985, 1986-1988, ...
        window_size=5: 1980-1984, 1985-1989, 1990-1994, ...
    
    Args:
        df: DataFrame with 'year' column
        window_size: Size of the window (3 or 5)
        start_year: Starting year
        end_year: Ending year
    
    Returns:
        DataFrame with aggregated data, adding 'period' column
    """
    aggregated_data = []
    
    # Non-overlapping windows: step by window_size
    for start in range(start_year, end_year + 1, window_size):
        end = min(start + window_size - 1, end_year)
        if end < start:
            continue
        
        # Filter data for this window
        window_data = df[df['year'].between(start, end)].copy()
        
        if len(window_data) == 0:
            continue
        
        # Determine if this is a nodes file or edges file
        is_nodes_file = False
        if 'person_id' in df.columns:
            # Inventor nodes file
            is_nodes_file = True
            # Keep unique nodes (person_id, city, country) - take the most recent year's data for each person
            window_data = window_data.sort_values('year', ascending=False)
            window_data = window_data.drop_duplicates(subset=['person_id'], keep='first')
            # Remove year column since we'll use period instead
            if 'year' in window_data.columns:
                window_data = window_data.drop(columns=['year'])
        elif (
            'city' in df.columns
            and 'country_code' in df.columns
            and 'country_name' in df.columns
            and 'person_id' not in df.columns
        ):
            # City nodes file
            is_nodes_file = True
            # Keep unique nodes (city, country_code, country_name) - take the most recent year's data
            window_data = window_data.sort_values('year', ascending=False)
            window_data = window_data.drop_duplicates(
                subset=['city', 'country_code', 'country_name'],
                keep='first',
            )
            # Remove year column since we'll use period instead
            if 'year' in window_data.columns:
                window_data = window_data.drop(columns=['year'])
        elif (
            'city' in df.columns
            and 'country' in df.columns
            and 'person_id' not in df.columns
            and 'city_1' not in df.columns
        ):
            # City nodes: (year, city, country) — output of 02_construct_cross_city_collaboration_network.ipynb
            is_nodes_file = True
            window_data = window_data.sort_values('year', ascending=False)
            window_data = window_data.drop_duplicates(subset=['city', 'country'], keep='first')
            if 'year' in window_data.columns:
                window_data = window_data.drop(columns=['year'])
        elif 'person_id_1' in df.columns:
            # Inventor edges file - aggregate weights
            window_data = window_data.groupby(['person_id_1', 'person_id_2'], as_index=False)['weight'].sum()
            # Remove year column since we'll use period instead
            if 'year' in window_data.columns:
                window_data = window_data.drop(columns=['year'])
        elif 'city_1' in df.columns and 'country_code_1' in df.columns:
            # City edges with split country_code / country_name columns
            window_data = window_data.groupby(
                [
                    'city_1',
                    'country_code_1',
                    'country_name_1',
                    'city_2',
                    'country_code_2',
                    'country_name_2',
                ],
                as_index=False,
            )['weight'].sum()
            if 'year' in window_data.columns:
                window_data = window_data.drop(columns=['year'])
        elif 'city_1' in df.columns and 'country_1' in df.columns:
            # City edges: (year, city_1, country_1, city_2, country_2, weight)
            window_data = window_data.groupby(
                ['city_1', 'country_1', 'city_2', 'country_2'],
                as_index=False,
            )['weight'].sum()
            if 'year' in window_data.columns:
                window_data = window_data.drop(columns=['year'])
        else:
            # Unknown format, skip aggregation but keep year column
            pass
        
        # Add period label
        window_data['period'] = f"{start}-{end}"
        aggregated_data.append(window_data)
    
    if not aggregated_data:
        return pd.DataFrame()
    
    result = pd.concat(aggregated_data, ignore_index=True)
    return result


def split_csv_by_window(input_file: Path, output_dir: Path, file_prefix: str, window_size: int):
    """
    Split a CSV file by non-overlapping time windows (3-year or 5-year).
    
    Args:
        input_file: Path to input CSV file (must have 'year' column)
        output_dir: Directory to save split files
        file_prefix: Prefix for output filenames
        window_size: Size of the window (3 or 5)
    """
    window_name = f"{window_size}year"
    print(f"\nProcessing {input_file.name} ({window_size}-year rolling windows)...")
    
    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Read CSV file
    print(f"  Loading {input_file.name}...")
    df = pd.read_csv(input_file, encoding="utf-8", low_memory=False)
    
    if 'year' not in df.columns:
        print(f"  WARNING: 'year' column not found in {input_file.name}, skipping...")
        return
    
    # Get year range
    years = sorted(df['year'].unique())
    start_year = int(years[0])
    end_year = int(years[-1])
    print(f"  Year range: {start_year} to {end_year}")
    
    # Aggregate by rolling windows
    aggregated_df = aggregate_by_window(df, window_size, start_year, end_year)
    
    if len(aggregated_df) == 0:
        print(f"  WARNING: No data after aggregation, skipping...")
        return
    
    # Split by period
    periods = sorted(aggregated_df['period'].unique())
    print(f"  Found {len(periods)} {window_size}-year windows")
    
    for i, period in enumerate(periods, 1):
        period_data = aggregated_df[aggregated_df['period'] == period].copy()
        
        # Remove 'year' column if it exists (we use 'period' instead)
        if 'year' in period_data.columns:
            period_data = period_data.drop(columns=['year'])
        
        # Output filename
        output_file = output_dir / f"{file_prefix}_{period}.csv"
        
        # Save to CSV
        period_data.to_csv(output_file, index=False, encoding="utf-8")
        
        if i % 5 == 0 or i == len(periods):
            print(f"    Progress: {i}/{len(periods)} windows processed")
    
    print(f"  ✓ Saved {len(periods)} files to {output_dir}")


def main():
    """Main function to split all network files by year and time windows."""
    
    # Set up paths
    BASE = find_project_root(Path(__file__).resolve().parent)
    DATA_ROOT = BASE / "data" / "02_analysis_ready" / "network" / "general"
    DATA_DIR = DATA_ROOT / "annual" / "betweenness"
    
    # Output directories
    OUTPUT_YEAR = DATA_ROOT / "annual" / "betweenness"
    OUTPUT_3YEAR = DATA_ROOT / "y3" / "betweenness"
    OUTPUT_5YEAR = DATA_ROOT / "y5" / "betweenness"
    
    # Input files
    INV_NODES = DATA_DIR / "inventor_network_nodes.csv"
    INV_EDGES = DATA_DIR / "inventor_network_edges.csv"
    CITY_NODES = DATA_DIR / "city_network_nodes.csv"
    CITY_EDGES = DATA_DIR / "city_network_edges.csv"
    
    # Verify input files exist
    input_files = [INV_NODES, INV_EDGES, CITY_NODES, CITY_EDGES]
    for file in input_files:
        if not file.exists():
            raise FileNotFoundError(f"Input file not found: {file}")
    
    print("=" * 70)
    print("Splitting network CSV files by year and time windows")
    print("=" * 70)
    print(f"Input directory: {DATA_DIR}")
    print(f"\nOutput directories:")
    print(f"  - Annual (1-year):     {OUTPUT_YEAR}")
    print(f"  - 3-year windows:      {OUTPUT_3YEAR}")
    print(f"  - 5-year windows:      {OUTPUT_5YEAR}")
    print(f"\nOriginal files will NOT be modified.")
    
    # Process inventor network files
    print("\n" + "=" * 70)
    print("INVENTOR NETWORK")
    print("=" * 70)
    
    # Annual (1-year)
    print("\n[1] Annual windows (1-year):")
    split_csv_by_year(INV_NODES, OUTPUT_YEAR, "betweenness_general_annual_inventor_nodes")
    split_csv_by_year(INV_EDGES, OUTPUT_YEAR, "betweenness_general_annual_inventor_edges")
    
    # 3-year windows
    print("\n[2] 3-year non-overlapping windows:")
    split_csv_by_window(INV_NODES, OUTPUT_3YEAR, "betweenness_general_y3_inventor_nodes", 3)
    split_csv_by_window(INV_EDGES, OUTPUT_3YEAR, "betweenness_general_y3_inventor_edges", 3)
    
    # 5-year windows
    print("\n[3] 5-year non-overlapping windows:")
    split_csv_by_window(INV_NODES, OUTPUT_5YEAR, "betweenness_general_y5_inventor_nodes", 5)
    split_csv_by_window(INV_EDGES, OUTPUT_5YEAR, "betweenness_general_y5_inventor_edges", 5)
    
    # Process city network files
    print("\n" + "=" * 70)
    print("CITY NETWORK")
    print("=" * 70)
    
    # Annual (1-year)
    print("\n[1] Annual windows (1-year):")
    split_csv_by_year(CITY_NODES, OUTPUT_YEAR, "betweenness_general_annual_nodes")
    split_csv_by_year(CITY_EDGES, OUTPUT_YEAR, "betweenness_general_annual_edges")
    
    # 3-year windows
    print("\n[2] 3-year non-overlapping windows:")
    split_csv_by_window(CITY_NODES, OUTPUT_3YEAR, "betweenness_general_y3_nodes", 3)
    split_csv_by_window(CITY_EDGES, OUTPUT_3YEAR, "betweenness_general_y3_edges", 3)
    
    # 5-year windows
    print("\n[3] 5-year non-overlapping windows:")
    split_csv_by_window(CITY_NODES, OUTPUT_5YEAR, "betweenness_general_y5_nodes", 5)
    split_csv_by_window(CITY_EDGES, OUTPUT_5YEAR, "betweenness_general_y5_edges", 5)
    
    print("\n" + "=" * 70)
    print("✓ All files split successfully!")
    print("=" * 70)
    print(f"\nOutput structure:")
    print(f"  {DATA_ROOT}/")
    print(f"    ├── by_year/              # Annual (1-year windows)")
    print(f"    │   ├── inventor_network_nodes/")
    print(f"    │   ├── inventor_network_edges/")
    print(f"    │   ├── city_network_nodes/")
    print(f"    │   └── city_network_edges/")
    print(f"    ├── by_3year/             # 3-year non-overlapping windows")
    print(f"    │   ├── inventor_network_nodes/")
    print(f"    │   ├── inventor_network_edges/")
    print(f"    │   ├── city_network_nodes/")
    print(f"    │   └── city_network_edges/")
    print(f"    └── by_5year/             # 5-year non-overlapping windows")
    print(f"        ├── inventor_network_nodes/")
    print(f"        ├── inventor_network_edges/")
    print(f"        ├── city_network_nodes/")
    print(f"        └── city_network_edges/")


if __name__ == "__main__":
    main()
