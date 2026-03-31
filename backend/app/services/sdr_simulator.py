"""
SDR Simulator — generates realistic mock police/fire/EMS radio transcripts.

In production, replace this with a subprocess that runs:
    rtl_fm -f <FREQ> -M fm -s 22050 - | sox -t raw -r 22050 -e s -b 16 -c 1 - output.wav

and pipe the WAV data into the Whisper transcription service.
"""

import asyncio
import random
from datetime import datetime
from typing import Callable, Awaitable

from ..config import settings

# ── Sample transcript templates ─────────────────────────────────────────────

_FIRE_TRANSCRIPTS = [
    "Engine 7, Engine 12, Truck 3 respond to a structure fire at {address}. "
    "Reports of smoke showing from a two-story residential building. Occupants may be inside.",
    "All units, working house fire at {address}. Second alarm requested. "
    "Hydrant at the corner of {cross}.",
    "Brush fire reported near {address}. Wind driven, one acre estimated. "
    "Engine 5, Engine 9, respond code 3.",
]

_MEDICAL_TRANSCRIPTS = [
    "Medic 2, respond to {address} for an unconscious male, possible cardiac arrest. "
    "CPR in progress by bystander.",
    "Ambulance 4, priority 1 call at {address}. 65-year-old female, difficulty breathing.",
    "Rescue 1, respond to {address} for a vehicle accident with injuries. "
    "Caller reports two patients, one trapped.",
]

_POLICE_TRANSCRIPTS = [
    "All units, 415 in progress at {address}. Caller reports a large fight, "
    "unknown number of subjects. Use caution.",
    "Unit 23, respond to {address} for a 459 report. Homeowner on scene, "
    "suspects fled northbound.",
    "Dispatch to all units: 10-80 vehicle pursuit heading westbound on {address}. "
    "Suspect vehicle is a blue sedan, partial plate 7 Tango Foxtrot.",
    "Code 3 to {address} for a 211 in progress. Armed suspect, clerk advising he has a firearm.",
]

_ACCIDENT_TRANSCRIPTS = [
    "Traffic unit, respond to {address} and {cross} for a two-vehicle injury collision. "
    "Lane blockage reported.",
    "Engine 3, respond to {address} for a rollover accident. "
    "Fire department requested for fuel spill.",
]

_SF_ADDRESSES = [
    ("Market St & 5th St", "4th St"),
    ("Mission St & 16th St", "Valencia St"),
    ("Geary Blvd & Masonic Ave", "Divisadero St"),
    ("Van Ness Ave & Lombard St", "Chestnut St"),
    ("Haight St & Ashbury St", "Clayton St"),
    ("Castro St & 18th St", "Collingwood St"),
    ("Fillmore St & Jackson St", "Washington St"),
    ("Polk St & Broadway", "Vallejo St"),
    ("Sunset Blvd & Irving St", "Lincoln Way"),
    ("Ocean Ave & Lee Ave", "Plymouth Ave"),
    ("Bayshore Blvd & Cesar Chavez St", "Potrero Ave"),
    ("Third St & Cesar Chavez St", "22nd St"),
    ("Embarcadero & Broadway", "Battery St"),
    ("Columbus Ave & North Point St", "Bay St"),
    ("Divisadero St & Fell St", "Oak St"),
]

# Approximate coordinates for SF streets (lat, lon)
_STREET_COORDS = {
    "Market St & 5th St":           (37.7836, -122.4078),
    "Mission St & 16th St":         (37.7651, -122.4194),
    "Geary Blvd & Masonic Ave":     (37.7817, -122.4465),
    "Van Ness Ave & Lombard St":    (37.8010, -122.4225),
    "Haight St & Ashbury St":       (37.7692, -122.4462),
    "Castro St & 18th St":          (37.7609, -122.4350),
    "Fillmore St & Jackson St":     (37.7920, -122.4330),
    "Polk St & Broadway":           (37.7961, -122.4218),
    "Sunset Blvd & Irving St":      (37.7639, -122.4718),
    "Ocean Ave & Lee Ave":          (37.7222, -122.4503),
    "Bayshore Blvd & Cesar Chavez St": (37.7489, -122.4036),
    "Third St & Cesar Chavez St":   (37.7490, -122.3895),
    "Embarcadero & Broadway":       (37.7984, -122.3985),
    "Columbus Ave & North Point St": (37.8058, -122.4110),
    "Divisadero St & Fell St":      (37.7732, -122.4386),
}

_EVENT_POOL = [
    ("fire",     _FIRE_TRANSCRIPTS,    "high"),
    ("medical",  _MEDICAL_TRANSCRIPTS, "medium"),
    ("police",   _POLICE_TRANSCRIPTS,  "medium"),
    ("accident", _ACCIDENT_TRANSCRIPTS,"medium"),
]

_SEVERITY_UPGRADES = {
    "cardiac arrest": "critical",
    "trapped":        "high",
    "armed":          "high",
    "pursuit":        "high",
    "second alarm":   "critical",
    "code 3":         "high",
}


def _pick_severity(base: str, transcript: str) -> str:
    lower = transcript.lower()
    for keyword, sev in _SEVERITY_UPGRADES.items():
        if keyword in lower:
            return sev
    return base


def generate_mock_transcript() -> dict:
    """Return a dict with transcript text + metadata, as if it came from rtl_fm → Whisper."""
    event_type, templates, base_severity = random.choice(_EVENT_POOL)
    address_pair = random.choice(_SF_ADDRESSES)
    address, cross = address_pair

    template = random.choice(templates)
    transcript = template.format(address=address, cross=cross)
    severity = _pick_severity(base_severity, transcript)

    lat, lon = _STREET_COORDS.get(address, (settings.CITY_LAT, settings.CITY_LON))
    # Add small jitter so pins don't stack
    lat += random.uniform(-0.001, 0.001)
    lon += random.uniform(-0.001, 0.001)

    return {
        "transcript": transcript,
        "event_type":  event_type,
        "severity":    severity,
        "address":     address,
        "latitude":    round(lat, 6),
        "longitude":   round(lon, 6),
        "frequency":   settings.SDR_FREQUENCY,
        "timestamp":   datetime.utcnow().isoformat(),
    }


async def sdr_simulator_loop(
    on_transcript: Callable[[dict], Awaitable[None]],
    interval: float | None = None,
):
    """
    Background task that emits mock transcripts on a regular interval.
    Replace body with real rtl_fm subprocess integration.
    """
    if interval is None:
        interval = settings.MOCK_EVENT_INTERVAL

    while True:
        await asyncio.sleep(interval)
        data = generate_mock_transcript()
        await on_transcript(data)
