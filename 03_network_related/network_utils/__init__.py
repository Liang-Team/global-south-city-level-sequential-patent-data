"""
@Author  : Jan Meyerhoff-Liang
@File    : __init__.py
@Time    : 03/02/2026 08:12
@Desc    : Package overview for network_utils helpers.

Shared code for network analysis under 03_network_related.

- network_paths: canonical CSV paths (all-inventors table, domain outputs, CPC/tech sources)
- network_country_utils: country / continent helpers for notebooks and scripts
- domain_definitions: CPC + IPC technology-field domain rules
- network_all_inventors_export: prep step 1
- network_domain_split: prep step 2
- inventor_network_by_domain: prep step 3 (metric-agnostic inventor graphs)
- city_network_by_domain: prep step 4 (city graphs + CSV windows; optional PNGs via prep_city_network_by_domain/visualize_prep_city_network_maps.py)

Orchestration: 00_network_prep/run_network_prep.py (--step all | graphs | full | 1–4)
"""
