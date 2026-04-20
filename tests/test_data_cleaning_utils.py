"""
@Author  : Yuqi Liang 梁彧祺, Jan Meyerhoff-Liang
@File    : test_data_cleaning_utils.py
@Time    : 17/02/2026 15:40
@Desc    :

Unit tests for data cleaning utilities used in city name reconciliation.

These tests verify that cleaning functions behave correctly on small inputs,
without requiring the full dataset.

The checks cover:
- normalization of city names (e.g. removing special characters)
- correct handling of non-"n.a." cities
- mapping of "n.a." cities using rules or coordinates
- fallback behavior when mapping is not possible
- caching of coordinate-based lookups
- consistency of column renaming and output schema
- traceability metadata for mapping methods and edge cases
"""

import sys
from pathlib import Path
import pandas as pd


# Ensure we can import the module from cleaning package path.
MODULE_DIR = (
    Path(__file__).resolve().parents[1]
    / "01_general_global_south"
    / "00_data_cleaning"
)
sys.path.insert(0, str(MODULE_DIR))

# Clear module cache so we get fresh _coordinate_cache when needed
if "data_cleaning_utils" in sys.modules:
    del sys.modules["data_cleaning_utils"]

import data_cleaning_utils as dcu


def test_clean_city_name_removes_leading_special_chars():
    """clean_city_name should remove leading special characters like '//', '/', etc."""
    assert dcu.clean_city_name("//Khara Hais") == "Khara Hais"
    assert dcu.clean_city_name("/Mumbai") == "Mumbai"
    assert dcu.clean_city_name("\\Delhi") == "Delhi"
    assert dcu.clean_city_name("  //Khara Hais  ") == "Khara Hais"
    assert dcu.clean_city_name("Mumbai/") == "Mumbai"
    assert dcu.clean_city_name("//Khara Hais//") == "Khara Hais"
    # Already clean cities should remain unchanged
    assert dcu.clean_city_name("Khara Hais") == "Khara Hais"
    assert dcu.clean_city_name("Mumbai") == "Mumbai"
    # Empty or None should return empty string
    assert dcu.clean_city_name("") == ""
    assert dcu.clean_city_name(None) == ""


def test_non_na_city_unchanged():
    """Non 'n.a.' cities should be left unchanged."""
    row = pd.Series({"city": "Mumbai", "name_1": "Maharashtra", "name_2": "Mumbai", "lat": 19.0, "lng": 72.9})
    assert dcu.map_na_city_to_actual_city(row) == "Mumbai"

    row2 = pd.Series({"city": "Bangalore", "name_2": "Bangalore Urban", "lat": 12.97, "lng": 77.59})
    assert dcu.map_na_city_to_actual_city(row2) == "Bangalore"


def test_city_name_cleaned_before_na_mapping():
    """Cities with leading special characters should be cleaned before 'n.a.' mapping."""
    # City with leading slashes should be cleaned first
    row = pd.Series({
        "city": "//Khara Hais",
        "name_1": "Western Cape",
        "name_2": "",
        "lat": None,
        "lng": None,
    })
    # After cleaning, it should return "Khara Hais" (not "n.a." since it doesn't start with "n.a.")
    result = dcu.map_na_city_to_actual_city(row)
    assert result == "Khara Hais", f"Expected 'Khara Hais', got '{result}'"


def test_na_city_mapped_by_name_2():
    """n.a. cities with name_2 matching hardcoded rules should be mapped without API."""
    row = pd.Series({
        "city": "n.a. (1565)",
        "name_1": "Maharashtra",
        "name_2": "Mumbai Suburban",
        "lat": 19.1247,
        "lng": 72.9488,
    })
    assert dcu.map_na_city_to_actual_city(row) == "Mumbai"

    row2 = pd.Series({
        "city": "n.a. (2050)",
        "name_2": "Bangalore",
        "lat": 12.99,
        "lng": 77.6,
    })
    assert dcu.map_na_city_to_actual_city(row2) == "Bangalore"

    row3 = pd.Series({
        "city": "n.a. ( 1612)",
        "name_2": "Raigarh",
        "lat": 19.07,
        "lng": 73.12,
    })
    # Raigarh not in name_2 list; (19.07, 73.12) is just outside Mumbai lng range (73.0).
    # So result is either from API (if key set) or "".
    result = dcu.map_na_city_to_actual_city(row3)
    assert isinstance(result, str) and ("n.a." not in result.lower())


def test_na_city_mapped_by_coordinate_range():
    """n.a. cities with coordinates in known ranges should be mapped without API."""
    # Mumbai range
    row = pd.Series({
        "city": "n.a. (999)",
        "name_2": "Some District",
        "lat": 19.1,
        "lng": 72.85,
    })
    assert dcu.map_na_city_to_actual_city(row) == "Mumbai"

    # Delhi range
    row2 = pd.Series({
        "city": "n.a. (100)",
        "name_2": "Unknown",
        "lat": 28.6,
        "lng": 77.2,
    })
    assert dcu.map_na_city_to_actual_city(row2) == "Delhi"


