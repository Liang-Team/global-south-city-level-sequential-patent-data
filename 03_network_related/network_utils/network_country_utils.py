# pyright: reportMissingImports=false
"""
@Author  : Jan Meyerhoff-Liang
@File    : network_country_utils.py
@Time    : 07/02/2026 15:52
@Desc    : Country and continent resolution, metadata maps, and project-root discovery.

Shared country/continent utilities for network analysis notebooks/scripts.

Filesystem paths: network_utils.network_paths. Ordered prep pipeline:
03_network_related/00_network_prep/run_network_prep.py

This module centralizes:
- project-root discovery
- loading Global South country definitions from single source of truth
- metadata map building from reference city CSVs
- country name -> ISO2 code resolution (reference data, pycountry, manual fallback)
- continent inference from country codes
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional, Tuple
import sys


try:
    import pycountry  # type: ignore
    HAS_PYCOUNTRY = True
except Exception:
    pycountry = None
    HAS_PYCOUNTRY = False


def find_project_root(start: Path) -> Path:
    """Find repository root by locating required top-level folders."""
    current = start.resolve()
    for p in [current, *current.parents]:
        if (p / "data").exists() and (p / "03_network_related").exists():
            return p
    raise FileNotFoundError(f"Could not locate project root from: {start}")


PROJECT_ROOT = find_project_root(Path(__file__).resolve().parent)
GLOBAL_SOUTH_DIR = PROJECT_ROOT / "01_general_global_south" / "00_data_cleaning"
if str(GLOBAL_SOUTH_DIR) not in sys.path:
    sys.path.insert(0, str(GLOBAL_SOUTH_DIR))

from global_south_countries import (  # noqa: E402
    AFRICAN_COUNTRY_CODES,
    LATIN_AMERICA_COUNTRY_CODES,
    EURASIAN_DEVELOPING_COUNTRY_CODES,
    OCEANIA_DEVELOPING_COUNTRY_CODES,
)


# Common non-Global-South codes used in the project.
EUROPE_CODES = {
    "AT", "BE", "BG", "HR", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU",
    "IS", "IE", "IT", "LI", "LV", "LT", "LU", "MT", "NL", "NO", "PL", "PT",
    "RO", "SK", "SI", "ES", "SE", "CH", "GB", "RU", "BY", "UA", "MD",
}
NORTH_AMERICA_CODES = {"CA", "US"}
ASIA_DEVELOPED_CODES = {"JP", "KR", "IL", "SG"}
OCEANIA_DEVELOPED_CODES = {"AU", "NZ"}

# English labels used in city edge CSVs (`country_1` / `country_2`) when pycountry is absent
# and the quintiles reference CSV is Global-South-centric (no metadata row for these countries).
ENGLISH_COUNTRY_NAME_TO_ISO2: Dict[str, str] = {
    "Afghanistan": "AF",
    "Argentina": "AR",
    "Australia": "AU",
    "Austria": "AT",
    "Belgium": "BE",
    "Brazil": "BR",
    "Bulgaria": "BG",
    "Canada": "CA",
    "Chile": "CL",
    "China": "CN",
    "Czech Republic": "CZ",
    "Denmark": "DK",
    "Finland": "FI",
    "France": "FR",
    "Germany": "DE",
    "Greece": "GR",
    "Hungary": "HU",
    "India": "IN",
    "Ireland": "IE",
    "Israel": "IL",
    "Italy": "IT",
    "Japan": "JP",
    "Liechtenstein": "LI",
    "Mexico": "MX",
    "Netherlands": "NL",
    "New Zealand": "NZ",
    "Norway": "NO",
    "Poland": "PL",
    "Portugal": "PT",
    "Romania": "RO",
    "Russia": "RU",
    "Slovakia": "SK",
    "Slovenia": "SI",
    "South Africa": "ZA",
    "South Korea": "KR",
    "Spain": "ES",
    "Sweden": "SE",
    "Switzerland": "CH",
    "Turkey": "TR",
    "United Kingdom": "GB",
    "United States": "US",
}

# Project-specific name overrides not covered by ENGLISH_COUNTRY_NAME_TO_ISO2.
MANUAL_COUNTRY_NAME_TO_ISO2: Dict[str, str] = {
    "Isle of Man": "GB",
}


def build_city_country_metadata(ref_df) -> Tuple[Dict[Tuple[str, str], Dict[str, str]], Dict[str, Dict[str, str]]]:
    """Build city-level and country-level metadata maps from reference dataframe."""
    city_metadata: Dict[Tuple[str, str], Dict[str, str]] = {}
    country_metadata: Dict[str, Dict[str, str]] = {}

    for _, row in ref_df.iterrows():
        city = str(row.get("city", "")).strip()
        country_name = str(row.get("country_name", "")).strip()
        country_code = str(row.get("country_code", "")).strip().upper()
        continent = str(row.get("continent", "")).strip()

        city_key = (city, country_name)
        if city_key not in city_metadata:
            city_metadata[city_key] = {
                "country_code": country_code,
                "continent": continent,
            }

        if country_name and country_name not in country_metadata:
            country_metadata[country_name] = {
                "country_code": country_code,
                "continent": continent,
            }

    return city_metadata, country_metadata


def normalize_country_code(country_code: Optional[str]) -> Optional[str]:
    """Normalize special country code cases used in this project."""
    if country_code is None:
        return None
    code = str(country_code).strip().upper()
    if code in {"", "UNKNOWN", "NAN"}:
        return None
    # Isle of Man -> United Kingdom in project convention
    if code == "IM":
        return "GB"
    return code


def get_country_code_from_name(
    country_name: Optional[str],
    country_metadata: Dict[str, Dict[str, str]],
    *,
    strict: bool = True,
) -> Optional[str]:
    """Resolve country name to ISO alpha-2 code with layered fallback.

    If strict=True and the country cannot be resolved, this function raises
    instead of returning None.
    """
    if country_name is None:
        if strict:
            raise ValueError("Cannot resolve country code: country_name is None")
        return None
    name = str(country_name).strip()
    if not name:
        if strict:
            raise ValueError("Cannot resolve country code: country_name is empty")
        return None

    # Only trust reference metadata when it yields a usable ISO2 code. Otherwise a stray /
    # incomplete row (same `country_name` key, empty or invalid `country_code`) would skip
    # pycountry and ENGLISH_COUNTRY_NAME_TO_ISO2 and incorrectly fail resolution.
    if name in country_metadata:
        meta_code = normalize_country_code(country_metadata[name].get("country_code"))
        if meta_code is not None:
            return meta_code

    if HAS_PYCOUNTRY:
        try:
            country = pycountry.countries.get(name=name)
            if country:
                return normalize_country_code(country.alpha_2)
            try:
                matches = pycountry.countries.search_fuzzy(name)
                if matches:
                    return normalize_country_code(matches[0].alpha_2)
            except LookupError:
                pass
        except Exception:
            pass

    if name in ENGLISH_COUNTRY_NAME_TO_ISO2:
        return normalize_country_code(ENGLISH_COUNTRY_NAME_TO_ISO2[name])

    if name in MANUAL_COUNTRY_NAME_TO_ISO2:
        return normalize_country_code(MANUAL_COUNTRY_NAME_TO_ISO2[name])

    if strict:
        raise ValueError(
            f"Cannot resolve country code for country_name={name!r}. "
            "Check reference mapping / pycountry / manual fallback."
        )
    return None


def get_continent_from_country_code(
    country_code: Optional[str],
    country_metadata: Dict[str, Dict[str, str]],
) -> str:
    """Infer continent from ISO alpha-2 country code.

    This module is intentionally strict: if continent cannot be inferred,
    it raises instead of returning 'Unknown'.
    """
    code = normalize_country_code(country_code)
    if code is None:
        raise ValueError("Cannot infer continent: country_code is None/empty")

    # Prefer explicit continent from reference metadata if available.
    for meta in country_metadata.values():
        if normalize_country_code(meta.get("country_code")) == code:
            continent = str(meta.get("continent", "")).strip()
            if continent and continent.lower() != "unknown":
                return continent
            break

    if code in AFRICAN_COUNTRY_CODES:
        return "Africa"
    if code in LATIN_AMERICA_COUNTRY_CODES:
        return "Latin America"
    if code in EURASIAN_DEVELOPING_COUNTRY_CODES:
        return "Asia"
    if code in OCEANIA_DEVELOPING_COUNTRY_CODES:
        return "Oceania"
    if code in EUROPE_CODES:
        return "Europe"
    if code in NORTH_AMERICA_CODES:
        return "North America"
    if code in ASIA_DEVELOPED_CODES:
        return "Asia"
    if code in OCEANIA_DEVELOPED_CODES:
        return "Oceania"

    raise ValueError(f"Cannot infer continent for country_code={code!r}")
