"""
Application configuration using Pydantic Settings.
Loads from .env file automatically.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


# ─── Rajasthan Major City Coordinates ────────────────────
RAJASTHAN_CITIES = {
    "udaipur": {"lat": 24.5854, "lng": 73.7125, "name": "Udaipur"},
    "jaipur": {"lat": 26.9124, "lng": 75.7873, "name": "Jaipur"},
    "jodhpur": {"lat": 26.2389, "lng": 73.0243, "name": "Jodhpur"},
    "kota": {"lat": 25.2138, "lng": 75.8648, "name": "Kota"},
    "ajmer": {"lat": 26.4499, "lng": 74.6399, "name": "Ajmer"},
    "bikaner": {"lat": 28.0229, "lng": 73.3119, "name": "Bikaner"},
    "jaisalmer": {"lat": 26.9157, "lng": 70.9083, "name": "Jaisalmer"},
    "pushkar": {"lat": 26.4898, "lng": 74.5511, "name": "Pushkar"},
    "mount_abu": {"lat": 24.5926, "lng": 72.7156, "name": "Mount Abu"},
    "bharatpur": {"lat": 27.2152, "lng": 77.5030, "name": "Bharatpur"},
}

# Default city for the app
DEFAULT_CITY = RAJASTHAN_CITIES["udaipur"]


class Settings(BaseSettings):
    # Database (sqlite by default, configurable)
    DATABASE_URL: str = "sqlite+aiosqlite:///./food_waste.db"

    # JWT Authentication
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Application
    APP_NAME: str = "Food Waste Marketplace"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = True

    # CORS
    FRONTEND_URL: str = "http://localhost:5173"  # Primary deployed frontend URL

    @property
    def ALLOWED_ORIGINS(self) -> list[str]:
        origins = ["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"]
        if self.FRONTEND_URL not in origins:
            origins.append(self.FRONTEND_URL)
        return origins

    # Default Geolocation (Udaipur, Rajasthan)
    DEFAULT_LAT: float = DEFAULT_CITY["lat"]
    DEFAULT_LNG: float = DEFAULT_CITY["lng"]

    # Payment (Razorpay mock)
    RAZORPAY_KEY_ID: str = "rzp_test_mock_key_id"
    RAZORPAY_KEY_SECRET: str = "rzp_test_mock_key_secret"
    PLATFORM_FEE_PERCENT: float = 20.0  # 20% platform fee

    # Pricing
    PRICE_DECAY_INTERVAL_MINUTES: int = 15
    MIN_PRICE_FLOOR_PERCENT: float = 30.0  # Never go below 30% of original

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache()
def get_settings() -> Settings:
    return Settings()