def test_na_city_no_coords_returns_empty():
    """n.a. city with no coordinates and no name_2 match should become empty string."""
    row = pd.Series({
        "city": "n.a. (123)",
        "name_2": "Unknown District",
        "lat": None,
        "lng": None,
    })
    assert dcu.map_na_city_to_actual_city(row) == ""


def test_can_map_without_api():
    """_can_map_without_api should return True for name_2 or coord matches."""
    assert dcu._can_map_without_api("Mumbai Suburban", None, None) is True
    assert dcu._can_map_without_api("Bangalore", 12.9, 77.6) is True
    assert dcu._can_map_without_api("", 19.1, 72.9) is True   # Mumbai range (19.0-19.3, 72.7-73.0)
    assert dcu._can_map_without_api("Unknown", 19.07, 72.9) is True   # inside Mumbai range

    # Coordinates outside known ranges and name_2 not in list -> need API
    # (19.07, 73.12) has lng 73.12 > 73.0 so outside Mumbai range; Raigarh not in name_2 list
    assert dcu._can_map_without_api("Raigarh", 19.07, 73.12) is False
    assert dcu._can_map_without_api("Some District", 32.73, 74.86) is False  # Jammu, not in list


def test_clean_data_renames_columns():
    """clean_data should rename name_0 -> country_name, ctry_code -> country_code."""
    df = pd.DataFrame({
        "city": ["Mumbai", "Delhi"],
        "name_0": ["India", "India"],
        "ctry_code": ["IN", "IN"],
        "name_1": ["Maharashtra", "Delhi"],
        "name_2": ["Mumbai", "Delhi"],
        "lat": [19.0, 28.6],
        "lng": [72.9, 77.2],
    })
    out = dcu.clean_data(df, verbose=False)
    assert "country_name" in out.columns
    assert "country_code" in out.columns
    assert "name_0" not in out.columns
    assert "ctry_code" not in out.columns
    assert out["country_name"].tolist() == ["India", "India"]
    assert out["country_code"].tolist() == ["IN", "IN"]


def test_clean_data_maps_na_by_name_2():
    """clean_data should map n.a. cities via name_2 without needing API."""
    df = pd.DataFrame({
        "city": ["n.a. (1)", "n.a. (2)"],
        "name_0": ["India", "India"],
        "ctry_code": ["IN", "IN"],
        "name_1": ["Maharashtra", "Karnataka"],
        "name_2": ["Mumbai Suburban", "Bangalore Urban"],
        "lat": [19.1, 12.97],
        "lng": [72.9, 77.59],
    })
    out = dcu.clean_data(df, verbose=False)
    assert out["city"].tolist() == ["Mumbai", "Bangalore"]


def test_cache_reuses_result():
    """Same (lat, lng) should reuse cached result and not call API twice."""
    from unittest.mock import patch

    # Clear cache to start fresh
    dcu._coordinate_cache.clear()

    call_count = [0]

    def fake_get(*args, **kwargs):
        call_count[0] += 1
        class FakeResponse:
            def raise_for_status(self):
                pass
            def json(self):
                return {
                    "local_results": [
                        {"address": "123 Main St, Navi Mumbai, Maharashtra 400701"},
                        {"address": "456 Other St, Navi Mumbai, Maharashtra 400702"},
                    ]
                }
        return FakeResponse()

    # Patch requests.get in the module that uses it
    with patch.object(dcu.requests, "get", side_effect=fake_get):
        # Two rows with same coordinates (Jammu - not in hardcoded coord ranges)
        row1 = pd.Series({
            "city": "n.a. (16)",
            "name_1": "Jammu and Kashmir",
            "name_2": "Jammu",
            "lat": 32.7384,
            "lng": 74.8653,
        })
        row2 = pd.Series({
            "city": "n.a. (17)",
            "name_1": "Jammu and Kashmir",
            "name_2": "Jammu",
            "lat": 32.7384,
            "lng": 74.8653,
        })

        r1 = dcu.map_na_city_to_actual_city(row1)
        r2 = dcu.map_na_city_to_actual_city(row2)

        assert r1 == r2, f"Same coords should give same result: {r1!r} vs {r2!r}"
        assert call_count[0] == 1, f"Expected 1 API call (2nd from cache), got {call_count[0]}"

    dcu._coordinate_cache.clear()


