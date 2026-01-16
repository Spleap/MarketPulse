import os

os.environ.setdefault("MARKET_DATA_PROVIDER", "mock")

from app.core.config import get_settings

get_settings.cache_clear()

