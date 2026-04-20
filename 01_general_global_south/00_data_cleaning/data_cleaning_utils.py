"""
@Author  : Yuqi Liang 梁彧祺
@File    : data_cleaning_utils.py
@Time    : 17/02/2026 08:32
@Desc    : 
Data Cleaning Utilities

This module provides reusable functions for cleaning patent inventor data:
1. Mapping "n.a." city names to actual cities based on geographic information
   - Uses name_2 (region/district) mappings for known cities
   - Uses coordinate-based mappings for major cities
   - Uses Google Maps API (via SerpApi) as final fallback for unmapped cities
2. Renaming columns for consistency

API Key Configuration:
The SerpApi key is loaded from:
- Environment variable SERPAPI_KEY (highest priority)
- .env file in this directory (see .env.example)
See README_API_KEY.md for setup instructions.

These functions are used in:
- 01_select_those_in_global_south.ipynb
- 03_network_related/network_utils/network_all_inventors_export.py (step 1 of 00_network_prep/run_network_prep.py)
"""

import pandas as pd
import numpy as np
import requests
import time
import os
from pathlib import Path
from typing import Optional, Dict
from collections import Counter
import unicodedata

# Try to load API key from environment variable or .env file
def _load_api_key():
    """
    Load SerpApi key from:
    1. Environment variable SERPAPI_KEY (highest priority)
    2. .env file in the same directory as this script
    3. Raise error if not found
    """
    # First try environment variable
    api_key = os.getenv("SERPAPI_KEY")
    if api_key:
        return api_key
    
    # Try to load from .env file
    script_dir = Path(__file__).parent
    env_file = script_dir / ".env"
    
    if env_file.exists():
        try:
            # Try using python-dotenv if available
            try:
                from dotenv import load_dotenv
                load_dotenv(env_file)
                api_key = os.getenv("SERPAPI_KEY")
                if api_key:
                    return api_key
            except ImportError:
                # Fallback: simple parsing without dotenv
                with open(env_file, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            if '=' in line:
                                key, value = line.split('=', 1)
                                if key.strip() == 'SERPAPI_KEY':
                                    return value.strip()
        except Exception as e:
            pass
    
    # If still not found, raise helpful error
    raise ValueError(
        "SERPAPI_KEY not found. Please set it in one of the following ways:\n"
        "1. Set environment variable: export SERPAPI_KEY='your_key'\n"
        "2. Create a .env file in the data_cleaning directory with: SERPAPI_KEY=your_key\n"
        "   (See .env.example for reference)\n"
        f"   Expected location: {env_file}"
    )

# API configuration
_API_KEY_ERROR = None
try:
    SERPAPI_KEY = _load_api_key()
except ValueError as e:
    # Store error message but don't fail immediately (allow importing the module)
    SERPAPI_KEY = None
    _API_KEY_ERROR = str(e)

SERPAPI_URL = "https://serpapi.com/search.json"

# Cache for API results: key = "lat,lng" (6 decimal places), value = city name or None.
# If we already got a city from API for a coordinate, reuse it for later rows with the
# same coordinates — do not call the API again (saves quota and time).
_coordinate_cache: Dict[str, Optional[str]] = {}


def _strip_accents(text: str) -> str:
    """Return accent-insensitive lowercase text for robust matching."""
    if text is None:
        return ""
    normalized = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in normalized if not unicodedata.combining(c)).lower().strip()


def _map_city_by_coordinate_ranges(lat: Optional[float], lng: Optional[float]) -> Optional[str]:
    """Return mapped city for known coordinate ranges, otherwise None."""
    if lat is None or lng is None:
        return None
    if 19.0 <= lat <= 19.3 and 72.7 <= lng <= 73.0:
        return "Mumbai"
    if 12.8 <= lat <= 13.1 and 77.5 <= lng <= 77.8:
        return "Bangalore"
    if 18.4 <= lat <= 18.7 and 73.7 <= lng <= 74.0:
        return "Pune"
    if 17.3 <= lat <= 17.5 and 78.3 <= lng <= 78.5:
        return "Hyderabad"
    if 28.4 <= lat <= 28.8 and 77.0 <= lng <= 77.3:
        return "Delhi"
    if 12.9 <= lat <= 13.2 and 80.2 <= lng <= 80.3:
        return "Chennai"
    if 22.4 <= lat <= 22.7 and 88.2 <= lng <= 88.4:
        return "Kolkata"
    if -23.8 <= lat <= -23.4 and -46.8 <= lng <= -46.4:
        return "São Paulo"
    if -23.1 <= lat <= -22.8 and -43.4 <= lng <= -43.1:
        return "Rio de Janeiro"
    return None


