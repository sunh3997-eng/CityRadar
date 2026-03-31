from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "CityRadar"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "sqlite:///./cityradar.db"

    # AI / LLM
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    LLM_PROVIDER: str = "mock"  # "openai" | "anthropic" | "mock"
    LLM_MODEL: str = "gpt-4o-mini"

    # Whisper
    WHISPER_MODEL: str = "base"          # tiny | base | small | medium | large
    USE_MOCK_TRANSCRIPTION: bool = True  # set False when real Whisper is available

    # SDR
    USE_MOCK_SDR: bool = True            # set False when rtl_fm hardware is present
    SDR_FREQUENCY: str = "462562500"     # Hz, default GMRS channel
    SDR_SAMPLE_RATE: int = 22050
    MOCK_EVENT_INTERVAL: float = 15.0   # seconds between simulated events

    # MapBox
    MAPBOX_TOKEN: str = ""               # set in .env

    # City bounding box (default: San Francisco)
    CITY_LAT: float = 37.7749
    CITY_LON: float = -122.4194
    CITY_LAT_RANGE: float = 0.08
    CITY_LON_RANGE: float = 0.12

    # Web Push VAPID keys
    VAPID_PRIVATE_KEY: Optional[str] = None
    VAPID_PUBLIC_KEY: Optional[str] = None
    VAPID_CLAIMS_EMAIL: str = "admin@cityradar.local"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
