"""
LLM-based event extraction from radio transcripts.

Supported providers:
  - "mock"      — deterministic extraction from simulator metadata (no API key needed)
  - "openai"    — GPT-4o-mini via openai SDK
  - "anthropic" — Claude via anthropic SDK

Switch provider with LLM_PROVIDER in .env.
"""

import json
import re
from typing import Optional

from ..config import settings
from ..schemas import EventCreate

# ── System prompt ────────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """You are a public-safety dispatcher assistant.
Extract structured information from radio dispatch transcripts.
Return ONLY valid JSON with these exact keys:
{
  "event_type":  "<fire|medical|police|accident|other>",
  "severity":    "<low|medium|high|critical>",
  "address":     "<street address or intersection, or null>",
  "description": "<one-sentence summary>",
  "confidence":  <float 0.0-1.0>
}
Do not add any explanation outside the JSON block."""

_USER_TEMPLATE = 'Transcript:\n"""\n{transcript}\n"""'


# ── Provider implementations ─────────────────────────────────────────────────

def _extract_openai(transcript: str) -> dict:
    from openai import OpenAI  # type: ignore
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    response = client.chat.completions.create(
        model=settings.LLM_MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user",   "content": _USER_TEMPLATE.format(transcript=transcript)},
        ],
        temperature=0,
        max_tokens=256,
    )
    return json.loads(response.choices[0].message.content)


def _extract_anthropic(transcript: str) -> dict:
    import anthropic  # type: ignore
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=256,
        system=_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": _USER_TEMPLATE.format(transcript=transcript)}],
    )
    text = message.content[0].text
    # Extract JSON block if wrapped in markdown fences
    m = re.search(r"\{.*\}", text, re.DOTALL)
    return json.loads(m.group(0) if m else text)


def _extract_mock(simulator_meta: Optional[dict]) -> dict:
    """Use metadata that the simulator already computed — zero latency, no API cost."""
    if simulator_meta:
        return {
            "event_type":  simulator_meta.get("event_type", "other"),
            "severity":    simulator_meta.get("severity", "medium"),
            "address":     simulator_meta.get("address"),
            "description": simulator_meta.get("transcript", "")[:120],
            "confidence":  0.95,
        }
    return {
        "event_type": "other",
        "severity":   "low",
        "address":    None,
        "description": "Unknown event",
        "confidence":  0.5,
    }


# ── Public API ────────────────────────────────────────────────────────────────

def extract_event(transcript: str, simulator_meta: Optional[dict] = None) -> EventCreate:
    """
    Run extraction pipeline and return an EventCreate schema object.

    Parameters
    ----------
    transcript : str
        Raw text from Whisper (or mock).
    simulator_meta : dict, optional
        Pre-computed fields from the SDR simulator (used in mock mode).
    """
    provider = settings.LLM_PROVIDER

    if provider == "openai":
        extracted = _extract_openai(transcript)
    elif provider == "anthropic":
        extracted = _extract_anthropic(transcript)
    else:
        extracted = _extract_mock(simulator_meta)

    # Merge extracted fields with spatial data from simulator
    lat = simulator_meta.get("latitude") if simulator_meta else None
    lon = simulator_meta.get("longitude") if simulator_meta else None
    freq = simulator_meta.get("frequency") if simulator_meta else None

    return EventCreate(
        raw_transcript=transcript,
        event_type=extracted.get("event_type", "other"),
        severity=extracted.get("severity", "medium"),
        address=extracted.get("address"),
        description=extracted.get("description"),
        latitude=lat,
        longitude=lon,
        source_frequency=freq,
        confidence=float(extracted.get("confidence", 1.0)),
    )