def _name_2_mentions_city(name_2: str, city: str) -> bool:
    """Heuristic check whether name_2 directly indicates the mapped city."""
    n2 = _strip_accents(name_2)
    c = _strip_accents(city)
    if not n2 or not c:
        return False
    if c in n2 or n2 in c:
        return True
    aliases = {
        "bangalore": ["bengaluru"],
        "bengaluru": ["bangalore"],
        "kolkata": ["calcutta"],
        "calcutta": ["kolkata"],
        "sao paulo": ["são paulo"],
        "são paulo": ["sao paulo"],
        "belem": ["belém"],
        "belém": ["belem"],
        "goiania": ["goiânia"],
        "goiânia": ["goiania"],
    }
    for a in aliases.get(c, []):
        if a in n2:
            return True
    return False


def _detect_borderline_case(mapped_city: str, lat: Optional[float], lng: Optional[float]) -> tuple[bool, str]:
    """
    Flag borderline cases near metropolitan bounding-box edges.

    A case is marked borderline when coordinates are inside a known city box but
    within a small margin from any box boundary.
    """
    if lat is None or lng is None or not mapped_city:
        return False, ""

    boxes = {
        "Mumbai": (19.0, 19.3, 72.7, 73.0),
        "Bangalore": (12.8, 13.1, 77.5, 77.8),
        "Pune": (18.4, 18.7, 73.7, 74.0),
        "Hyderabad": (17.3, 17.5, 78.3, 78.5),
        "Delhi": (28.4, 28.8, 77.0, 77.3),
        "Chennai": (12.9, 13.2, 80.2, 80.3),
        "Kolkata": (22.4, 22.7, 88.2, 88.4),
        "São Paulo": (-23.8, -23.4, -46.8, -46.4),
        "Rio de Janeiro": (-23.1, -22.8, -43.4, -43.1),
    }
    box = boxes.get(mapped_city)
    if not box:
        return False, ""

    lat_min, lat_max, lng_min, lng_max = box
    in_box = lat_min <= lat <= lat_max and lng_min <= lng <= lng_max
    if not in_box:
        return False, ""

    # ~2-3 km order-of-magnitude margins (latitude/longitude degrees).
    lat_margin = 0.02
    lng_margin = 0.02
    near_lat_edge = min(abs(lat - lat_min), abs(lat - lat_max)) <= lat_margin
    near_lng_edge = min(abs(lng - lng_min), abs(lng - lng_max)) <= lng_margin
    if near_lat_edge or near_lng_edge:
        return True, "near_metropolitan_boundary"
    return False, ""


def map_na_city_with_metadata(row):
    """
    Map city names and record traceability metadata for reconciliation.

    Returns a dict with:
      - city
      - mapping_method: original | region_rule | bounding_box | api_reverse_geocoding | unresolved
      - is_borderline_case: bool
      - borderline_note: string
    """
    city_raw = str(row.get('city', '')) if pd.notna(row.get('city')) else ''
    city_clean = clean_city_name(city_raw)
    name_2 = str(row.get('name_2', '')) if pd.notna(row.get('name_2')) else ''
    lat = row.get('lat') if pd.notna(row.get('lat')) else None
    lng = row.get('lng') if pd.notna(row.get('lng')) else None

    if not city_clean.lower().startswith('n.a.'):
        return {
            "city": city_clean,
            "mapping_method": "original",
            "is_borderline_case": False,
            "borderline_note": "",
        }

    mapped_city = map_na_city_to_actual_city(row)
    if mapped_city == "":
        return {
            "city": "",
            "mapping_method": "unresolved",
            "is_borderline_case": False,
            "borderline_note": "",
        }

    # Infer mapping method from available evidence:
    # - If rules/known boxes cannot resolve without API, resolution must be API-based.
    # - Else distinguish region-rule vs coordinate-box by whether name_2 hints the city.
    if lat is not None and lng is not None and not _can_map_without_api(name_2, lat, lng):
        method = "api_reverse_geocoding"
    else:
        coord_city = _map_city_by_coordinate_ranges(lat, lng)
        if coord_city and mapped_city == coord_city and not _name_2_mentions_city(name_2, mapped_city):
            method = "bounding_box"
        else:
            method = "region_rule"

    is_borderline, borderline_note = _detect_borderline_case(mapped_city, lat, lng)
    return {
        "city": mapped_city,
        "mapping_method": method,
        "is_borderline_case": bool(is_borderline),
        "borderline_note": borderline_note,
    }


