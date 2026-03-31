"""
Lightweight geocoding utilities.

For MVP we use pre-baked coordinates from the simulator.
For production, swap _geocode_nominatim with a paid service (Google Maps, Mapbox).
"""

import asyncio
import logging
from typing import Optional, Tuple

import httpx

logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"


async def geocode_address(address: str, city_hint: str = "San Francisco, CA") -> Optional[Tuple[float, float]]:
    """
    Return (latitude, longitude) for a street address, or None on failure.
    Uses OpenStreetMap Nominatim (free, rate-limited to ~1 req/s).
    """
    query = f"{address}, {city_hint}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                NOMINATIM_URL,
                params={"q": query, "format": "json", "limit": 1},
                headers={"User-Agent": "CityRadar/1.0"},
            )
            resp.raise_for_status()
            results = resp.json()
            if results:
                return float(results[0]["lat"]), float(results[0]["lon"])
    except Exception as exc:  # noqa: BLE001
        logger.warning("Geocoding failed for '%s': %s", address, exc)
    return None
