# Data Dictionary

This file documents shared variables used across all analytical formats.

## Required Columns

- `city_id`: Stable city identifier in the format `city_countrycode`.
- `city`: Standardized city name.
- `country_code`: ISO alpha-2 country code.
- `year`: Calendar year for annual datasets.
- `period`: Time period token for aggregated windows (`y3`, `y5`).

## Format-Specific Variables

- `patent_count`: Patent applications in city-period (panel patent-count format).
- `state`: Categorical sequence state (quintile or no-patent state).
- `centrality_value`: Network centrality score by city-period.
- `weight`: Edge weight for collaboration network edges.

## Notes

- Time windows are standardized to `annual`, `y3`, and `y5`.
- Analytical formats are standardized to `sequence`, `network`, `sequence_network`, and `panel`.