def _can_map_without_api(name_2: str, lat: Optional[float], lng: Optional[float]) -> bool:
    """
    Check if a city can be mapped without API call using hardcoded rules.
    
    Returns True if the city can be mapped using name_2 or coordinate ranges,
    False if API call is needed.
    """
    if not name_2:
        name_2 = ""
    name_2_lower = name_2.lower()
    
    # Check if name_2 matches any hardcoded mapping
    hardcoded_patterns = [
        'mumbai', 'bangalore', 'bengaluru', 'pune', 'ranga reddy', 'hyderabad',
        'delhi', 'chennai', 'madras', 'kolkata', 'calcutta', 'ahmedabad', 'surat',
        'jaipur', 'lucknow', 'kanpur', 'nagpur', 'indore', 'thane', 'patna',
        'vadodara', 'baroda', 'ghaziabad', 'ludhiana', 'agra', 'nashik', 'nasik',
        'faridabad', 'meerut', 'rajkot', 'varanasi', 'benares', 'srinagar',
        'amritsar', 'jodhpur', 'raipur', 'ranchi', 'gwalior', 'jabalpur',
        'coimbatore', 'vijayawada', 'madurai', 'visakhapatnam', 'vizag',
        'jamshedpur', 'allahabad', 'prayagraj', 'aurangabad', 'solapur',
        'bhubaneswar', 'mysore', 'mysuru', 'tiruchirappalli', 'trichy',
        'são paulo', 'sao paulo', 'rio de janeiro', 'belo horizonte',
        'brasília', 'brasilia', 'salvador', 'fortaleza', 'curitiba', 'recife',
        'porto alegre', 'belém', 'belem', 'goiânia', 'goiania', 'guarulhos', 'campinas'
    ]
    
    for pattern in hardcoded_patterns:
        if pattern in name_2_lower:
            return True
    
    # Check if coordinates match known major city ranges
    if lat is not None and lng is not None:
        known_ranges = [
            (19.0, 19.3, 72.7, 73.0),  # Mumbai
            (12.8, 13.1, 77.5, 77.8),  # Bangalore
            (18.4, 18.7, 73.7, 74.0),  # Pune
            (17.3, 17.5, 78.3, 78.5),  # Hyderabad
            (28.4, 28.8, 77.0, 77.3),  # Delhi
            (12.9, 13.2, 80.2, 80.3),  # Chennai
            (22.4, 22.7, 88.2, 88.4),  # Kolkata
            (-23.8, -23.4, -46.8, -46.4),  # São Paulo
            (-23.1, -22.8, -43.4, -43.1),  # Rio de Janeiro
        ]
        
        for lat_min, lat_max, lng_min, lng_max in known_ranges:
            if lat_min <= lat <= lat_max and lng_min <= lng <= lng_max:
                return True
    
    return False


