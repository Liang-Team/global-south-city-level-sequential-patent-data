"""
@Author  : Jan Meyerhoff-Liang
@File    : domain_definitions.py
@Time    : 05/02/2026 14:18
@Desc    : CPC prefixes and IPC-linked technology fields for domain tagging (single source of truth).

Single source of truth for domain tagging used by:
- Network prep step 2 (network_utils.network_domain_split; CPC + IPC technology fields)
- Sequence cleaning: 02_build_domain_subsets_with_cpc_ipc.py (keep definitions aligned)

Domain membership for a patent application is the union of:
1) CPC evidence — first three characters of cpc_class_symbol (from cpc_all.txt)
2) IPC-side evidence — WIPO technology field labels in tech_all.txt (column techn_field)

A patent may belong to several domains; downstream scripts write one file per domain
and may duplicate rows across files when appln_id matches multiple domains.

Ordered pipeline: 03_network_related/00_network_prep/run_network_prep.py
"""

from __future__ import annotations

from typing import Dict, Set, Tuple

# Stable iteration order for logging and writing outputs.
DOMAIN_ORDER: Tuple[str, ...] = (
    "computing",
    "environmental_technology",
    "medicine",
)

# CPC: match first three characters of CPC class symbol (same as sequence pipeline).
CPC_PREFIXES: Dict[str, Set[str]] = {
    "computing": {"G06", "G08", "G11", "G16"},
    "environmental_technology": {"Y02", "Y04"},
    "medicine": {"A61"},
}

# IPC-linked technology-field labels from tech_all.txt (conservative, high-precision mapping).
IPC_TECH_FIELDS: Dict[str, Set[str]] = {
    "computing": {
        "Computer technology",
        "Digital communication",
        "Telecommunications",
        "Basic communication processes",
        "IT methods for management",
    },
    "environmental_technology": {
        "Environmental technology",
    },
    "medicine": {
        "Medical technology",
        "Pharmaceuticals",
        "Biotechnology",
    },
}

assert set(DOMAIN_ORDER) == set(CPC_PREFIXES) == set(IPC_TECH_FIELDS), (
    "DOMAIN_ORDER, CPC_PREFIXES, and IPC_TECH_FIELDS must name the same domains"
)