def test_clean_data_integration():
    """Full integration: mix of n.a. (mapped by name_2), non-n.a., and column rename."""
    df = pd.DataFrame({
        "city": ["Mumbai", "n.a. (100)", "n.a. (200)", "Delhi"],
        "name_0": ["India", "India", "India", "India"],
        "ctry_code": ["IN", "IN", "IN", "IN"],
        "name_1": ["Maharashtra", "Karnataka", "Maharashtra", "Delhi"],
        "name_2": ["Mumbai", "Bangalore Urban", "Pune", "Delhi"],
        "lat": [19.0, 12.97, 18.5, 28.6],
        "lng": [72.9, 77.59, 73.8, 77.2],
    })
    out = dcu.clean_data(df, verbose=False)
    assert out["city"].tolist() == ["Mumbai", "Bangalore", "Pune", "Delhi"]
    assert "country_name" in out.columns and out["country_name"].iloc[0] == "India"


def test_clean_data_cleans_city_names():
    """clean_data should clean city names by removing leading/trailing special characters."""
    df = pd.DataFrame({
        "city": ["//Khara Hais", "/Mumbai", "Delhi\\", "//Khara Hais//"],
        "name_0": ["South Africa", "India", "India", "South Africa"],
        "ctry_code": ["ZA", "IN", "IN", "ZA"],
        "name_1": ["", "", "", ""],
        "name_2": ["", "", "", ""],
        "lat": [None, None, None, None],
        "lng": [None, None, None, None],
    })
    out = dcu.clean_data(df, verbose=False)
    assert out["city"].iloc[0] == "Khara Hais", f"Expected 'Khara Hais', got '{out['city'].iloc[0]}'"
    assert out["city"].iloc[1] == "Mumbai"
    assert out["city"].iloc[2] == "Delhi"
    assert out["city"].iloc[3] == "Khara Hais"


def test_clean_data_drops_empty_city_rows():
    """clean_data drops rows with empty city and reports distinct inventors/applns."""
    df = pd.DataFrame({
        "city": ["n.a. (1)", "n.a. (2)", "n.a. (3)"],
        "name_0": ["India", "India", "India"],
        "ctry_code": ["IN", "IN", "IN"],
        "name_1": ["MH", "XX", "XX"],
        "name_2": ["Mumbai", "Unknown", "Unknown"],
        "lat": [19.0, None, None],
        "lng": [72.9, None, None],
        "person_id": [100, 201, 201],
        "appln_id": [1, 2, 2],
    })
    out = dcu.clean_data(df, verbose=False)
    assert len(out) == 1
    assert out["city"].iloc[0] == "Mumbai"
    assert (out["city"].astype(str).str.strip() == "").sum() == 0


def test_map_na_city_with_metadata_records_method():
    """map_na_city_with_metadata should store method labels for reconciled rows."""
    row_rule = pd.Series({
        "city": "n.a. (1565)",
        "name_1": "Maharashtra",
        "name_2": "Mumbai Suburban",
        "lat": 19.1247,
        "lng": 72.9488,
    })
    out_rule = dcu.map_na_city_with_metadata(row_rule)
    assert out_rule["city"] == "Mumbai"
    assert out_rule["mapping_method"] in {"region_rule", "bounding_box"}
    assert isinstance(out_rule["is_borderline_case"], bool)

    row_original = pd.Series({
        "city": "Mumbai",
        "name_2": "Mumbai",
        "lat": 19.1,
        "lng": 72.9,
    })
    out_original = dcu.map_na_city_with_metadata(row_original)
    assert out_original["mapping_method"] == "original"


def test_borderline_case_is_flagged_near_box_boundary():
    """Coordinates near known bounding-box edges should be recorded as borderline."""
    row = pd.Series({
        "city": "n.a. (999)",
        "name_2": "Unknown District",
        "lat": 19.299,   # near Mumbai upper lat bound (19.3)
        "lng": 72.85,
    })
    out = dcu.map_na_city_with_metadata(row)
    assert out["city"] == "Mumbai"
    assert out["is_borderline_case"] is True
    assert out["borderline_note"] == "near_metropolitan_boundary"


def test_clean_data_adds_traceability_columns():
    """clean_data should persist mapping method and borderline metadata columns."""
    df = pd.DataFrame({
        "city": ["n.a. (1)", "Mumbai"],
        "name_0": ["India", "India"],
        "ctry_code": ["IN", "IN"],
        "name_1": ["Maharashtra", "Maharashtra"],
        "name_2": ["Mumbai Suburban", "Mumbai"],
        "lat": [19.1247, 19.1],
        "lng": [72.9488, 72.9],
    })
    out = dcu.clean_data(df, verbose=False)
    for col in ["city_mapping_method", "is_borderline_case", "borderline_note"]:
        assert col in out.columns
    assert set(out["city_mapping_method"]).issubset(
        {"original", "region_rule", "bounding_box", "api_reverse_geocoding", "unresolved"}
    )