def get_city_from_coordinates(lat: float, lng: float, name_1: str = "", name_2: str = "") -> Optional[str]:
    """
    Use Google Maps API (via SerpApi) to get city name from coordinates.
    
    Caching: If the same (lat, lng) was already looked up, the cached city name
    is returned and no API call is made. So repeated rows with the same
    coordinates only trigger one API search.
    
    Parameters:
    -----------
    lat : float
        Latitude
    lng : float
        Longitude
    name_1 : str, optional
        State/province name for context
    name_2 : str, optional
        Region/district name for context
    
    Returns:
    --------
    str or None
        City name if found, None otherwise
    """
    # Check if API key is configured
    if SERPAPI_KEY is None:
        error_msg = _API_KEY_ERROR or (
            "SERPAPI_KEY not found. Please set it in one of the following ways:\n"
            "1. Set environment variable: export SERPAPI_KEY='your_key'\n"
            "2. Create a .env file in the data_cleaning directory with: SERPAPI_KEY=your_key\n"
            "   (See .env.example for reference)"
        )
        raise ValueError(error_msg)
    
    # Reuse previous result if we already searched for this same coordinate.
    # Same (lat, lng) => same city, so no need to call the API again.
    cache_key = f"{lat:.6f},{lng:.6f}"
    if cache_key in _coordinate_cache:
        return _coordinate_cache[cache_key]
    
    # Rate limiting: small delay to avoid hitting API limits
    time.sleep(0.1)  # 100ms delay between API calls
    
    try:
        # Build query - search for places near the coordinates
        # Using coordinates with a nearby search to get local results
        params = {
            "engine": "google_maps",
            "q": "place",  # Generic query to get local results
            "ll": f"@{lat},{lng},15z",  # Coordinates with zoom level
            "nearby": f"{lat},{lng}",  # Force results near coordinates
            "api_key": SERPAPI_KEY,
            "type": "search"
        }
        
        response = requests.get(SERPAPI_URL, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        # Extract city from address in local_results
        cities_found = []
        if "local_results" in data and len(data["local_results"]) > 0:
            # Check multiple results to find consistent city name
            for result in data["local_results"][:5]:  # Check first 5 results
                address = result.get("address", "")
                if address:
                    # Address format varies by country:
                    # US: "Street, City, State ZIP"
                    # India: "Street, City, State PIN"
                    # Brazil: "Street, City - State, ZIP"
                    parts = [p.strip() for p in address.split(",")]
                    
                    # Try different parsing strategies
                    city_candidates = []
                    
                    # Strategy 1: Second component (most common)
                    if len(parts) >= 2:
                        city_candidate = parts[-2].strip()
                        # Remove ZIP/postal codes (all digits) and keep meaningful words
                        # Filter out pure numbers and very short abbreviations (likely state codes)
                        words = [w for w in city_candidate.split() 
                                if not w.isdigit() and len(w) > 2]
                        city_candidate = ' '.join(words)
                        if city_candidate and city_candidate.lower() not in ["n.a.", "na", ""]:
                            city_candidates.append(city_candidate)
                    
                    # Strategy 2: If address has more parts, try third from end
                    if len(parts) >= 3:
                        city_candidate = parts[-3].strip()
                        words = [w for w in city_candidate.split() 
                                if not w.isdigit() and len(w) > 2]
                        city_candidate = ' '.join(words)
                        if city_candidate and city_candidate.lower() not in ["n.a.", "na", ""]:
                            city_candidates.append(city_candidate)
                    
                    # Use the longest candidate (more likely to be city name)
                    if city_candidates:
                        city = max(city_candidates, key=len)
                        cities_found.append(city)
        
        # If we found cities, use the most common one
        if cities_found:
            # Count occurrences and use most frequent
            city_counts = Counter(cities_found)
            most_common_city = city_counts.most_common(1)[0][0]
            # Store so later rows with same coordinates reuse this result (no API call)
            _coordinate_cache[cache_key] = most_common_city
            return most_common_city
        
        # Cache None so we don't retry the same coordinates
        _coordinate_cache[cache_key] = None
        return None
        
    except requests.exceptions.RequestException as e:
        # Log error but don't fail - return None
        print(f"    Warning: API lookup failed for ({lat}, {lng}): {str(e)}")
        _coordinate_cache[cache_key] = None
        return None
    except Exception as e:
        # Log other errors
        print(f"    Warning: Unexpected error in API lookup for ({lat}, {lng}): {str(e)}")
        _coordinate_cache[cache_key] = None
        return None


def clean_city_name(city: str) -> str:
    """
    Clean city name by removing leading/trailing special characters and normalizing whitespace.
    
    Removes leading and trailing slashes, backslashes, and other special characters that may have
    been introduced during data import or processing (e.g., "//Khara Hais" -> "Khara Hais").
    
    This function is called before mapping "n.a." cities to ensure consistent city name format.
    
    Parameters:
    -----------
    city : str
        Raw city name
    
    Returns:
    --------
    str
        Cleaned city name with leading/trailing special characters removed and whitespace normalized
    
    Examples:
    --------
    >>> clean_city_name("//Khara Hais")
    'Khara Hais'
    >>> clean_city_name("/Mumbai")
    'Mumbai'
    >>> clean_city_name("  Delhi  ")
    'Delhi'
    >>> clean_city_name("Mumbai/")
    'Mumbai'
    """
    if not city or pd.isna(city):
        return ''
    
    city = str(city).strip()
    
    # Remove leading special characters (slashes, backslashes, pipes, dashes, underscores, dots)
    # Common patterns: "//", "/", "\\", "// ", etc.
    while city and city[0] in ['/', '\\', '|', '-', '_', '.']:
        city = city[1:].strip()
    
    # Remove trailing special characters
    while city and city[-1] in ['/', '\\', '|', '-', '_', '.']:
        city = city[:-1].strip()
    
    # Normalize multiple spaces to single space
    city = ' '.join(city.split())
    
    return city


def map_na_city_to_actual_city(row):
    """
    Map "n.a." city names to actual cities based on geographic information.
    
    Strategy (in order):
    1. Clean city name (remove leading special characters like "//")
    2. Check if city starts with "n.a."
    3. Use name_2 (region/district) to infer major city (hardcoded mappings)
    4. Use coordinates (lat, lng) for known major city boundaries
    5. Use Google Maps API (via SerpApi) to reverse geocode coordinates
    6. Return empty string if no mapping found (instead of keeping "n.a.")
    
    Parameters:
    -----------
    row : pandas.Series
        A row from the dataframe containing 'city', 'name_1', 'name_2', 'lat', 'lng' columns
    
    Returns:
    --------
    str
        Actual city name, empty string if unmapped, or original city name if not "n.a."
    
    Examples:
    --------
    >>> row = pd.Series({
    ...     'city': 'n.a. (1565)',
    ...     'name_1': 'Maharashtra',
    ...     'name_2': 'Mumbai Suburban',
    ...     'lat': 19.1247,
    ...     'lng': 72.9488
    ... })
    >>> map_na_city_to_actual_city(row)
    'Mumbai'
    """
    city = str(row.get('city', '')) if pd.notna(row.get('city')) else ''
    
    # Clean city name first (remove leading special characters like "//")
    city = clean_city_name(city)
    name_1 = str(row.get('name_1', '')) if pd.notna(row.get('name_1')) else ''
    name_2 = str(row.get('name_2', '')) if pd.notna(row.get('name_2')) else ''
    lat = row.get('lat') if pd.notna(row.get('lat')) else None
    lng = row.get('lng') if pd.notna(row.get('lng')) else None
    
    # Check if city starts with "n.a."
    if not city.lower().startswith('n.a.'):
        return city
    
    # Mapping based on name_2 (region/district) - most reliable
    name_2_lower = name_2.lower()
    
    # India mappings
    if 'mumbai suburban' in name_2_lower or 'mumbai' in name_2_lower:
        return 'Mumbai'
    elif 'bangalore' in name_2_lower or 'bengaluru' in name_2_lower:
        return 'Bangalore'
    elif 'pune' in name_2_lower:
        return 'Pune'
    elif 'ranga reddy' in name_2_lower or 'hyderabad' in name_2_lower:
        return 'Hyderabad'
    elif 'delhi' in name_2_lower or 'new delhi' in name_2_lower:
        return 'Delhi'
    elif 'chennai' in name_2_lower or 'madras' in name_2_lower:
        return 'Chennai'
    elif 'kolkata' in name_2_lower or 'calcutta' in name_2_lower:
        return 'Kolkata'
    elif 'ahmedabad' in name_2_lower:
        return 'Ahmedabad'
    elif 'surat' in name_2_lower:
        return 'Surat'
    elif 'jaipur' in name_2_lower:
        return 'Jaipur'
    elif 'lucknow' in name_2_lower:
        return 'Lucknow'
    elif 'kanpur' in name_2_lower:
        return 'Kanpur'
    elif 'nagpur' in name_2_lower:
        return 'Nagpur'
    elif 'indore' in name_2_lower:
        return 'Indore'
    elif 'thane' in name_2_lower:
        return 'Thane'
    elif 'patna' in name_2_lower:
        return 'Patna'
    elif 'vadodara' in name_2_lower or 'baroda' in name_2_lower:
        return 'Vadodara'
    elif 'ghaziabad' in name_2_lower:
        return 'Ghaziabad'
    elif 'ludhiana' in name_2_lower:
        return 'Ludhiana'
    elif 'agra' in name_2_lower:
        return 'Agra'
    elif 'nashik' in name_2_lower or 'nasik' in name_2_lower:
        return 'Nashik'
    elif 'faridabad' in name_2_lower:
        return 'Faridabad'
    elif 'meerut' in name_2_lower:
        return 'Meerut'
    elif 'rajkot' in name_2_lower:
        return 'Rajkot'
    elif 'varanasi' in name_2_lower or 'benares' in name_2_lower:
        return 'Varanasi'
    elif 'srinagar' in name_2_lower:
        return 'Srinagar'
    elif 'amritsar' in name_2_lower:
        return 'Amritsar'
    elif 'jodhpur' in name_2_lower:
        return 'Jodhpur'
    elif 'raipur' in name_2_lower:
        return 'Raipur'
    elif 'ranchi' in name_2_lower:
        return 'Ranchi'
    elif 'gwalior' in name_2_lower:
        return 'Gwalior'
    elif 'jabalpur' in name_2_lower:
        return 'Jabalpur'
    elif 'coimbatore' in name_2_lower:
        return 'Coimbatore'
    elif 'vijayawada' in name_2_lower:
        return 'Vijayawada'
    elif 'madurai' in name_2_lower:
        return 'Madurai'
    elif 'visakhapatnam' in name_2_lower or 'vizag' in name_2_lower:
        return 'Visakhapatnam'
    elif 'jamshedpur' in name_2_lower:
        return 'Jamshedpur'
    elif 'allahabad' in name_2_lower or 'prayagraj' in name_2_lower:
        return 'Allahabad'
    elif 'aurangabad' in name_2_lower:
        return 'Aurangabad'
    elif 'solapur' in name_2_lower:
        return 'Solapur'
    elif 'bhubaneswar' in name_2_lower:
        return 'Bhubaneswar'
    elif 'mysore' in name_2_lower or 'mysuru' in name_2_lower:
        return 'Mysore'
    elif 'tiruchirappalli' in name_2_lower or 'trichy' in name_2_lower:
        return 'Tiruchirappalli'
    
    # Brazil mappings
    elif 'são paulo' in name_2_lower or 'sao paulo' in name_2_lower:
        return 'São Paulo'
    elif 'rio de janeiro' in name_2_lower:
        return 'Rio de Janeiro'
    elif 'belo horizonte' in name_2_lower:
        return 'Belo Horizonte'
    elif 'brasília' in name_2_lower or 'brasilia' in name_2_lower:
        return 'Brasília'
    elif 'salvador' in name_2_lower:
        return 'Salvador'
    elif 'fortaleza' in name_2_lower:
        return 'Fortaleza'
    elif 'curitiba' in name_2_lower:
        return 'Curitiba'
    elif 'recife' in name_2_lower:
        return 'Recife'
    elif 'porto alegre' in name_2_lower:
        return 'Porto Alegre'
    elif 'belém' in name_2_lower or 'belem' in name_2_lower:
        return 'Belém'
    elif 'goiânia' in name_2_lower or 'goiania' in name_2_lower:
        return 'Goiânia'
    elif 'guarulhos' in name_2_lower:
        return 'Guarulhos'
    elif 'campinas' in name_2_lower:
        return 'Campinas'
    
    # Fallback: Use coordinates for major cities if name_2 doesn't help
    if lat is not None and lng is not None:
        # Mumbai area
        if 19.0 <= lat <= 19.3 and 72.7 <= lng <= 73.0:
            return 'Mumbai'
        # Bangalore area
        elif 12.8 <= lat <= 13.1 and 77.5 <= lng <= 77.8:
            return 'Bangalore'
        # Pune area
        elif 18.4 <= lat <= 18.7 and 73.7 <= lng <= 74.0:
            return 'Pune'
        # Hyderabad area (Ranga Reddy district)
        elif 17.3 <= lat <= 17.5 and 78.3 <= lng <= 78.5:
            return 'Hyderabad'
        # Delhi area
        elif 28.4 <= lat <= 28.8 and 77.0 <= lng <= 77.3:
            return 'Delhi'
        # Chennai area
        elif 12.9 <= lat <= 13.2 and 80.2 <= lng <= 80.3:
            return 'Chennai'
        # Kolkata area
        elif 22.4 <= lat <= 22.7 and 88.2 <= lng <= 88.4:
            return 'Kolkata'
        # São Paulo area
        elif -23.8 <= lat <= -23.4 and -46.8 <= lng <= -46.4:
            return 'São Paulo'
        # Rio de Janeiro area
        elif -23.1 <= lat <= -22.8 and -43.4 <= lng <= -43.1:
            return 'Rio de Janeiro'
        
        # Final fallback: Use Google Maps API to look up city from coordinates
        api_city = get_city_from_coordinates(lat, lng, name_1, name_2)
        if api_city:
            return api_city
    
    # If no mapping found and no coordinates available, return empty string instead of "n.a."
    # This ensures we don't leave "n.a." cities in the data
    return ""


def clean_data(df, verbose=True):
    """
    Apply data cleaning to the dataframe:
    0. Clean city names (remove leading/trailing special characters like "//", "/", etc.)
    1. Map "n.a." city names to actual cities (or set to '' if unmapped)
    2. Drop rows with empty city (inventor–application rows that could not be
       assigned a city; for city-only analysis these are removed and stats reported)
    3. Rename columns: name_0 → country_name, ctry_code → country_code
    4. Add city_id column: combination of city and country_code for unique city identification
       (ensures cities with the same name in different countries are treated separately)
    
    Parameters:
    -----------
    df : pandas.DataFrame
        Input dataframe with columns: city, name_0, ctry_code, name_1, name_2, lat, lng,
        and optionally person_id, appln_id for empty-city stats
    verbose : bool, default=True
        Whether to print progress messages (including what empty-city rows are and counts)
    
    Returns:
    --------
    pandas.DataFrame
        Cleaned dataframe: cleaned city names, mapped "n.a." cities, empty-city rows dropped, 
        renamed columns, and city_id column added
    
    Examples:
    --------
    >>> import pandas as pd
    >>> df = pd.DataFrame({
    ...     'city': ['//Khara Hais', 'n.a. (1565)', 'Mumbai', 'n.a. (2050)'],
    ...     'name_0': ['South Africa', 'India', 'India', 'India'],
    ...     'ctry_code': ['ZA', 'IN', 'IN', 'IN'],
    ...     'name_2': ['', 'Mumbai Suburban', 'Mumbai', 'Bangalore']
    ... })
    >>> cleaned = clean_data(df)
    >>> cleaned['city'].tolist()
    ['Khara Hais', 'Mumbai', 'Mumbai', 'Bangalore']
    >>> 'country_name' in cleaned.columns
    True
    >>> 'city_id' in cleaned.columns
    True
    >>> cleaned['city_id'].tolist()
    ['Khara Hais_ZA', 'Mumbai_IN', 'Mumbai_IN', 'Bangalore_IN']
    """
    df = df.copy()
    
    # Step 0: Clean city names (remove leading special characters like "//")
    if verbose:
        print("  Cleaning city names (removing leading special characters)...")
    cities_before_clean = df['city'].astype(str)
    df['city'] = df['city'].apply(clean_city_name)
    
    # Count cleaned cities
    cleaned_count = (cities_before_clean != df['city']).sum()
    if verbose and cleaned_count > 0:
        print(f"    Cleaned {cleaned_count:,} city names (removed leading special characters)")
        # Show examples of cleaned cities
        examples = df[cities_before_clean != df['city']][['city']].head(5)
        if len(examples) > 0:
            print(f"    Examples: {examples['city'].tolist()}")
    
    # Step 1: Map "n.a." city names with traceability metadata
    if verbose:
        print("  Mapping 'n.a.' city names to actual cities...")
    na_cities_before = df['city'].astype(str).str.contains(r'n\.a\.', case=False, na=False, regex=True).sum()
    
    # Count how many will actually need API calls (those that can't be mapped with hardcoded rules)
    if verbose and na_cities_before > 0:
        na_mask = df['city'].astype(str).str.contains(r'n\.a\.', case=False, na=False, regex=True)
        na_rows = df[na_mask]
        
        # Count rows that need API (have coordinates but can't be mapped without API)
        api_needed_count = 0
        api_needed_coords = set()
        
        for idx, row in na_rows.iterrows():
            name_2 = str(row.get('name_2', '')) if pd.notna(row.get('name_2')) else ''
            lat = row.get('lat') if pd.notna(row.get('lat')) else None
            lng = row.get('lng') if pd.notna(row.get('lng')) else None
            
            # Only count if has coordinates AND cannot be mapped without API
            if lat is not None and lng is not None:
                if not _can_map_without_api(name_2, lat, lng):
                    coord_key = f"{lat:.6f},{lng:.6f}"
                    api_needed_coords.add(coord_key)
                    api_needed_count += 1
        
        if api_needed_count > 0:
            print(f"    {na_cities_before:,} entries with 'n.a.' cities")
            print(f"    {len(api_needed_coords):,} unique coordinates will use API lookup")
            print(f"    ({api_needed_count:,} total entries, {api_needed_count - len(api_needed_coords):,} duplicates cached)")
    
    resolved = df.apply(map_na_city_with_metadata, axis=1, result_type='expand')
    df['city'] = resolved['city']
    df['city_mapping_method'] = resolved['mapping_method']
    df['is_borderline_case'] = resolved['is_borderline_case'].astype(bool)
    df['borderline_note'] = resolved['borderline_note']
    
    # Detailed post-cleaning stats
    na_cities_after = df['city'].astype(str).str.contains(r'n\.a\.', case=False, na=False, regex=True).sum()
    empty_city_mask = (df['city'].astype(str).str.strip() == '')
    empty_city_count = empty_city_mask.sum()
    
    if verbose:
        mapped_count = na_cities_before - na_cities_after
        print(f"    Mapped {mapped_count:,} entries ({na_cities_before:,} → {na_cities_after:,} remaining 'n.a.')")
        if na_cities_after > 0:
            print(f"    Warning: {na_cities_after:,} entries still have 'n.a.' (likely missing coordinates)")
        print(f"    Entries with empty city (unmapped, set to ''): {empty_city_count:,}")
        if empty_city_count > 0 and na_cities_before > 0:
            pct = 100.0 * empty_city_count / na_cities_before
            print(f"      (i.e. {pct:.1f}% of original 'n.a.' entries could not be resolved)")
        print(f"    Summary: {mapped_count:,} resolved, {empty_city_count:,} empty city, {na_cities_after:,} still 'n.a.'")
        method_counts = df['city_mapping_method'].value_counts(dropna=False)
        print("    Mapping-method breakdown:")
        for method, count in method_counts.items():
            print(f"      - {method}: {int(count):,}")
        borderline_count = int(df['is_borderline_case'].sum())
        print(f"    Borderline cases recorded separately: {borderline_count:,}")
    
    # Step 1b: Describe and drop empty-city rows (for city-only analysis)
    if empty_city_count > 0:
        empty_df = df.loc[empty_city_mask]
        # What they are: inventor–application rows where city could not be resolved
        n_unique_inventors = empty_df['person_id'].nunique() if 'person_id' in empty_df.columns else None
        n_unique_appln = empty_df['appln_id'].nunique() if 'appln_id' in empty_df.columns else None
        if verbose:
            print("  Empty-city rows (unmapped): inventor–application rows where city could not be resolved.")
            print(f"    Rows (inventor–application pairs) with empty city: {empty_city_count:,}")
            if n_unique_inventors is not None:
                print(f"    Distinct inventors (person_id) in those rows: {n_unique_inventors:,}")
            if n_unique_appln is not None:
                print(f"    Distinct applications (appln_id) affected: {n_unique_appln:,}")
            print("  Dropping these rows (city-only analysis).")
        df = df.loc[~empty_city_mask].copy()
        if verbose:
            print(f"  Rows after dropping empty-city: {len(df):,}")
    
    # Step 2: Rename columns
    if verbose:
        print("  Renaming columns...")
    column_rename_map = {
        'name_0': 'country_name',
        'ctry_code': 'country_code'
    }
    df = df.rename(columns=column_rename_map)
    if verbose:
        print(f"    Renamed: {column_rename_map}")
    
    # Step 3: Add city_id column (combination of city and country_code for unique city identification)
    # This ensures cities with the same name in different countries are treated separately
    # Example: "Camargo_BR" vs "Camargo_MX"
    # Only add if it doesn't already exist (to avoid duplicate creation)
    if 'city_id' not in df.columns:
        df['city_id'] = df['city'] + '_' + df['country_code']
        if verbose:
            print("  Added city_id column (city_country_code)")
    elif verbose:
        print("  city_id column already exists, skipping creation")
    
    return df
